"""US9 integration tests: login, fail-closed 401/403, system accounts, audit triggers.

Written test-first from spec.md (US9 scenarios 1–2), research.md R6 (JWT
claims, fail-closed rules) and contracts/swagger.json (POST /api/v1/auth/tokens).
Expected red state until T018–T020: the login tests fail (404) and the RBAC
tests error because ``vault.presentation.dependencies`` does not exist yet.
The DB-trigger tests already pass against schema.sql (T007).

No protected business endpoint exists in this phase, so the RBAC tests mount
probe routes guarded by the real dependencies. Assumed contract (T019):
  * ``require_admin`` — FastAPI dependency; 401 for missing/invalid/expired
    token, 403 for a valid non-ADMIN token.
  * ``require_self_or_admin`` — reads the ``user_id`` path parameter; ADMIN
    passes, a CUSTOMER passes only for their own ``user_id``, otherwise 403.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import psycopg
import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from vault.persistence import db

TOKENS_URL = "/api/v1/auth/tokens"
ADMIN_PROBE = "/__probe/admin"
SELF_PROBE = "/__probe/users/{user_id}"


def _assert_error(response, status: int) -> dict:
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] and body["error"]["message"]
    return body["error"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def api(app) -> TestClient:
    """App with probe routes guarded by the real RBAC dependencies."""
    from vault.presentation.dependencies import require_admin, require_self_or_admin

    probe = APIRouter()

    @probe.get(ADMIN_PROBE, dependencies=[Depends(require_admin)])
    def admin_only():
        return {"ok": True}

    @probe.get(SELF_PROBE, dependencies=[Depends(require_self_or_admin)])
    def self_or_admin(user_id: int):
        return {"ok": True, "user_id": user_id}

    app.include_router(probe)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def card_with_init_log(db_pool, customer_id):
    """One registered card plus its INIT ownership log; returns (unik_kort_id, log_id)."""
    with db.transaction(db_pool) as conn:
        order_id = conn.execute(
            "INSERT INTO orders (shopify_order_id, shopify_order_number, user_id, pack_count, line_summary) "
            "VALUES (900001, 9001, %s, 1, '1x Pokémon 151 Booster Pack') RETURNING order_id",
            (customer_id,),
        ).fetchone()["order_id"]
        bag_id = conn.execute(
            "INSERT INTO inventory_bags (original_order_id) VALUES (%s) RETURNING inventar_id",
            (order_id,),
        ).fetchone()["inventar_id"]
        card_id = conn.execute(
            "INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, is_hit) "
            "VALUES ('sv3pt5-199', %s, %s, TRUE) RETURNING unik_kort_id",
            (bag_id, customer_id),
        ).fetchone()["unik_kort_id"]
        log_id = conn.execute(
            "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) "
            "VALUES (%s, %s, 'INIT') RETURNING log_id",
            (card_id, customer_id),
        ).fetchone()["log_id"]
    return card_id, log_id


def _set_password(db_pool, email: str, password: str) -> None:
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    with db.transaction(db_pool) as conn:
        conn.execute("UPDATE users SET password_hash = %s WHERE email = %s", (hashed, email))


def _email_of_role(db_pool, role: str) -> str:
    with db_pool.connection() as conn:
        return conn.execute("SELECT email FROM users WHERE role = %s", (role,)).fetchone()["email"]


# ---------------------------------------------------------------------------
# POST /api/v1/auth/tokens
# ---------------------------------------------------------------------------


def test_admin_login_issues_bearer_jwt(client, test_config, admin_id):
    response = client.post(
        TOKENS_URL,
        json={"email": test_config.admin_email, "password": test_config.admin_password},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"].lower() == "bearer"
    assert body["expires_in"] == test_config.jwt_expire_minutes * 60
    assert body["user"]["user_id"] == admin_id
    assert body["user"]["role"] == "ADMIN"
    assert body["user"]["email"] == test_config.admin_email
    assert "password_hash" not in body["user"] and "password" not in response.text

    claims = jwt.decode(body["access_token"], test_config.jwt_secret, algorithms=["HS256"])
    assert claims["sub"] == str(admin_id)
    assert claims["role"] == "ADMIN"
    assert claims["exp"] - claims["iat"] == test_config.jwt_expire_minutes * 60


def test_issued_token_is_accepted_by_protected_route(api, test_config):
    token = api.post(
        TOKENS_URL,
        json={"email": test_config.admin_email, "password": test_config.admin_password},
    ).json()["access_token"]
    assert api.get(ADMIN_PROBE, headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_wrong_password_and_unknown_email_are_indistinguishable(client, test_config, clean_db):
    wrong_pw = client.post(TOKENS_URL, json={"email": test_config.admin_email, "password": "wrong"})
    unknown = client.post(
        TOKENS_URL, json={"email": "nobody@example.invalid", "password": test_config.admin_password}
    )
    err_wrong = _assert_error(wrong_pw, 401)
    err_unknown = _assert_error(unknown, 401)
    assert err_wrong == err_unknown  # no user enumeration
    assert "access_token" not in wrong_pw.text


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "admin@example.invalid"},
        {"password": "x"},
        {"email": "not-an-email", "password": "x"},
        {"email": 123, "password": "x"},
    ],
)
def test_login_payload_validation(client, clean_db, payload):
    _assert_error(client.post(TOKENS_URL, json=payload), 422)


@pytest.mark.parametrize("role", ["SYSTEM_COMPANY", "SYSTEM_DONATION"])
def test_system_accounts_cannot_log_in(client, db_pool, clean_db, role):
    email = _email_of_role(db_pool, role)
    # Seeded with NULL password_hash: any password is refused.
    _assert_error(client.post(TOKENS_URL, json={"email": email, "password": ""}), 401)
    _assert_error(client.post(TOKENS_URL, json={"email": email, "password": "anything"}), 401)
    # Even if a hash were planted, the role itself is non-loginable.
    _set_password(db_pool, email, "planted-password")
    _assert_error(
        client.post(TOKENS_URL, json={"email": email, "password": "planted-password"}), 401
    )


def test_customer_without_password_cannot_log_in(client, customer_id):
    _assert_error(
        client.post(TOKENS_URL, json={"email": "mads@example.invalid", "password": ""}), 401
    )


# ---------------------------------------------------------------------------
# Fail-closed 401 (US9 scenario 1)
# ---------------------------------------------------------------------------


def _forged(claims: dict, secret: str, algorithm: str = "HS256") -> str:
    return jwt.encode(claims, secret, algorithm=algorithm)


@pytest.mark.parametrize(
    "case",
    [
        "no_header",
        "empty_bearer",
        "wrong_scheme",
        "garbage",
        "wrong_secret",
        "expired",
        "alg_none",
        "missing_sub",
        "missing_role",
        "missing_exp",
    ],
)
def test_protected_route_rejects_invalid_credentials_with_401(
    api, test_config, admin_id, token_factory, case
):
    now = datetime.now(timezone.utc)
    valid = {"sub": str(admin_id), "role": "ADMIN", "iat": now, "exp": now + timedelta(hours=1)}
    secret = test_config.jwt_secret
    headers = {
        "no_header": {},
        "empty_bearer": {"Authorization": "Bearer "},
        "wrong_scheme": {"Authorization": f"Basic {token_factory(admin_id, 'ADMIN')}"},
        "garbage": {"Authorization": "Bearer not.a.jwt"},
        "wrong_secret": {
            "Authorization": f"Bearer {token_factory(admin_id, 'ADMIN', secret='x' * 40)}"
        },
        "expired": {
            "Authorization": "Bearer "
            + token_factory(admin_id, "ADMIN", expires_in=timedelta(seconds=-5))
        },
        "alg_none": {"Authorization": f"Bearer {_forged(valid, '', algorithm='none')}"},
        "missing_sub": {
            "Authorization": f"Bearer {_forged({k: v for k, v in valid.items() if k != 'sub'}, secret)}"
        },
        "missing_role": {
            "Authorization": f"Bearer {_forged({k: v for k, v in valid.items() if k != 'role'}, secret)}"
        },
        "missing_exp": {
            "Authorization": f"Bearer {_forged({k: v for k, v in valid.items() if k != 'exp'}, secret)}"
        },
    }[case]

    response = api.get(ADMIN_PROBE, headers=headers)
    _assert_error(response, 401)
    assert response.headers.get("www-authenticate", "").lower().startswith("bearer")


# ---------------------------------------------------------------------------
# 403 for non-ADMIN roles (US9 scenario 2)
# ---------------------------------------------------------------------------


def test_admin_token_passes_admin_route(api, admin_token, auth_header):
    assert api.get(ADMIN_PROBE, headers=auth_header(admin_token)).status_code == 200


def test_customer_token_is_forbidden_on_admin_route(api, customer_token, auth_header):
    _assert_error(api.get(ADMIN_PROBE, headers=auth_header(customer_token)), 403)


@pytest.mark.parametrize("role", ["SYSTEM_COMPANY", "SYSTEM_DONATION"])
def test_system_role_token_never_gets_admin_access(api, db_pool, token_factory, auth_header, role):
    with db_pool.connection() as conn:
        system_id = conn.execute(
            "SELECT user_id FROM users WHERE role = %s", (role,)
        ).fetchone()["user_id"]
    response = api.get(ADMIN_PROBE, headers=auth_header(token_factory(system_id, role)))
    assert response.status_code in (401, 403)
    assert "error" in response.json()


def test_customer_may_read_own_resource(api, customer_id, customer_token, auth_header):
    response = api.get(SELF_PROBE.format(user_id=customer_id), headers=auth_header(customer_token))
    assert response.status_code == 200 and response.json()["user_id"] == customer_id


def test_customer_is_forbidden_from_another_customers_resource(
    api, customer_factory, customer_token, auth_header
):
    other_id = customer_factory("Anna J.")
    _assert_error(
        api.get(SELF_PROBE.format(user_id=other_id), headers=auth_header(customer_token)), 403
    )


def test_admin_may_read_any_customers_resource(api, customer_id, admin_token, auth_header):
    response = api.get(SELF_PROBE.format(user_id=customer_id), headers=auth_header(admin_token))
    assert response.status_code == 200


def test_self_or_admin_still_requires_a_valid_token(api, customer_id):
    _assert_error(api.get(SELF_PROBE.format(user_id=customer_id)), 401)


# ---------------------------------------------------------------------------
# Immutable audit trail & no card deletion (PostgreSQL triggers)
# ---------------------------------------------------------------------------


def test_ownership_log_update_is_rejected(db_pool, card_with_init_log):
    _, log_id = card_with_init_log
    with pytest.raises(psycopg.errors.RestrictViolation):
        with db.transaction(db_pool) as conn:
            conn.execute("UPDATE ownership_logs SET reference_id = 'tamper' WHERE log_id = %s", (log_id,))
    with db_pool.connection() as conn:
        row = conn.execute("SELECT reference_id FROM ownership_logs WHERE log_id = %s", (log_id,)).fetchone()
    assert row["reference_id"] is None


def test_ownership_log_delete_is_rejected(db_pool, card_with_init_log):
    _, log_id = card_with_init_log
    with pytest.raises(psycopg.errors.RestrictViolation):
        with db.transaction(db_pool) as conn:
            conn.execute("DELETE FROM ownership_logs WHERE log_id = %s", (log_id,))
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM ownership_logs WHERE log_id = %s", (log_id,)
        ).fetchone()["n"] == 1


def test_card_item_delete_is_rejected(db_pool, card_with_init_log):
    card_id, _ = card_with_init_log
    with pytest.raises(psycopg.errors.RestrictViolation):
        with db.transaction(db_pool) as conn:
            conn.execute("DELETE FROM card_items WHERE unik_kort_id = %s", (card_id,))
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM card_items WHERE unik_kort_id = %s", (card_id,)
        ).fetchone()["n"] == 1


def test_card_item_status_update_is_still_allowed(db_pool, card_with_init_log):
    """Only DELETE is blocked; normal lifecycle updates must keep working."""
    card_id, _ = card_with_init_log
    with db.transaction(db_pool) as conn:
        conn.execute(
            "UPDATE card_items SET status = 'PENDING_SHIPMENT' WHERE unik_kort_id = %s", (card_id,)
        )
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT status FROM card_items WHERE unik_kort_id = %s", (card_id,)
        ).fetchone()["status"] == "PENDING_SHIPMENT"


def test_ownership_log_append_still_allowed(db_pool, card_with_init_log, customer_factory, customer_id):
    card_id, _ = card_with_init_log
    new_owner = customer_factory("Anna J.")
    with db.transaction(db_pool) as conn:
        conn.execute(
            "INSERT INTO ownership_logs (unik_kort_id, from_user_id, to_user_id, type) "
            "VALUES (%s, %s, %s, 'TRADE')",
            (card_id, customer_id, new_owner),
        )
    with db_pool.connection() as conn:
        assert conn.execute(
            "SELECT count(*) AS n FROM ownership_logs WHERE unik_kort_id = %s", (card_id,)
        ).fetchone()["n"] == 2


def test_non_init_log_without_sender_is_rejected(db_pool, card_with_init_log, customer_id):
    card_id, _ = card_with_init_log
    with pytest.raises(psycopg.errors.CheckViolation):
        with db.transaction(db_pool) as conn:
            conn.execute(
                "INSERT INTO ownership_logs (unik_kort_id, to_user_id, type) VALUES (%s, %s, 'TRADE')",
                (card_id, customer_id),
            )
