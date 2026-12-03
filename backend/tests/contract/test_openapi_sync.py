"""T071 OpenAPI contract parity tests (Constitution Principle IV, V & IX).

Verifies 1:1 parity between the published OpenAPI 3.0.3 contract served by
Swagger UI (``spec/swagger.json``, synced from
``specs/001-digital-card-vault/contracts/swagger.json``) and FastAPI's live
generated OpenAPI schema (``create_app().openapi()``):

  * ``spec/swagger.json`` is valid OpenAPI 3.0.x JSON and, when the design
    contract directory is present, matches ``contracts/swagger.json`` 1:1;
  * every route path in ``spec/swagger.json`` exists in FastAPI and vice versa
    (all versioned under ``/api/v1/``);
  * every HTTP method per route matches 1:1;
  * every HTTP status code per ``(route, method)`` matches 1:1;
  * path/query parameters (name, location, required flag), bearer-auth security
    requirements, tags, and JSON request/response top-level property sets
    (including the uniform ``ErrorResponse`` envelope on all 4xx/5xx responses,
    with zero FastAPI default ``HTTPValidationError`` leakage) match 1:1.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from vault.main import create_app

HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete", "options", "head", "trace"})
REPO_ROOT = Path(__file__).resolve().parents[3]


def _locate_swagger_json() -> Path:
    for base in (REPO_ROOT, Path(__file__).resolve().parents[2], Path("/")):
        candidate = base / "spec" / "swagger.json"
        if candidate.is_file():
            return candidate
    pytest.fail("spec/swagger.json not found on host or at /spec/swagger.json in container")


def _resolve_ref(document: dict[str, Any], node: Any) -> Any:
    """Follow local ``#/components/...`` JSON References to their target dict."""
    seen: set[str] = set()
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert isinstance(ref, str) and ref.startswith("#/"), f"Unsupported $ref: {ref!r}"
        assert ref not in seen, f"Circular $ref detected: {ref}"
        seen.add(ref)
        target: Any = document
        for part in ref[2:].split("/"):
            target = target[part]
        node = target
    return node


def _extract_object_properties(document: dict[str, Any], schema: Any) -> Any:
    """Return normalized top-level property names for object/array JSON schemas."""
    resolved = _resolve_ref(document, schema)
    if not isinstance(resolved, dict):
        return None
    if resolved.get("type") == "array" or "items" in resolved:
        return ("array", _extract_object_properties(document, resolved["items"]))
    if "properties" in resolved:
        return frozenset(resolved["properties"].keys())
    return resolved.get("type")


@pytest.fixture(scope="module")
def published_spec() -> dict[str, Any]:
    path = _locate_swagger_json()
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def generated_spec() -> dict[str, Any]:
    return create_app().openapi()


def test_published_swagger_is_valid_openapi_and_synced_with_design_contract(
    published_spec: dict[str, Any],
) -> None:
    assert str(published_spec.get("openapi", "")).startswith("3.0.")
    assert isinstance(published_spec.get("paths"), dict) and published_spec["paths"]

    design_contract = REPO_ROOT / "specs" / "001-digital-card-vault" / "contracts" / "swagger.json"
    if design_contract.is_file():
        design_spec = json.loads(design_contract.read_text(encoding="utf-8"))
        assert published_spec == design_spec, (
            "spec/swagger.json drifted from specs/001-digital-card-vault/contracts/swagger.json"
        )


def test_all_routes_use_api_v1_prefix_and_match_exactly(
    published_spec: dict[str, Any],
    generated_spec: dict[str, Any],
) -> None:
    spec_paths = set(published_spec["paths"].keys())
    fastapi_paths = set(generated_spec["paths"].keys())

    for path in spec_paths | fastapi_paths:
        assert path.startswith("/api/v1/"), f"Unversioned route outside /api/v1/: {path}"

    missing_in_fastapi = sorted(spec_paths - fastapi_paths)
    extra_in_fastapi = sorted(fastapi_paths - spec_paths)
    assert not missing_in_fastapi and not extra_in_fastapi, (
        f"Route path mismatch: missing_in_fastapi={missing_in_fastapi}, "
        f"extra_in_fastapi={extra_in_fastapi}"
    )


def test_http_methods_match_for_every_route(
    published_spec: dict[str, Any],
    generated_spec: dict[str, Any],
) -> None:
    mismatches: list[str] = []
    for path in sorted(published_spec["paths"].keys() & generated_spec["paths"].keys()):
        spec_methods = {m.lower() for m in published_spec["paths"][path] if m.lower() in HTTP_METHODS}
        fastapi_methods = {m.lower() for m in generated_spec["paths"][path] if m.lower() in HTTP_METHODS}
        if spec_methods != fastapi_methods:
            mismatches.append(
                f"{path}: spec={sorted(spec_methods)} vs fastapi={sorted(fastapi_methods)}"
            )
    assert not mismatches, "HTTP method mismatches:\n" + "\n".join(mismatches)


