from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from scripts import generate_manifest
from scripts import validate_public_repository as audit

ROOT = Path(__file__).resolve().parents[1]


def test_current_tracked_source_passes_public_audit() -> None:
    findings, file_count = audit.source_findings(ROOT)
    assert file_count >= 600
    assert findings == []


@pytest.mark.parametrize("path", ["WORKLOG.md", "DIRECTORS_MEMO.md", "agents/handoffs/a.md"])
def test_working_notes_cannot_be_tracked(path: str) -> None:
    assert path in audit.FORBIDDEN_TRACKED_NAMES or path.startswith(
        audit.FORBIDDEN_TRACKED_PREFIXES
    )


def test_secret_shapes_fail_without_echoing_the_value() -> None:
    fake = "ghp_" + "A" * 36
    findings = audit.scan_text("notes/example.md", f"token={fake}")
    assert [finding.rule for finding in findings] == ["credential-pattern"]
    assert fake not in findings[0].render()


def test_contact_and_local_path_fail_closed() -> None:
    email = "person" + "@example.com"
    local_path = "C:" + "\\Users\\someone\\private.txt"
    rules = {
        finding.rule for finding in audit.scan_text("notes/example.md", f"{email}\n{local_path}")
    }
    assert rules == {"local-path", "public-contact"}


@pytest.mark.parametrize("text", ["a Violet Otter b", "violet-otter", "VIOLET\n  otter."])
def test_private_term_is_found_across_case_and_spacing(text: str) -> None:
    digests = frozenset({audit.term_digest("violet otter")})
    assert audit.contains_private_term(text, digests)
    assert not audit.contains_private_term("violet otters", digests)
    assert not audit.contains_private_term("", digests)


def test_private_term_fails_the_scan_without_echoing_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit, "contains_private_term", lambda text: "violet otter" in text)
    findings = audit.scan_text("notes/example.md", "the violet otter")
    assert [finding.rule for finding in findings] == ["private-term"]
    assert "violet" not in findings[0].render()


def test_private_terms_are_stored_as_digests() -> None:
    assert audit.PRIVATE_TERM_DIGESTS
    assert all(
        len(d) == 24 and set(d) <= set("0123456789abcdef") for d in audit.PRIVATE_TERM_DIGESTS
    )


def test_approved_contact_and_no_reply_metadata_pass() -> None:
    text = "director@dewitt-labs.com\n168304930+chris-dewitt@users.noreply.github.com"
    assert audit.scan_text("README.md", text) == []


def test_manifest_contains_only_supplied_regular_files(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("alpha", encoding="utf-8")
    (tmp_path / "b.txt").write_text("beta", encoding="utf-8")
    manifest = generate_manifest.build_manifest(
        tmp_path,
        ["b.txt", "a.txt"],
        source_revision="a" * 40,
        generated_at="2026-08-17T00:00:00+00:00",
    )
    assert manifest["entry_count"] == 2
    entries = manifest["entries"]
    assert isinstance(entries, list)
    assert [entry["path"] for entry in entries] == ["a.txt", "b.txt"]
    json.dumps(manifest)


def test_history_report_counts_without_showing_the_address() -> None:
    personal = "person" + "@example.com"
    public = "168304930+chris-dewitt@users.noreply.github.com"
    findings = audit.history_findings_for_emails([personal, public])
    assert len(findings) == 1
    assert personal not in findings[0].render()
    assert "1 commits" in findings[0].render()
    assert audit.history_findings_for_emails([public]) == []


def test_history_report_does_not_decide_the_result(monkeypatch: pytest.MonkeyPatch) -> None:
    findings = audit.history_findings_for_emails(["person" + "@example.com"])
    monkeypatch.setattr(audit, "history_findings", lambda: (findings, 1))
    monkeypatch.setattr(sys, "argv", ["validate_public_repository.py", "--release"])
    assert audit.main() == 0
