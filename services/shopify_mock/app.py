"""Simulated Shopify Admin REST API (read-only) for local development.

* GET  /admin/api/2024-10/orders.json  - synthetic orders in Shopify's JSON shape
* POST /__admin/fault                  - body {"enabled": true|false}: while enabled,
                                         the orders endpoint answers 503 (outage drill)
* GET  /__admin/fault                  - current fault state

All data is synthetic (GDPR, constitution principle VI).
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="shopify-mock", version="0.1.0")

_state = {"fault": False}

# Covers: single-set orders, mixed-set orders (one order_items row per line,
# Phase 13), an unknown product, a compound first name, a hyphenated surname,
# a customer without Twitch name and a returning customer (same e-mail on
# several orders). Sets: sv3pt5 (151), sv7 (Stellar Crown), sv8 (Surging
# Sparks), sv6 (Twilight Masquerade), sv4pt5 (Paldean Fates).
ORDERS: list[dict] = [
    {
        "id": 5182934012,
        "order_number": 1042,
        "created_at": "2026-11-30T19:00:00Z",
        "customer": {"first_name": "Mads", "last_name": "Kristensen", "email": "mads@example.dk"},
        "note_attributes": [{"name": "twitch_name", "value": "MadsTCG"}],
        "line_items": [{"title": "Pokémon 151 Booster Pack", "quantity": 3}],
    },
    {
        "id": 5182934013,
        "order_number": 1043,
        "created_at": "2026-11-30T19:05:00Z",
        "customer": {"first_name": "Anna", "last_name": "Jensen", "email": "anna@example.dk"},
        "note_attributes": [],
        "line_items": [{"title": "Stellar Crown Booster Pack", "quantity": 2}],
    },
    {
        "id": 5182934014,
        "order_number": 1044,
        "created_at": "2026-11-30T19:10:00Z",
        "customer": {"first_name": "Anne Marie", "last_name": "Nielsen-Lund", "email": "annemarie@example.dk"},
        "note_attributes": [{"name": "twitch_name", "value": "AnneMarieTCG"}],
        "line_items": [
            {"title": "Pokémon 151 Booster Pack", "quantity": 1},
            {"title": "Stellar Crown Booster Pack", "quantity": 1},
        ],
    },
    {
        "id": 5182934015,
        "order_number": 1045,
        "created_at": "2026-12-01T08:30:00Z",
        "customer": {"first_name": "Søren", "last_name": "Østergaard", "email": "soeren@example.dk"},
        "note_attributes": [],
        "line_items": [{"title": "Mystery Booster Pack", "quantity": 4}],
    },
    {
        "id": 5182934016,
        "order_number": 1046,
        "created_at": "2026-12-01T09:15:00Z",
        "customer": {"first_name": "Mads", "last_name": "Kristensen", "email": "mads@example.dk"},
        "note_attributes": [{"name": "twitch_name", "value": "MadsTCG"}],
        "line_items": [{"title": "Stellar Crown Booster Pack", "quantity": 5}],
    },
    {
        "id": 5182934017,
        "order_number": 1047,
        "created_at": "2026-12-02T18:45:00Z",
        "customer": {"first_name": "Anna", "last_name": "Jensen", "email": "anna@example.dk"},
        "note_attributes": [{"name": "twitch_name", "value": "AnnaDraws"}],
        "line_items": [
            {"title": "Surging Sparks Booster Pack", "quantity": 2},
            {"title": "Twilight Masquerade Booster Pack", "quantity": 1},
            {"title": "Paldean Fates Booster Pack", "quantity": 1},
        ],
    },
    {
        "id": 5182934018,
        "order_number": 1048,
        "created_at": "2026-12-03T17:20:00Z",
        "customer": {"first_name": "Søren", "last_name": "Østergaard", "email": "soeren@example.dk"},
        "note_attributes": [],
        "line_items": [
            {"title": "Pokémon 151 Booster Pack", "quantity": 2},
            {"title": "Surging Sparks Booster Pack", "quantity": 1},
            {"title": "Mystery Booster Pack", "quantity": 1},
        ],
    },
]


class FaultToggle(BaseModel):
    enabled: bool


@app.get("/admin/api/2024-10/orders.json")
def list_orders() -> dict:
    if _state["fault"]:
        raise HTTPException(status_code=503, detail="Simulated Shopify outage")
    return {"orders": ORDERS}


@app.post("/__admin/fault")
def set_fault(body: FaultToggle) -> dict:
    _state["fault"] = body.enabled
    return {"enabled": _state["fault"]}


@app.get("/__admin/fault")
def get_fault() -> dict:
    return {"enabled": _state["fault"]}
