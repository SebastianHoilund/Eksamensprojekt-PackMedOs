"""US9 unit tests: GDPR data minimisation (FR-002) and strict layer imports.

Written test-first from spec.md (US9 scenario 3, FR-002) and plan.md
("Layer Import Verification Rules"). Until T016 adds ``domain/rules.py`` the
GDPR tests fail on import; that is the expected red state.

Assumed contract for ``anonymize_customer_name(full_name: str) -> str``:
  * the LAST whitespace-separated word is the surname, everything before it
    is the first name (so compound first names are kept whole);
  * result is ``"<first name> <Surname initial>."`` with the initial upper-cased;
  * a single word is a first name only: returned unchanged, no initial;
  * blank input raises ``vault.domain.errors.ValidationError``.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
PACKAGE = "vault"
LAYERS = ("domain", "application", "persistence", "presentation")


# ---------------------------------------------------------------------------
# GDPR: anonymize_customer_name (FR-002, US9 scenario 3)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def anonymize():
    from vault.domain.rules import anonymize_customer_name

    return anonymize_customer_name


@pytest.mark.parametrize(
    ("full_name", "expected"),
    [
        # canonical example from data-model.md / external-integrations.md
        ("Mads Kristensen", "Mads K."),
        # compound first names: everything before the last word is the first name
        ("Anne Marie Hansen", "Anne Marie H."),
        ("Hans Christian Andersen", "Hans Christian A."),
        ("Anne-Marie Hansen", "Anne-Marie H."),
        # hyphenated surnames: only the first letter of the surname survives
        ("Mads Kristensen-Jensen", "Mads K."),
        ("Anne-Marie Nielsen-Lund", "Anne-Marie N."),
        # Danish letters
        ("Søren Østergaard", "Søren Ø."),
        ("Åse Ærø", "Åse Æ."),
        # casing and whitespace are normalised
        ("mads kristensen", "mads K."),
        ("  Mads   Kristensen  ", "Mads K."),
        ("Mads\tKristensen", "Mads K."),
        # already minimised input is stable (re-sync of the same order)
        ("Mads K.", "Mads K."),
    ],
)
def test_anonymize_keeps_first_name_and_surname_initial(anonymize, full_name, expected):
    assert anonymize(full_name) == expected


@pytest.mark.parametrize("single", ["Mads", "  Mads  ", "Anne-Marie"])
def test_anonymize_single_name_has_no_surname_to_leak(anonymize, single):
    result = anonymize(single)
    assert result == single.strip()
    assert "." not in result


@pytest.mark.parametrize("blank", ["", "   ", "\t\n"])
def test_anonymize_rejects_blank_input(anonymize, blank):
    from vault.domain.errors import ValidationError

    with pytest.raises(ValidationError):
        anonymize(blank)


@pytest.mark.parametrize(
    ("full_name", "surname"),
    [
        ("Mads Kristensen", "Kristensen"),
        ("Anne Marie Hansen", "Hansen"),
        ("Mads Kristensen-Jensen", "Kristensen-Jensen"),
        ("Søren Østergaard", "Østergaard"),
    ],
)
def test_anonymize_never_stores_more_than_the_surname_initial(anonymize, full_name, surname):
    result = anonymize(full_name)
    assert surname not in result
    assert surname[1:] not in result
    assert result.endswith(f" {surname[0].upper()}.")


def test_anonymize_is_idempotent(anonymize):
    once = anonymize("Mads Kristensen-Jensen")
    assert anonymize(once) == once


# ---------------------------------------------------------------------------
# Layer rules: inspect the real imports (constitution: not just folder names)
# ---------------------------------------------------------------------------


def _python_files(layer: str) -> list[Path]:
    return sorted((SRC / PACKAGE / layer).rglob("*.py"))


def _imported_modules(path: Path) -> set[str]:
    """Absolute dotted names of everything ``path`` imports (relative imports resolved)."""
    # Package containing this file (for both modules and __init__.py).
    package_parts = list(path.relative_to(SRC).with_suffix("").parts)[:-1]

    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package_parts[: len(package_parts) - (node.level - 1)]
                name = ".".join(base + ([node.module] if node.module else []))
            else:
                name = node.module or ""
            modules.add(name)
            # `from vault import persistence` imports the submodule too
            modules.update(f"{name}.{alias.name}" for alias in node.names)
    return modules


def _layer_of(module: str) -> str | None:
    parts = module.split(".")
    if len(parts) >= 2 and parts[0] == PACKAGE and parts[1] in LAYERS:
        return parts[1]
    return None


def _violations(layer: str, forbidden_layers: tuple[str, ...]) -> list[str]:
    found = []
    for path in _python_files(layer):
        for module in sorted(_imported_modules(path)):
            if _layer_of(module) in forbidden_layers:
                found.append(f"{path.relative_to(SRC)} imports {module}")
    return found


def test_layer_directories_exist():
    for layer in LAYERS:
        assert (SRC / PACKAGE / layer).is_dir(), f"missing layer directory {layer}/"


def test_domain_does_not_import_other_layers():
    assert _violations("domain", ("presentation", "application", "persistence")) == []


def test_application_does_not_import_presentation_or_persistence():
    # application depends only downward on domain; persistence is reached via ports
    assert _violations("application", ("presentation", "persistence")) == []


def test_presentation_does_not_import_persistence():
    assert _violations("presentation", ("persistence",)) == []


def test_persistence_does_not_import_presentation_or_application():
    assert _violations("persistence", ("presentation", "application")) == []


def test_domain_is_pure_stdlib():
    """Only stdlib and sibling ``vault.domain`` modules; no fastapi/pydantic/psycopg/..."""
    stdlib = set(sys.stdlib_module_names)
    offenders = []
    for path in _python_files("domain"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:  # relative import stays inside vault.domain
                    continue
                names = [node.module or ""]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if top in stdlib:
                    continue
                if name == PACKAGE or name.startswith(f"{PACKAGE}.domain"):
                    continue
                offenders.append(f"{path.relative_to(SRC)} imports {name}")
    assert offenders == []


@pytest.mark.parametrize("banned", ["fastapi", "pydantic", "psycopg", "psycopg_pool", "starlette"])
def test_domain_never_mentions_framework_packages(banned):
    for path in _python_files("domain"):
        assert banned not in _imported_modules(path) and not any(
            m.split(".")[0] == banned for m in _imported_modules(path)
        ), f"{path.relative_to(SRC)} imports {banned}"
