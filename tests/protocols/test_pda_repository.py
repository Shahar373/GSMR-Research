"""The deliverables themselves: register, documents, and the agreed scope limits."""

import ast
import re

import pda_evidence as pda
import pytest

REGISTER, CATALOG, SCHEMA = pda.load()
LAB = pda.ROOT / "simulations/protocols/fernlab"
TOOLS = pda.ROOT / "tools/protocols"


def test_register_and_catalogue_are_valid():
    assert list(pda.schema_errors(REGISTER, SCHEMA, SCHEMA)) == []
    assert list(pda.catalog_errors(CATALOG)) == []
    assert list(pda.semantic_errors(REGISTER, CATALOG)) == []


def test_own_schema_checker_agrees_with_the_reference_library():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(REGISTER, SCHEMA)


def test_documents_cite_real_evidence_and_links_resolve():
    ids = {e["id"] for e in REGISTER["statements"]}
    assert list(pda.doc_errors(pda.markdown_files(), ids, {pda.REGISTER_MD})) == []


def test_generated_views_are_current():
    assert pda.REGISTER_MD.read_text(encoding="utf-8") == pda.render_register(REGISTER, CATALOG)
    assert pda.CATALOG_MD.read_text(encoding="utf-8") == pda.render_catalog(CATALOG, REGISTER)


def test_owner_held_documents_are_listed_with_the_copy_that_was_inspected():
    """The holdings list must name every owner-held document and the hash of the inspected copy."""
    listing = (pda.ROOT / "research/protocols/source-holdings.md").read_text(encoding="utf-8")
    owner_held = [s for s in CATALOG["sources"] if s.get("owner_held")]
    assert len(owner_held) == 7
    for source in owner_held:
        assert source["access"] == "TEXT_HELD" and source["pdf_sha256"] in listing, source["id"]


ALLOWED_IMPORTS = {
    "__future__", "argparse", "collections", "dataclasses", "enum", "json", "pathlib", "re", "struct", "sys", "typing",
    "zlib",
}  # fmt: skip


@pytest.mark.parametrize("path", sorted([*LAB.glob("*.py"), *TOOLS.glob("*.py")]), ids=lambda p: p.name)
def test_code_cannot_reach_radio_network_or_captures(path):
    """Imports are an allow-list, so a socket, SDR or capture library fails here."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            imported.add(node.module.split(".")[0])
    assert imported <= ALLOWED_IMPORTS
    if path.parent == LAB:
        calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not calls & {"open", "exec", "eval", "__import__"}  # the laboratory reads no files at all


def test_documents_contain_no_service_control_strings():
    """Operational dialling and service strings are left out on purpose, even published ones."""
    for path in pda.markdown_files():
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"(?<!\*)\*{1,2}\d{2,}\*|#\d{2,}#", text), path.name
