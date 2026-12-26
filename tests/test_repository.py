"""The repository checks run as part of the test suite, and are themselves tested."""
import json

import build_cr_table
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


def tampered_change_requests(tmp_path, monkeypatch, change):
    data, table = build_cr_table.load(), build_cr_table.render()
    change(data["change_requests"])
    src, out = tmp_path / "cr.json", tmp_path / "cr.md"
    src.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(build_cr_table, "SRC", src)
    monkeypatch.setattr(build_cr_table, "OUT", out)
    out.write_text(table, encoding="utf-8")
    problems = []
    validate_repo.check_change_requests({"TS-102281": {}, "TS-100933": {}, "TS-101503": {}, "TS-143068": {}, "TS-143022": {}}, problems)
    return problems


def test_change_request_register_is_accepted_and_errors_are_reported(tmp_path, monkeypatch):
    assert tampered_change_requests(tmp_path, monkeypatch, lambda c: None) == []

    def spoil(c):
        c[0]["superseded_by"] = ["43.068-9999"]
        c[1]["listing"] = "PERHAPS"
        c[2]["clauses"] = []
        c.append(dict(c[3]))
    problems = tampered_change_requests(tmp_path, monkeypatch, spoil)
    for expected in ("unknown 43.068-9999", "unknown state", "without affected clauses", "duplicate id"):
        assert any(expected in p for p in problems), expected


def test_only_listed_changes_missing_from_the_baseline_are_to_be_applied():
    crs = build_cr_table.load()["change_requests"]
    count = {s: sum(build_cr_table.to_apply(r) for r in crs if r["baseline_spec"] == s) for s in ("03.68", "04.18", "03.22")}
    assert count == {"03.68": 43, "04.18": 12, "03.22": 1}  # the numbers in change-request-applicability.md
    assert not any(build_cr_table.to_apply(r) for r in crs if r["listing"] == "NOT_LISTED")


def test_source_map_errors_are_reported(tmp_path, monkeypatch):
    (tmp_path / "standards").mkdir()
    (tmp_path / "standards/cross-session-source-map.csv").write_text(
        "document,s1_id,relation,sha256_match\nA,TS-A,IDENTICAL_FILE,NO\nB,TS-B,SAME,YES\n")
    monkeypatch.setattr(validate_repo, "ROOT", tmp_path)
    problems = []
    validate_repo.check_source_map({"TS-A": {}, "TS-C": {}}, problems)
    for expected in ("TS-B is not in the catalogue", "TS-C is missing", "unknown relation SAME", "without equal hashes"):
        assert any(expected in p for p in problems), expected


def test_counts_quoted_in_the_overview_pages_match_the_data():
    root = validate_repo.ROOT
    read = lambda p: (root / p).read_text(encoding="utf-8")
    docs = json.loads(read("standards/catalog.json"))["entries"]
    levels = [sum(d["review_level"] == x for d in docs) for x in ("TARGETED", "RETRIEVED", "IDENTIFIED")]
    reqs = len(json.loads(read("standards/requirements.json"))["requirements"])
    rows = [x for x in read("docs/00-foundation/discrepancies.md").splitlines() if x.lstrip("| ~").startswith("DISC-")]
    disagreements = sum("ithdrawn" not in x for x in rows)
    corrections = sum(x.startswith("| COR-") for x in read("docs/00-foundation/correction-log.md").splitlines())
    status = read("RESEARCH_STATUS.md")
    assert "{} entries ({} reviewed in part, {} retrieved, {} not obtained)".format(len(docs), *levels) in status
    assert f"{reqs} requirements" in status and f"{disagreements} recorded disagreements" in status and f"{corrections} logged corrections" in status
    report = read("docs/00-foundation/technical-report.md")
    assert "lists {} documents. Of these, {} were reviewed in selected clauses, {} only retrieved, {} not obtained".format(len(docs), *levels) in report
    assert f"{reqs} requirements" in report and f"{disagreements} disagreements" in report
    hebrew = read("docs/00-foundation/executive-summary-he.md")
    assert all(f"| {n} |" in hebrew for n in (len(docs), *levels, reqs, disagreements))
