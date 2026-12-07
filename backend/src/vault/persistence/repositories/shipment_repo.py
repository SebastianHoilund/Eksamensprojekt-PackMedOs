"""Requests, donations, shipments and picklists: raw parameterised SQL.

Every mutating method runs inside ``with conn.transaction():`` (a real
transaction, or a savepoint when the caller already opened one) and locks the
rows it changes with ``SELECT ... FOR UPDATE`` before checking their state, so
two concurrent requests on the same card cannot both succeed: the second one
waits, then sees the new status and gets a ``ConflictError``.

Cards are always locked in ``unik_kort_id`` order to avoid deadlocks.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

import psycopg

from vault.domain.errors import BadRequestError, ConflictError, NotFoundError, ValidationError
from vault.domain.models import (
    BagCardDetail,
    CardCatalogEntry,
    CardItem,
    CardStatus,
    OwnershipEventType,
    PicklistSource,
    RequestOutcome,
    RequestType,
    Shipment,
    ShipmentOverview,
    ShipmentStatus,
    TradeOutcome,
    TradeProposal,
    TradeProposalStatus,
    User,
    UserRole,
)
from vault.domain.rules import (
    assert_card_cancellable,
    assert_card_requestable,
    assert_shipment_transition,
    assert_trade_proposal_transition,
)

_CARD_COLUMNS = (
    "unik_kort_id, univ_kort_id, inventar_id, current_owner_id, status, is_hit, created_at"
)
_SHIPMENT_COLUMNS = "shipment_id, user_id, status, tracking_nr, created_at, shipped_at"


def _to_card(row: dict) -> CardItem:
    return CardItem(
        unik_kort_id=row["unik_kort_id"],
        univ_kort_id=row["univ_kort_id"],
        inventar_id=row["inventar_id"],
        current_owner_id=row["current_owner_id"],
        is_hit=row["is_hit"],
        status=CardStatus(row["status"]),
        created_at=row["created_at"],
    )


def _to_shipment(row: dict) -> Shipment:
    return Shipment(
        shipment_id=row["shipment_id"],
        user_id=row["user_id"],
        status=ShipmentStatus(row["status"]),
        tracking_nr=row["tracking_nr"],
        created_at=row["created_at"],
        shipped_at=row["shipped_at"],
    )


def _ids(cards: Sequence[CardItem]) -> list[UUID]:
    return [card.unik_kort_id for card in cards]


class ShipmentRepository:
    # ------------------------------------------------------------------ requests

    def _lock_request_targets(
        self,
        conn: psycopg.Connection,
        *,
        user_id: int,
        inventar_id: int | None,
        card_ids: Sequence[UUID] | None,
    ) -> list[CardItem]:
        """Resolve and lock the cards of a request, then validate them (FR-014).

        404: unknown user, bag or card. 409: a card belongs to someone else or
        is not ``IN_VAULT``, or the bag holds none of the user's cards.
        """
        if (inventar_id is None) == (not card_ids):
            raise ValidationError("Give either inventar_id or a non-empty unik_kort_ids")
        if conn.execute("SELECT 1 FROM users WHERE user_id = %s", (user_id,)).fetchone() is None:
            raise NotFoundError(f"User {user_id} not found")

        if inventar_id is not None:
            if conn.execute(
                "SELECT 1 FROM inventory_bags WHERE inventar_id = %s", (inventar_id,)
            ).fetchone() is None:
                raise NotFoundError(f"Bag {inventar_id} not found")
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items "
                "WHERE inventar_id = %s AND current_owner_id = %s AND status <> 'SHIPPED' "
                "ORDER BY unik_kort_id FOR UPDATE",
                (inventar_id, user_id),
            ).fetchall()
            if not rows:
                raise ConflictError(f"Bag {inventar_id} holds no cards of user {user_id}")
        else:
            wanted = sorted(set(card_ids), key=str)
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (wanted,),
            ).fetchall()
            missing = set(wanted) - {r["unik_kort_id"] for r in rows}
            if missing:
                raise NotFoundError(f"Unknown card(s): {', '.join(sorted(map(str, missing)))}")

        cards = [_to_card(r) for r in rows]
        for card in cards:
            if card.current_owner_id != user_id:
                raise ConflictError(f"Card {card.unik_kort_id} does not belong to user {user_id}")
            assert_card_requestable(card)
        return cards

    def _set_status(self, conn: psycopg.Connection, cards: Sequence[CardItem],
                    status: CardStatus) -> tuple[CardItem, ...]:
        rows = conn.execute(
            f"UPDATE card_items SET status = %s WHERE unik_kort_id = ANY(%s) "
            f"RETURNING {_CARD_COLUMNS}",
            (status.value, _ids(cards)),
        ).fetchall()
        return tuple(sorted((_to_card(r) for r in rows), key=lambda c: str(c.unik_kort_id)))

    def create_shipment_or_lock_trade(
        self,
        conn: psycopg.Connection,
        *,
        request_type: RequestType,
        user_id: int,
        inventar_id: int | None = None,
        card_ids: Sequence[UUID] | None = None,
    ) -> RequestOutcome:
        """Step 1 of the two-step flows: SHIPMENT -> ``PENDING_SHIPMENT`` on a new
        ``REQUESTED`` shipment; TRADE -> ``LOCKED_IN_TRADE``. No owner change, no log."""
        if request_type not in (RequestType.SHIPMENT, RequestType.TRADE):
            raise ValidationError(f"{request_type.value} is not a locking request")
        with conn.transaction():
            cards = self._lock_request_targets(
                conn, user_id=user_id, inventar_id=inventar_id, card_ids=card_ids
            )
            if request_type is RequestType.TRADE:
                return RequestOutcome(self._set_status(conn, cards, CardStatus.LOCKED_IN_TRADE),
                                      CardStatus.LOCKED_IN_TRADE)

            shipment_id = conn.execute(
                "INSERT INTO shipments (user_id) VALUES (%s) RETURNING shipment_id", (user_id,)
            ).fetchone()["shipment_id"]
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO shipment_items (shipment_id, unik_kort_id) VALUES (%s, %s)",
                    [(shipment_id, card_id) for card_id in _ids(cards)],
                )
            return RequestOutcome(self._set_status(conn, cards, CardStatus.PENDING_SHIPMENT),
                                  CardStatus.PENDING_SHIPMENT, shipment_id=shipment_id)

    def execute_donation(
        self,
        conn: psycopg.Connection,
        *,
        user_id: int,
        actor_id: int,
        reference_id: str,
        inventar_id: int | None = None,
        card_ids: Sequence[UUID] | None = None,
    ) -> RequestOutcome:
        """FR-016: move ownership to ``SYSTEM_DONATION`` and log ``DONATION`` per card,
        atomically. Cards stay ``IN_VAULT``."""
        with conn.transaction():
            cards = self._lock_request_targets(
                conn, user_id=user_id, inventar_id=inventar_id, card_ids=card_ids
            )
            row = conn.execute(
                "SELECT user_id FROM users WHERE role = %s", (UserRole.SYSTEM_DONATION.value,)
            ).fetchone()
            if row is None:
                raise NotFoundError("SYSTEM_DONATION account is missing")
            donation_id = row["user_id"]
            if donation_id == user_id:
                raise ConflictError("Cards already belong to the donation account")

            updated = conn.execute(
                f"UPDATE card_items SET current_owner_id = %s WHERE unik_kort_id = ANY(%s) "
                f"RETURNING {_CARD_COLUMNS}",
                (donation_id, _ids(cards)),
            ).fetchall()
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type, "
                    "reference_id, actor_user_id) VALUES (%s, %s, %s, %s, %s, %s)",
                    [(card.unik_kort_id, user_id, donation_id, OwnershipEventType.DONATION.value,
                      reference_id, actor_id) for card in cards],
                )
            result = tuple(sorted((_to_card(r) for r in updated), key=lambda c: str(c.unik_kort_id)))
            return RequestOutcome(result, CardStatus.IN_VAULT, new_owner_id=donation_id)

    # ------------------------------------------------------------- cancellation

    def _lock_shipment(self, conn: psycopg.Connection, shipment_id: int) -> Shipment:
        row = conn.execute(
            f"SELECT {_SHIPMENT_COLUMNS} FROM shipments WHERE shipment_id = %s FOR UPDATE",
            (shipment_id,),
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        return _to_shipment(row)

    def _lock_shipment_cards(self, conn: psycopg.Connection, shipment_id: int) -> list[CardItem]:
        rows = conn.execute(
            f"SELECT {', '.join('c.' + c.strip() for c in _CARD_COLUMNS.split(','))} "
            "FROM card_items c JOIN shipment_items si ON si.unik_kort_id = c.unik_kort_id "
            "WHERE si.shipment_id = %s ORDER BY c.unik_kort_id FOR UPDATE OF c",
            (shipment_id,),
        ).fetchall()
        return [_to_card(r) for r in rows]

    def _cancel_shipment(self, conn: psycopg.Connection, shipment_id: int) -> int:
        shipment = self._lock_shipment(conn, shipment_id)
        assert_shipment_transition(shipment.status, ShipmentStatus.CANCELLED)
        cards = self._lock_shipment_cards(conn, shipment_id)
        for card in cards:
            assert_card_cancellable(card)
        if cards:
            self._set_status(conn, cards, CardStatus.IN_VAULT)
        conn.execute("DELETE FROM shipment_items WHERE shipment_id = %s", (shipment_id,))
        conn.execute("UPDATE shipments SET status = 'CANCELLED' WHERE shipment_id = %s", (shipment_id,))
        return len(cards)

    def cancel_pending_request(
        self,
        conn: psycopg.Connection,
        *,
        shipment_id: int | None = None,
        card_ids: Sequence[UUID] | None = None,
    ) -> tuple[int, int | None]:
        """FR-014: release a not-yet-shipped shipment, or given trade-locked /
        pending cards, back to ``IN_VAULT``. Returns ``(released, cancelled_shipment_id)``.

        Cancelling single pending cards removes them from their shipment; a
        shipment left without cards becomes ``CANCELLED``.
        """
        if (shipment_id is None) == (not card_ids):
            raise ValidationError("Give either shipment_id or a non-empty unik_kort_ids")
        with conn.transaction():
            if shipment_id is not None:
                return self._cancel_shipment(conn, shipment_id), shipment_id

            wanted = sorted(set(card_ids), key=str)
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (wanted,),
            ).fetchall()
            missing = set(wanted) - {r["unik_kort_id"] for r in rows}
            if missing:
                raise NotFoundError(f"Unknown card(s): {', '.join(sorted(map(str, missing)))}")
            cards = [_to_card(r) for r in rows]
            for card in cards:
                assert_card_cancellable(card)

            pending = [c for c in cards if c.status is CardStatus.PENDING_SHIPMENT]
            touched_shipments: set[int] = set()
            if pending:
                touched_shipments = {
                    r["shipment_id"] for r in conn.execute(
                        "DELETE FROM shipment_items WHERE unik_kort_id = ANY(%s) RETURNING shipment_id",
                        (_ids(pending),),
                    ).fetchall()
                }
            self._set_status(conn, cards, CardStatus.IN_VAULT)
            trade_locked = [c for c in cards if c.status is CardStatus.LOCKED_IN_TRADE]
            if trade_locked:
                locked_ids = _ids(trade_locked)
                conn.execute(
                    """
                    UPDATE trade_proposals p
                    SET status = 'CANCELLED', resolved_at = NOW()
                    WHERE p.status = 'PENDING'
                      AND (
                          p.wanted_card_id = ANY(%s)
                          OR EXISTS (
                              SELECT 1 FROM trade_proposal_offers o
                              WHERE o.proposal_id = p.proposal_id
                                AND o.unik_kort_id = ANY(%s)
                          )
                      )
                    """,
                    (locked_ids, locked_ids),
                )
            for sid in sorted(touched_shipments):
                left = conn.execute(
                    "SELECT count(*) AS n FROM shipment_items WHERE shipment_id = %s", (sid,)
                ).fetchone()["n"]
                if left == 0:
                    conn.execute("UPDATE shipments SET status = 'CANCELLED' WHERE shipment_id = %s", (sid,))
            return len(cards), None

    # ------------------------------------------------------------------ queries

    _OVERVIEW_SELECT = f"""
        SELECT {', '.join('s.' + c.strip() for c in _SHIPMENT_COLUMNS.split(','))},
               (SELECT count(*) FROM shipment_items si WHERE si.shipment_id = s.shipment_id)
                   AS item_count
        FROM shipments s
    """

    def list_shipments(self, conn: psycopg.Connection) -> list[ShipmentOverview]:
        rows = conn.execute(f"{self._OVERVIEW_SELECT} ORDER BY s.shipment_id").fetchall()
        return [ShipmentOverview(_to_shipment(r), r["item_count"]) for r in rows]

    def get_shipment(self, conn: psycopg.Connection, shipment_id: int) -> ShipmentOverview | None:
        row = conn.execute(
            f"{self._OVERVIEW_SELECT} WHERE s.shipment_id = %s", (shipment_id,)
        ).fetchone()
        return ShipmentOverview(_to_shipment(row), row["item_count"]) if row else None

    def get_picklist_rows(self, conn: psycopg.Connection, shipment_id: int) -> PicklistSource | None:
        """The shipment's cards, the full contents of their bags, and the catalog
        entries and owners needed to display them."""
        row = conn.execute(
            f"SELECT {_SHIPMENT_COLUMNS} FROM shipments WHERE shipment_id = %s", (shipment_id,)
        ).fetchone()
        if row is None:
            return None
        shipment = _to_shipment(row)
        cards = [_to_card(r) for r in conn.execute(
            f"SELECT {', '.join('c.' + c.strip() for c in _CARD_COLUMNS.split(','))} "
            "FROM card_items c JOIN shipment_items si ON si.unik_kort_id = c.unik_kort_id "
            "WHERE si.shipment_id = %s ORDER BY c.unik_kort_id",
            (shipment_id,),
        ).fetchall()]

        bag_ids = sorted({c.inventar_id for c in cards})
        contents: dict[int, list[CardItem]] = {bag: [] for bag in bag_ids}
        if bag_ids:
            for r in conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE inventar_id = ANY(%s) "
                "ORDER BY inventar_id, unik_kort_id",
                (bag_ids,),
            ).fetchall():
                contents[r["inventar_id"]].append(_to_card(r))

        univ_ids = sorted({c.univ_kort_id for c in cards})
        catalog = {
            r["univ_kort_id"]: CardCatalogEntry(
                univ_kort_id=r["univ_kort_id"], name=r["name"], set_code=r["set_code"],
                card_number=r["card_number"], variant=r["variant"],
                cardmarket_product_id=r["cardmarket_product_id"], image_url=r["image_url"],
                cached_price=r["cached_price"], price_updated_at=r["price_updated_at"],
            )
            for r in conn.execute(
                "SELECT * FROM card_catalog WHERE univ_kort_id = ANY(%s)", (univ_ids,)
            ).fetchall()
        } if univ_ids else {}

        owner_ids = sorted({c.current_owner_id for c in cards})
        owners = {
            r["user_id"]: User(
                user_id=r["user_id"], name=r["name"], email=r["email"], role=UserRole(r["role"]),
                twitch_name=r["twitch_name"], store_credit=r["store_credit"],
                created_at=r["created_at"],
            )
            for r in conn.execute(
                "SELECT user_id, name, email, role, twitch_name, store_credit, created_at "
                "FROM users WHERE user_id = ANY(%s)", (owner_ids,),
            ).fetchall()
        } if owner_ids else {}

        return PicklistSource(
            shipment=shipment,
            shipment_cards=tuple(cards),
            bag_contents={bag: tuple(items) for bag, items in contents.items()},
            catalog=catalog,
            owners=owners,
        )

    # --------------------------------------------------------- status changes

    def mark_picking(self, conn: psycopg.Connection, shipment_id: int) -> ShipmentOverview:
        with conn.transaction():
            shipment = self._lock_shipment(conn, shipment_id)
            assert_shipment_transition(shipment.status, ShipmentStatus.PICKING)
            conn.execute("UPDATE shipments SET status = 'PICKING' WHERE shipment_id = %s", (shipment_id,))
            return self.get_shipment(conn, shipment_id)

    def cancel_shipment(self, conn: psycopg.Connection, shipment_id: int) -> ShipmentOverview:
        """``PATCH status=CANCELLED``: same effect as cancelling via /requests/cancel."""
        with conn.transaction():
            self._cancel_shipment(conn, shipment_id)
            return self.get_shipment(conn, shipment_id)

    def confirm_shipment_shipped(
        self,
        conn: psycopg.Connection,
        shipment_id: int,
        *,
        actor_id: int,
        tracking_nr: str | None = None,
    ) -> tuple[ShipmentOverview, list[int]]:
        """Mark the cards ``SHIPPED`` with a ``SHIPMENT`` log row each, close the
        shipment, and mark every bag whose last card just left as ``EMPTY``.

        Returns ``(shipment, emptied_bag_ids)``. Cards are never deleted.
        """
        with conn.transaction():
            shipment = self._lock_shipment(conn, shipment_id)
            assert_shipment_transition(shipment.status, ShipmentStatus.SHIPPED)
            cards = self._lock_shipment_cards(conn, shipment_id)
            if not cards:
                raise ConflictError(f"Shipment {shipment_id} has no cards")
            for card in cards:
                if card.status is not CardStatus.PENDING_SHIPMENT:
                    raise ConflictError(
                        f"Card {card.unik_kort_id} is {card.status.value}, not PENDING_SHIPMENT"
                    )

            self._set_status(conn, cards, CardStatus.SHIPPED)
            conn.execute("UPDATE shipment_items SET picked_at = NOW() WHERE shipment_id = %s",
                         (shipment_id,))
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type, "
                    "reference_id, actor_user_id) VALUES (%s, %s, %s, %s, %s, %s)",
                    [(card.unik_kort_id, card.current_owner_id, card.current_owner_id,
                      OwnershipEventType.SHIPMENT.value, f"shipment-{shipment_id}", actor_id)
                     for card in cards],
                )
            conn.execute(
                "UPDATE shipments SET status = 'SHIPPED', shipped_at = NOW(), tracking_nr = %s "
                "WHERE shipment_id = %s",
                (tracking_nr, shipment_id),
            )

            bag_ids = sorted({card.inventar_id for card in cards})
            conn.execute(
                "SELECT inventar_id FROM inventory_bags WHERE inventar_id = ANY(%s) "
                "ORDER BY inventar_id FOR UPDATE",
                (bag_ids,),
            )
            emptied = [r["inventar_id"] for r in conn.execute(
                """
                UPDATE inventory_bags b SET status = 'EMPTY'
                WHERE b.inventar_id = ANY(%s) AND b.status = 'ACTIVE'
                  AND NOT EXISTS (SELECT 1 FROM card_items c
                                  WHERE c.inventar_id = b.inventar_id AND c.status <> 'SHIPPED')
                RETURNING b.inventar_id
                """,
                (bag_ids,),
            ).fetchall()]
            emptied.sort()
            if emptied:
                conn.execute(
                    "UPDATE system_settings SET active_bag_id = NULL, active_set_code = 'ALL', "
                    "updated_at = NOW() WHERE active_bag_id = ANY(%s)",
                    (emptied,),
                )
            return self.get_shipment(conn, shipment_id), emptied


    # ------------------------------------------------------- trade & buyback

    _TRANSFERABLE = frozenset({CardStatus.IN_VAULT, CardStatus.LOCKED_IN_TRADE})

    def _transfer(
        self,
        conn: psycopg.Connection,
        *,
        trade_type: RequestType,
        cards: Sequence[CardItem],
        targets: dict[UUID, int],
        actor_id: int,
        reference_id: str,
    ) -> TradeOutcome:
        """Shared core: lock users, validate, move ownership, add credit, write logs.

        The caller has already locked ``cards`` (FOR UPDATE, in id order).
        """
        user_ids = sorted({c.current_owner_id for c in cards} | set(targets.values()))
        roles = {
            r["user_id"]: UserRole(r["role"])
            for r in conn.execute(
                "SELECT user_id, role FROM users WHERE user_id = ANY(%s) ORDER BY user_id FOR UPDATE",
                (user_ids,),
            ).fetchall()
        }
        missing = sorted(set(targets.values()) - set(roles))
        if missing:
            raise NotFoundError(f"Unknown user(s): {', '.join(map(str, missing))}")

        for card in cards:
            to_user = targets[card.unik_kort_id]
            if trade_type is RequestType.BUYBACK and roles[to_user] is not UserRole.SYSTEM_COMPANY:
                raise BadRequestError("A BUYBACK must transfer cards to SYSTEM_COMPANY")
            if card.status not in self._TRANSFERABLE:
                raise ConflictError(f"Card {card.unik_kort_id} is {card.status.value}")
            if roles[card.current_owner_id] is not UserRole.CUSTOMER:
                raise ConflictError(f"Card {card.unik_kort_id} is not owned by a customer")
            if trade_type is RequestType.TRADE:
                if roles[to_user] is not UserRole.CUSTOMER:
                    raise ConflictError(f"User {to_user} is not a customer")
                if to_user == card.current_owner_id:
                    raise ConflictError(f"Card {card.unik_kort_id} already belongs to user {to_user}")

        updated: list[CardItem] = []
        for card in cards:
            row = conn.execute(
                f"UPDATE card_items SET current_owner_id = %s, status = 'IN_VAULT' "
                f"WHERE unik_kort_id = %s RETURNING {_CARD_COLUMNS}",
                (targets[card.unik_kort_id], card.unik_kort_id),
            ).fetchone()
            updated.append(_to_card(row))

        credit_deltas: dict[int, int] = {}
        if trade_type is RequestType.BUYBACK:
            for card in cards:  # MVP: +1 store credit per bought card (FR-018)
                credit_deltas[card.current_owner_id] = credit_deltas.get(card.current_owner_id, 0) + 1
            for user_id, delta in sorted(credit_deltas.items()):
                conn.execute(
                    "UPDATE users SET store_credit = store_credit + %s WHERE user_id = %s",
                    (delta, user_id),
                )

        event = (OwnershipEventType.BUYBACK if trade_type is RequestType.BUYBACK
                 else OwnershipEventType.TRADE)
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type, "
                "reference_id, actor_user_id) VALUES (%s, %s, %s, %s, %s, %s)",
                [(card.unik_kort_id, card.current_owner_id, targets[card.unik_kort_id],
                  event.value, reference_id, actor_id) for card in cards],
            )
        return TradeOutcome(tuple(sorted(updated, key=lambda c: str(c.unik_kort_id))), credit_deltas)

    def execute_trade_or_buyback(
        self,
        conn: psycopg.Connection,
        *,
        trade_type: RequestType,
        transfers: Sequence[tuple[UUID, int]],
        actor_id: int,
        reference_id: str,
    ) -> TradeOutcome:
        """FR-018/FR-019: move each card to its ``to_user_id`` in ONE transaction.

        TRADE: to another customer. BUYBACK: to SYSTEM_COMPANY, +1 store credit
        per card to the seller. Cards must be ``IN_VAULT`` or ``LOCKED_IN_TRADE``
        and owned by a customer; they end ``IN_VAULT`` in the same bag. Any error
        (validation, a failed log insert, ...) rolls everything back.
        """
        if trade_type not in (RequestType.TRADE, RequestType.BUYBACK):
            raise ValidationError(f"{trade_type.value} is not a trade")
        if not transfers:
            raise BadRequestError("At least one transfer is required")
        card_ids = [card_id for card_id, _ in transfers]
        if len(set(card_ids)) != len(card_ids):
            raise BadRequestError("The same card appears more than once")

        with conn.transaction():
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (sorted(card_ids, key=str),),
            ).fetchall()
            missing = set(card_ids) - {r["unik_kort_id"] for r in rows}
            if missing:
                raise NotFoundError(f"Unknown card(s): {', '.join(sorted(map(str, missing)))}")
            return self._transfer(
                conn, trade_type=trade_type, cards=[_to_card(r) for r in rows],
                targets=dict(transfers), actor_id=actor_id, reference_id=reference_id,
            )

    def execute_buyback_request(
        self,
        conn: psycopg.Connection,
        *,
        user_id: int,
        actor_id: int,
        reference_id: str,
        inventar_id: int | None = None,
        card_ids: Sequence[UUID] | None = None,
    ) -> RequestOutcome:
        """BUYBACK via ``POST /requests``: the request rules pick the cards (the
        user's ``IN_VAULT`` cards only), then the shared core sells them to
        SYSTEM_COMPANY with +1 store credit each, atomically."""
        with conn.transaction():
            cards = self._lock_request_targets(
                conn, user_id=user_id, inventar_id=inventar_id, card_ids=card_ids
            )
            row = conn.execute(
                "SELECT user_id FROM users WHERE role = %s", (UserRole.SYSTEM_COMPANY.value,)
            ).fetchone()
            if row is None:
                raise NotFoundError("SYSTEM_COMPANY account is missing")
            company_id = row["user_id"]
            outcome = self._transfer(
                conn, trade_type=RequestType.BUYBACK, cards=cards,
                targets={c.unik_kort_id: company_id for c in cards},
                actor_id=actor_id, reference_id=reference_id,
            )
            return RequestOutcome(outcome.cards, CardStatus.IN_VAULT, new_owner_id=company_id)

    # ------------------------------------------------------- trade proposals (T091)

    def _hydrate_proposals(
        self, conn: psycopg.Connection, prop_rows: list[dict]
    ) -> list[TradeProposal]:
        if not prop_rows:
            return []
        proposal_ids = [r["proposal_id"] for r in prop_rows]
        offer_rows = conn.execute(
            "SELECT proposal_id, unik_kort_id FROM trade_proposal_offers "
            "WHERE proposal_id = ANY(%s) ORDER BY proposal_id, unik_kort_id",
            (proposal_ids,),
        ).fetchall()
        offers_by_prop: dict[int, list[UUID]] = {pid: [] for pid in proposal_ids}
        for o in offer_rows:
            offers_by_prop[o["proposal_id"]].append(o["unik_kort_id"])

        all_card_ids = sorted(
            {r["wanted_card_id"] for r in prop_rows}
            | {o["unik_kort_id"] for o in offer_rows},
            key=str,
        )
        card_rows = conn.execute(
            f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s)",
            (all_card_ids,),
        ).fetchall() if all_card_ids else []
        cards_by_id = {r["unik_kort_id"]: _to_card(r) for r in card_rows}

        univ_ids = sorted({c.univ_kort_id for c in cards_by_id.values()})
        catalog_by_id = {
            r["univ_kort_id"]: CardCatalogEntry(
                univ_kort_id=r["univ_kort_id"], name=r["name"], set_code=r["set_code"],
                card_number=r["card_number"], variant=r["variant"],
                cardmarket_product_id=r["cardmarket_product_id"], image_url=r["image_url"],
                cached_price=r["cached_price"], price_updated_at=r["price_updated_at"],
            )
            for r in conn.execute(
                "SELECT * FROM card_catalog WHERE univ_kort_id = ANY(%s)", (univ_ids,)
            ).fetchall()
        } if univ_ids else {}

        user_ids = sorted(
            {r["from_user_id"] for r in prop_rows}
            | {r["to_user_id"] for r in prop_rows}
            | {c.current_owner_id for c in cards_by_id.values()}
        )
        users_by_id = {
            r["user_id"]: User(
                user_id=r["user_id"], name=r["name"], email=r["email"], role=UserRole(r["role"]),
                twitch_name=r["twitch_name"], store_credit=r["store_credit"],
                created_at=r["created_at"],
            )
            for r in conn.execute(
                "SELECT user_id, name, email, role, twitch_name, store_credit, created_at "
                "FROM users WHERE user_id = ANY(%s)",
                (user_ids,),
            ).fetchall()
        } if user_ids else {}

        def card_detail(cid: UUID) -> BagCardDetail:
            item = cards_by_id[cid]
            return BagCardDetail(
                item=item,
                owner=users_by_id[item.current_owner_id],
                card=catalog_by_id[item.univ_kort_id],
            )

        return [
            TradeProposal(
                proposal_id=r["proposal_id"],
                from_user=users_by_id[r["from_user_id"]],
                to_user=users_by_id[r["to_user_id"]],
                wanted_card=card_detail(r["wanted_card_id"]),
                offered_cards=tuple(card_detail(cid) for cid in offers_by_prop[r["proposal_id"]]),
                status=TradeProposalStatus(r["status"]),
                created_at=r["created_at"],
                resolved_at=r["resolved_at"],
            )
            for r in prop_rows
        ]

    def list_trade_proposals(
        self,
        conn: psycopg.Connection,
        *,
        user_id: int | None = None,
        status: TradeProposalStatus | None = None,
    ) -> list[TradeProposal]:
        clauses: list[str] = []
        params: list[object] = []
        if user_id is not None:
            clauses.append("(from_user_id = %s OR to_user_id = %s)")
            params.extend([user_id, user_id])
        if status is not None:
            clauses.append("status = %s")
            params.append(status.value)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"SELECT proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
            f"created_at, resolved_at FROM trade_proposals {where_sql} "
            f"ORDER BY created_at DESC, proposal_id DESC",
            params,
        ).fetchall()
        return self._hydrate_proposals(conn, rows)

    def create_trade_proposal(
        self,
        conn: psycopg.Connection,
        *,
        from_user_id: int,
        to_user_id: int,
        wanted_card_id: UUID,
        offered_card_ids: Sequence[UUID],
    ) -> TradeProposal:
        if from_user_id == to_user_id:
            raise BadRequestError("Cannot create a trade proposal with yourself")
        if wanted_card_id in offered_card_ids:
            raise BadRequestError("wanted_card_id cannot also appear in offered_card_ids")
        if len(set(offered_card_ids)) != len(offered_card_ids):
            raise BadRequestError("Duplicate card in offered_card_ids")

        with conn.transaction():
            user_ids = sorted([from_user_id, to_user_id])
            roles = {
                r["user_id"]: UserRole(r["role"])
                for r in conn.execute(
                    "SELECT user_id, role FROM users WHERE user_id = ANY(%s) ORDER BY user_id FOR UPDATE",
                    (user_ids,),
                ).fetchall()
            }
            missing_users = [uid for uid in user_ids if uid not in roles]
            if missing_users:
                raise NotFoundError(f"Unknown user(s): {', '.join(map(str, missing_users))}")
            for uid in user_ids:
                if roles[uid] is not UserRole.CUSTOMER:
                    raise ConflictError(f"User {uid} is not a customer")

            all_ids = sorted([wanted_card_id, *offered_card_ids], key=str)
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (all_ids,),
            ).fetchall()
            cards_by_id = {r["unik_kort_id"]: _to_card(r) for r in rows}
            missing_cards = set(all_ids) - set(cards_by_id)
            if missing_cards:
                raise NotFoundError(f"Unknown card(s): {', '.join(sorted(map(str, missing_cards)))}")

            wanted = cards_by_id[wanted_card_id]
            if wanted.current_owner_id != to_user_id:
                raise ConflictError(f"Card {wanted_card_id} does not belong to user {to_user_id}")
            assert_card_requestable(wanted)

            offered_cards = [cards_by_id[cid] for cid in offered_card_ids]
            for card in offered_cards:
                if card.current_owner_id != from_user_id:
                    raise ConflictError(f"Card {card.unik_kort_id} does not belong to user {from_user_id}")
                assert_card_requestable(card)

            self._set_status(conn, [wanted, *offered_cards], CardStatus.LOCKED_IN_TRADE)
            prop_row = conn.execute(
                "INSERT INTO trade_proposals (from_user_id, to_user_id, wanted_card_id, status) "
                "VALUES (%s, %s, %s, 'PENDING') "
                "RETURNING proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
                "created_at, resolved_at",
                (from_user_id, to_user_id, wanted_card_id),
            ).fetchone()
            if offered_card_ids:
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO trade_proposal_offers (proposal_id, unik_kort_id) "
                        "VALUES (%s, %s)",
                        [(prop_row["proposal_id"], cid) for cid in offered_card_ids],
                    )
            return self._hydrate_proposals(conn, [prop_row])[0]

    def accept_trade_proposal(
        self,
        conn: psycopg.Connection,
        proposal_id: int,
        *,
        actor_id: int,
        reference_id: str,
    ) -> TradeProposal:
        with conn.transaction():
            prop = conn.execute(
                "SELECT proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
                "created_at, resolved_at FROM trade_proposals WHERE proposal_id = %s FOR UPDATE",
                (proposal_id,),
            ).fetchone()
            if prop is None:
                raise NotFoundError(f"Trade proposal {proposal_id} not found")
            assert_trade_proposal_transition(
                TradeProposalStatus(prop["status"]), TradeProposalStatus.ACCEPTED
            )

            offered_ids = [
                r["unik_kort_id"]
                for r in conn.execute(
                    "SELECT unik_kort_id FROM trade_proposal_offers "
                    "WHERE proposal_id = %s ORDER BY unik_kort_id",
                    (proposal_id,),
                ).fetchall()
            ]
            all_ids = sorted([prop["wanted_card_id"], *offered_ids], key=str)
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (all_ids,),
            ).fetchall()
            cards_by_id = {r["unik_kort_id"]: _to_card(r) for r in rows}

            wanted = cards_by_id[prop["wanted_card_id"]]
            if wanted.current_owner_id != prop["to_user_id"] or wanted.status is not CardStatus.LOCKED_IN_TRADE:
                raise ConflictError(
                    f"Wanted card {wanted.unik_kort_id} is no longer locked in trade for user {prop['to_user_id']}"
                )
            for cid in offered_ids:
                card = cards_by_id[cid]
                if card.current_owner_id != prop["from_user_id"] or card.status is not CardStatus.LOCKED_IN_TRADE:
                    raise ConflictError(
                        f"Offered card {cid} is no longer locked in trade for user {prop['from_user_id']}"
                    )

            targets: dict[UUID, int] = {prop["wanted_card_id"]: prop["from_user_id"]}
            for cid in offered_ids:
                targets[cid] = prop["to_user_id"]

            self._transfer(
                conn,
                trade_type=RequestType.TRADE,
                cards=[cards_by_id[cid] for cid in all_ids],
                targets=targets,
                actor_id=actor_id,
                reference_id=reference_id,
            )
            updated_prop = conn.execute(
                "UPDATE trade_proposals SET status = 'ACCEPTED', resolved_at = NOW() "
                "WHERE proposal_id = %s "
                "RETURNING proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
                "created_at, resolved_at",
                (proposal_id,),
            ).fetchone()
            return self._hydrate_proposals(conn, [updated_prop])[0]

    def cancel_trade_proposal(
        self,
        conn: psycopg.Connection,
        proposal_id: int,
    ) -> TradeProposal:
        with conn.transaction():
            prop = conn.execute(
                "SELECT proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
                "created_at, resolved_at FROM trade_proposals WHERE proposal_id = %s FOR UPDATE",
                (proposal_id,),
            ).fetchone()
            if prop is None:
                raise NotFoundError(f"Trade proposal {proposal_id} not found")
            assert_trade_proposal_transition(
                TradeProposalStatus(prop["status"]), TradeProposalStatus.CANCELLED
            )

            offered_ids = [
                r["unik_kort_id"]
                for r in conn.execute(
                    "SELECT unik_kort_id FROM trade_proposal_offers "
                    "WHERE proposal_id = %s ORDER BY unik_kort_id",
                    (proposal_id,),
                ).fetchall()
            ]
            all_ids = sorted([prop["wanted_card_id"], *offered_ids], key=str)
            rows = conn.execute(
                f"SELECT {_CARD_COLUMNS} FROM card_items WHERE unik_kort_id = ANY(%s) "
                "ORDER BY unik_kort_id FOR UPDATE",
                (all_ids,),
            ).fetchall()
            locked = [_to_card(r) for r in rows if r["status"] == CardStatus.LOCKED_IN_TRADE.value]
            if locked:
                self._set_status(conn, locked, CardStatus.IN_VAULT)

            updated_prop = conn.execute(
                "UPDATE trade_proposals SET status = 'CANCELLED', resolved_at = NOW() "
                "WHERE proposal_id = %s "
                "RETURNING proposal_id, from_user_id, to_user_id, wanted_card_id, status, "
                "created_at, resolved_at",
                (proposal_id,),
            ).fetchone()
            return self._hydrate_proposals(conn, [updated_prop])[0]
