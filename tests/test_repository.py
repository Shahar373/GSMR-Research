"""The repository checks run as part of the test suite, and are themselves tested."""
import json

import build_traceability
import validate_repo


def test_repository_is_consistent(capsys):
    assert validate_repo.main() == 0, capsys.readouterr().out


def test_broken_links_and_anchors_are_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_repo, "ROOT", tmp_path)
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    b.write_text("# One two\n")
    a.write_text("[ok](b.md#one-two) [gone](c.md) [no anchor](b.md#three) `[code](x.md)`\n")
    problems = []
    validate_repo.check_links([a, b], problems)
    assert problems == ["a.md: broken link c.md", "a.md: missing anchor b.md#three"]


def test_duplicate_requirement_ids_and_unreviewed_sources_are_reported(tmp_path, monkeypatch):
    req = json.loads(build_traceability.SRC.read_text(encoding="utf-8"))["requirements"][0]
    (tmp_path / "standards").mkdir()
    src = tmp_path / "standards/requirements.json"
    src.write_text(json.dumps({"requirements": [req, req]}))
    out = tmp_path / "standards/traceability.csv"
    monkeypatch.setattr(validate_repo, "ROOT", tmp_path)
    monkeypatch.setattr(build_traceability, "SRC", src)
    monkeypatch.setattr(build_traceability, "OUT", out)
    out.write_text(build_traceability.render(), encoding="utf-8")
    problems = []
    validate_repo.check_requirements({req["specification"]: {"review_level": "RETRIEVED"}}, set(req["open_questions"]), problems)
    assert any("duplicate id" in p for p in problems)
    assert any("was not reviewed" in p for p in problems)