def test_status_codes_match_for_every_operation(
    published_spec: dict[str, Any],
    generated_spec: dict[str, Any],
) -> None:
    mismatches: list[str] = []
    for path in sorted(published_spec["paths"].keys() & generated_spec["paths"].keys()):
        spec_ops = published_spec["paths"][path]
        fastapi_ops = generated_spec["paths"][path]
        for method in sorted(m for m in spec_ops if m.lower() in HTTP_METHODS and m in fastapi_ops):
            spec_codes = {str(code) for code in spec_ops[method].get("responses", {}).keys()}
            fastapi_codes = {str(code) for code in fastapi_ops[method].get("responses", {}).keys()}
            if spec_codes != fastapi_codes:
                mismatches.append(
                    f"{method.upper()} {path}: "
                    f"missing_in_fastapi={sorted(spec_codes - fastapi_codes)}, "
                    f"extra_in_fastapi={sorted(fastapi_codes - spec_codes)}"
                )
    assert not mismatches, "Response status code mismatches:\n" + "\n".join(mismatches)


def test_parameters_security_and_payload_schemas_match_contract(
    published_spec: dict[str, Any],
    generated_spec: dict[str, Any],
) -> None:
    mismatches: list[str] = []
    for path in sorted(published_spec["paths"].keys() & generated_spec["paths"].keys()):
        for method, spec_op in sorted(published_spec["paths"][path].items()):
            if method.lower() not in HTTP_METHODS or method not in generated_spec["paths"][path]:
                continue
            fastapi_op = generated_spec["paths"][path][method]
            op_label = f"{method.upper()} {path}"

            # 1. Path & query parameters (name, location, required)
            spec_params = {
                (p["name"], p["in"], bool(p.get("required", False)))
                for p in (_resolve_ref(published_spec, raw) for raw in spec_op.get("parameters", []))
            }
            fastapi_params = {
                (p["name"], p["in"], bool(p.get("required", False)))
                for p in (_resolve_ref(generated_spec, raw) for raw in fastapi_op.get("parameters", []))
            }
            if spec_params != fastapi_params:
                mismatches.append(
                    f"{op_label} parameters: spec={sorted(spec_params)} vs fastapi={sorted(fastapi_params)}"
                )

            # 2. Authentication / security gate (public vs bearer JWT)
            if bool(spec_op.get("security")) != bool(fastapi_op.get("security")):
                mismatches.append(
                    f"{op_label} security: spec={bool(spec_op.get('security'))} "
                    f"vs fastapi={bool(fastapi_op.get('security'))}"
                )

            # 3. Tags
            if spec_op.get("tags") != fastapi_op.get("tags"):
                mismatches.append(
                    f"{op_label} tags: spec={spec_op.get('tags')} vs fastapi={fastapi_op.get('tags')}"
                )

            # 4. Request body presence and top-level fields
            spec_rb = _resolve_ref(published_spec, spec_op.get("requestBody"))
            fastapi_rb = _resolve_ref(generated_spec, fastapi_op.get("requestBody"))
            if bool(spec_rb) != bool(fastapi_rb):
                mismatches.append(
                    f"{op_label} requestBody: spec={bool(spec_rb)} vs fastapi={bool(fastapi_rb)}"
                )
            elif spec_rb and fastapi_rb:
                spec_rb_schema = spec_rb["content"]["application/json"]["schema"]
                fastapi_rb_schema = fastapi_rb["content"]["application/json"]["schema"]
                spec_props = _extract_object_properties(published_spec, spec_rb_schema)
                fastapi_props = _extract_object_properties(generated_spec, fastapi_rb_schema)
                if spec_props != fastapi_props:
                    mismatches.append(
                        f"{op_label} requestBody properties: spec={spec_props} vs fastapi={fastapi_props}"
                    )

            # 5. Response body top-level fields (including uniform ErrorResponse on 4xx/5xx)
            common_codes = sorted(
                set(map(str, spec_op.get("responses", {})))
                & set(map(str, fastapi_op.get("responses", {})))
            )
            for code in common_codes:
                spec_resp = _resolve_ref(published_spec, spec_op["responses"][code])
                fastapi_resp = _resolve_ref(generated_spec, fastapi_op["responses"][code])
                spec_schema = spec_resp.get("content", {}).get("application/json", {}).get("schema")
                fastapi_schema = fastapi_resp.get("content", {}).get("application/json", {}).get("schema")
                spec_props = _extract_object_properties(published_spec, spec_schema)
                fastapi_props = _extract_object_properties(generated_spec, fastapi_schema)
                if spec_props != fastapi_props:
                    mismatches.append(
                        f"{op_label} [{code}] response properties: "
                        f"spec={spec_props} vs fastapi={fastapi_props}"
                    )

    assert not mismatches, "Contract detail mismatches:\n" + "\n".join(mismatches)


def test_generated_openapi_never_exposes_default_http_validation_error_schema(
    generated_spec: dict[str, Any],
) -> None:
    """main.py maps RequestValidationError to ErrorResponse, so HTTPValidationError must not leak."""
    schemas = generated_spec.get("components", {}).get("schemas", {})
    assert "HTTPValidationError" not in schemas
    assert "ValidationError" not in schemas
