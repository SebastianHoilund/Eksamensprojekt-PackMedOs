"""Idempotent demo data seeder for manual walkthrough of US-01 through US-12.

Run inside the running backend container:
    docker compose exec backend python -m vault.persistence.seed_demo

Resets demo rows (orders, bags, cards, ownership logs, shipments, customers)
while preserving the configured ADMIN account and system accounts so an active
browser session stays valid.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt

from vault.config import load_config
from vault.persistence.catalog_sync import (
    ACTIVE_PACKMEDOS_SETS,
    INACTIVE_LEGACY_SETS,
    SUPPORTED_SETS,
    load_bundled_catalog,
    load_bundled_sets,
)
from vault.persistence.db import init_database, transaction

DEMO_CUSTOMER_PASSWORD = "Customer123!"

# The multi-set catalog (all SUPPORTED_SETS + 9 basic Energy cards).
DEMO_SET_CODES = (*SUPPORTED_SETS, "ENERGY")


def seed_demo() -> None:
    """Reset demo tables and populate predictable test data for US-01..US-12."""
    cfg = load_config()
    pool = init_database(cfg)
    now = datetime.now(timezone.utc)
    pw_hash = bcrypt.hashpw(
        DEMO_CUSTOMER_PASSWORD.encode("utf-8"), bcrypt.gensalt()
    ).decode("ascii")

    try:
        with transaction(pool) as conn:
            # 1. Reset demo rows while keeping ADMIN + system accounts intact.
            conn.execute(
                "UPDATE system_settings "
                "SET active_bag_id = NULL, active_set_code = 'ALL', "
                "    bulk_threshold_dkk = 10.00, vault_aging_days = 60, "
                "    updated_at = NOW() "
                "WHERE config_id = 1"
            )
            conn.execute(
                "TRUNCATE TABLE trade_proposal_offers, trade_proposals, "
                "shipment_items, shipments, ownership_logs, "
                "card_items, inventory_bags, orders RESTART IDENTITY CASCADE"
            )
            conn.execute("DELETE FROM users WHERE role = 'CUSTOMER'")

            # 2. Fetch ADMIN and system accounts.
            sys_rows = conn.execute(
                "SELECT role, user_id FROM users "
                "WHERE role IN ('ADMIN', 'SYSTEM_COMPANY', 'SYSTEM_DONATION')"
            ).fetchall()
            roles = {r["role"]: r["user_id"] for r in sys_rows}
            admin_id = roles["ADMIN"]
            company_id = roles["SYSTEM_COMPANY"]
            donation_id = roles["SYSTEM_DONATION"]

            # 3. Load 100% of cards for the bundled PackMedOs assortment sets
            #    (+ inactive legacy sets) from the offline catalog snapshot, then
            #    mark seeded catalog prices fresh so the demo stream does not
            #    depend on the external pricing API.
            load_bundled_sets(conn, reset_active=True)
            catalog_loaded = load_bundled_catalog(conn, mark_fresh=True)
            conn.execute(
                "UPDATE card_catalog SET name = 'Cinderace ex' WHERE univ_kort_id = 'sv7-028'"
            )
            conn.execute(
                "UPDATE card_catalog SET price_updated_at = %s "
                "WHERE cached_price IS NOT NULL AND set_code = ANY(%s)",
                (now, list(DEMO_SET_CODES)),
            )

            # 4. Create 4 GDPR-minimised customers (Mads & Anna can log in for US-10/US-12).
            def add_customer(
                name: str,
                twitch: str | None,
                email: str,
                *,
                with_pw: bool = False,
                credit: int = 0,
            ) -> int:
                return conn.execute(
                    "INSERT INTO users (name, twitch_name, email, password_hash, store_credit, role) "
                    "VALUES (%s, %s, %s, %s, %s, 'CUSTOMER') RETURNING user_id",
                    (name, twitch, email, pw_hash if with_pw else None, credit),
                ).fetchone()["user_id"]

            mads_id = add_customer(
                "Mads K.", "MadsTCG", "mads@example.dk", with_pw=True, credit=2
            )
            anna_id = add_customer(
                "Anna J.", "AnnaDraws", "anna@example.dk", with_pw=True, credit=0
            )
            anne_id = add_customer(
                "Anne Marie N.", "AnneMarieTCG", "annemarie@example.dk"
            )
            soeren_id = add_customer("Søren Ø.", None, "soeren@example.dk")

            # 5. Insert 4 of the shopify-mock orders (#1042-#1045) with one
            #    order_items row per line. #1046-#1048 stay unsynced so US-01
            #    "Synkronisér ordrer" imports them live (incl. mixed sets).
            def add_order(
                shopify_id: int,
                order_number: int,
                user_id: int,
                lines: tuple[tuple[str, str | None, int], ...],
                set_code: str | None,
            ) -> tuple[int, dict[str | None, int]]:
                pack_count = sum(qty for _, _, qty in lines)
                summary = ", ".join(f"{qty}x {title}" for title, _, qty in lines)
                order_id = conn.execute(
                    "INSERT INTO orders "
                    "  (shopify_order_id, shopify_order_number, user_id, "
                    "   pack_count, line_summary, set_code) "
                    "VALUES (%s, %s, %s, %s, %s, %s) RETURNING order_id",
                    (shopify_id, order_number, user_id, pack_count, summary, set_code),
                ).fetchone()["order_id"]
                items: dict[str | None, int] = {}
                for title, line_set, qty in lines:
                    items[line_set] = conn.execute(
                        "INSERT INTO order_items (order_id, product_title, set_code, pack_count) "
                        "VALUES (%s, %s, %s, %s) RETURNING order_item_id",
                        (order_id, title, line_set, qty),
                    ).fetchone()["order_item_id"]
                return order_id, items

            o1042, i1042 = add_order(
                5182934012, 1042, mads_id, (("Pokémon 151 Booster Pack", "sv3pt5", 3),), "sv3pt5"
            )
            o1043, i1043 = add_order(
                5182934013, 1043, anna_id, (("Stellar Crown Booster Pack", "sv7", 2),), "sv7"
            )
            o1044, i1044 = add_order(
                5182934014,
                1044,
                anne_id,
                (
                    ("Pokémon 151 Booster Pack", "sv3pt5", 1),
                    ("Stellar Crown Booster Pack", "sv7", 1),
                ),
                None,
            )
            o1045, _ = add_order(
                5182934015, 1045, soeren_id, (("Mystery Booster Pack", None, 4),), None
            )

            # 6. Create 5 sequential bags (#1-#5), each opened from one order line.
            def add_bag(order_id: int, item_id: int, set_code: str, status: str = "ACTIVE") -> int:
                return conn.execute(
                    "INSERT INTO inventory_bags (original_order_id, order_item_id, set_code, status) "
                    "VALUES (%s, %s, %s, %s) RETURNING inventar_id",
                    (order_id, item_id, set_code, status),
                ).fetchone()["inventar_id"]

            bag1 = add_bag(o1042, i1042["sv3pt5"], "sv3pt5")  # Shared ownership + aging >60d + LOCKED_IN_TRADE
            bag2 = add_bag(o1042, i1042["sv3pt5"], "sv3pt5")  # Fresh sv3pt5 bag ready for Live Stream & FR-010 fix
            bag3 = add_bag(o1044, i1044["sv3pt5"], "sv3pt5")  # Whole-bag picklist -> auto EMPTY on SHIPPED
            bag4 = add_bag(o1044, i1044["sv7"], "sv7")        # Partial-bag picklist -> stays ACTIVE on SHIPPED
            bag5 = add_bag(o1043, i1043["sv7"], "sv7", "EMPTY")  # Already SHIPPED & EMPTY (US-06 + US-10 history)

            def add_card(
                univ_id: str,
                bag_id: int,
                orig_owner: int,
                cur_owner: int,
                status: str,
                is_hit: bool,
                days_ago: int,
                extra_event: tuple[str, int, int, str] | None = None,
            ):
                created = now - timedelta(days=days_ago)
                cid = conn.execute(
                    "INSERT INTO card_items "
                    "  (univ_kort_id, inventar_id, current_owner_id, status, is_hit, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s) RETURNING unik_kort_id",
                    (univ_id, bag_id, cur_owner, status, is_hit, created),
                ).fetchone()["unik_kort_id"]
                conn.execute(
                    "INSERT INTO ownership_logs "
                    "  (unik_kort_id, from_user_id, to_user_id, type, reference_id, actor_user_id, created_at) "
                    "VALUES (%s, NULL, %s, 'INIT', %s, %s, %s)",
                    (cid, orig_owner, f"bag-{bag_id}", admin_id, created),
                )
                if extra_event:
                    ev_type, from_u, to_u, ref = extra_event
                    conn.execute(
                        "INSERT INTO ownership_logs "
                        "  (unik_kort_id, from_user_id, to_user_id, type, reference_id, actor_user_id, created_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (cid, from_u, to_u, ev_type, ref, admin_id, created + timedelta(hours=2)),
                    )
                return cid

            # Bag #1: shared ownership (Mads + Anna + Donation) + aging (75d, 70d, 45d) + LOCKED_IN_TRADE
            c_mads_hit_old = add_card("sv3pt5-199", bag1, mads_id, mads_id, "IN_VAULT", True, 75)
            c_mads_bulk_45d = add_card("sv3pt5-001", bag1, mads_id, mads_id, "IN_VAULT", False, 45)
            c_mads_locked = add_card("sv3pt5-009", bag1, mads_id, mads_id, "LOCKED_IN_TRADE", True, 12)
            c_anna_traded = add_card(
                "sv3pt5-151",
                bag1,
                mads_id,
                anna_id,
                "IN_VAULT",
                True,
                70,
                ("TRADE", mads_id, anna_id, "seed-trade-1"),
            )
            add_card(
                "sv3pt5-004",
                bag1,
                mads_id,
                donation_id,
                "IN_VAULT",
                False,
                20,
                ("DONATION", mads_id, donation_id, "seed-donation-1"),
            )

            # Bag #2: ready for Live Stream (sv3pt5) + 1 card for inline FR-010 correction
            c_stream_fix = add_card("sv3pt5-025", bag2, mads_id, mads_id, "IN_VAULT", False, 1)

            # Bag #3: all 2 cards in open shipment #1 -> "Tag hele pose #3" -> becomes EMPTY
            c_anne_b3_1 = add_card("sv3pt5-173", bag3, anne_id, anne_id, "PENDING_SHIPMENT", True, 10)
            c_anne_b3_2 = add_card("sv3pt5-007", bag3, anne_id, anne_id, "PENDING_SHIPMENT", False, 10)

            # Bag #4: 1 of 2 cards in open shipment #1 -> partial pick -> stays ACTIVE
            c_anne_b4_pick = add_card("sv7-170", bag4, anne_id, anne_id, "PENDING_SHIPMENT", True, 8)
            c_anne_b4_stay = add_card("sv7-028", bag4, anne_id, anne_id, "IN_VAULT", True, 8)

            # Bag #5: already SHIPPED & EMPTY (US-06 EMPTY filter + US-10 history)
            c_anna_shipped = add_card("sv7-001", bag5, anna_id, anna_id, "SHIPPED", False, 90)

            # 7. Create 2 shipments: #1 REQUESTED (Anne Marie) & #2 SHIPPED (Anna)
            ship1 = conn.execute(
                "INSERT INTO shipments (user_id, status) VALUES (%s, 'REQUESTED') RETURNING shipment_id",
                (anne_id,),
            ).fetchone()["shipment_id"]
            for cid in (c_anne_b3_1, c_anne_b3_2, c_anne_b4_pick):
                conn.execute(
                    "INSERT INTO shipment_items (shipment_id, unik_kort_id) VALUES (%s, %s)",
                    (ship1, cid),
                )

            ship2 = conn.execute(
                "INSERT INTO shipments (user_id, status, tracking_nr, shipped_at) "
                "VALUES (%s, 'SHIPPED', 'DK-DEMO-9001', %s) RETURNING shipment_id",
                (anna_id, now - timedelta(days=5)),
            ).fetchone()["shipment_id"]
            conn.execute(
                "INSERT INTO shipment_items (shipment_id, unik_kort_id, picked_at) "
                "VALUES (%s, %s, %s)",
                (ship2, c_anna_shipped, now - timedelta(days=5)),
            )
            conn.execute(
                "INSERT INTO ownership_logs "
                "  (unik_kort_id, from_user_id, to_user_id, type, reference_id, actor_user_id, created_at) "
                "VALUES (%s, %s, %s, 'SHIPMENT', %s, %s, %s)",
                (
                    c_anna_shipped,
                    anna_id,
                    anna_id,
                    f"shipment-{ship2}",
                    admin_id,
                    now - timedelta(days=5),
                ),
            )
    finally:
        pool.close()

    print("=== DEMO SEED FAERDIG ===")
    print(
        f"Katalog:        {catalog_loaded} kort indlaest for {len(SUPPORTED_SETS)} saet "
        f"({len(ACTIVE_PACKMEDOS_SETS)} aktive + {len(INACTIVE_LEGACY_SETS)} inaktivt) + 9 ENERGY"
    )
    print("Kunder:")
    print(f"  Mads K.       user_id={mads_id}  twitch=MadsTCG      login=mads@example.dk / {DEMO_CUSTOMER_PASSWORD}  (store_credit=2)")
    print(f"  Anna J.       user_id={anna_id}  twitch=AnnaDraws    login=anna@example.dk / {DEMO_CUSTOMER_PASSWORD}  (store_credit=0)")
    print(f"  Anne Marie N. user_id={anne_id}  twitch=AnneMarieTCG (ingen login)")
    print(f"  Soeren Oe.    user_id={soeren_id}  twitch=-            (ingen login)")
    print(f"Systemkonti:    SYSTEM_COMPANY={company_id}, SYSTEM_DONATION={donation_id}")
    print(f"Poser:          #{bag1} ACTIVE (delt ejerskab), #{bag2} ACTIVE (sv3pt5 stream), #{bag3} ACTIVE (hel pluk), #{bag4} ACTIVE (delpluk), #{bag5} EMPTY")
    print(f"Forsendelser:   #{ship1} REQUESTED (Anne Marie), #{ship2} SHIPPED (Anna)")
    print("Udvalgte unik_kort_id til UI/Swagger-test:")
    print(f"  Mads IN_VAULT (75d, Hit, Pose #1):     {c_mads_hit_old}")
    print(f"  Mads IN_VAULT (45d, Bulk, Pose #1):    {c_mads_bulk_45d}")
    print(f"  Mads LOCKED_IN_TRADE (Hit, Pose #1):   {c_mads_locked}")
    print(f"  Anna IN_VAULT (70d, Hit, Pose #1):     {c_anna_traded}")
    print(f"  Mads IN_VAULT (1d, Bulk, Pose #2):     {c_stream_fix}")
    print(f"  Anne IN_VAULT (8d, Hit, Pose #4):      {c_anne_b4_stay}")


if __name__ == "__main__":
    seed_demo()
