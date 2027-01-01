"""A private key must be hidden whole. Hiding only its first line hides nothing."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from atticus_local_runner.workspace import SandboxedWorkspace
from drl_ai_core import redact_text

BODY = "\n".join(f"Tm90QVJlYWxLZXk{number:02d}" * 3 for number in range(4))


def key(kind: str = "", *, suffix: str = "", newline: str = "\n", closed: bool = True) -> str:
    """A made-up key, assembled here so no file holds the real shape."""

    dashes = "-" * 5
    label = f"{kind}PRIVATE KEY{suffix}"
    text = f"{dashes}BEGIN {label}{dashes}\n{BODY}\n"
    if closed:
        text += f"{dashes}END {label}{dashes}"
    return text.replace("\n", newline)


@pytest.mark.parametrize("kind", ["", "RSA ", "EC ", "DSA ", "OPENSSH ", "ENCRYPTED "])
@pytest.mark.parametrize("newline", ["\n", "\r\n", "\\n"])
def test_the_whole_key_is_hidden_and_the_rest_is_kept(kind: str, newline: str) -> None:
    text = f"before {key(kind, newline=newline)} after"
    assert redact_text(text) == "before [REDACTED] after"


def test_a_pgp_key_block_is_hidden() -> None:
    assert redact_text(key("PGP ", suffix=" BLOCK")) == "[REDACTED]"


@pytest.mark.parametrize("label", ["secret: ", "password=", "token = ", "api_key: "])
def test_a_label_in_front_does_not_let_the_key_through(label: str) -> None:
    assert "Tm90QVJl" not in redact_text(label + key("RSA "))


def test_a_key_that_is_cut_off_is_hidden_to_the_end() -> None:
    assert redact_text("note\n" + key(closed=False)) == "note\n[REDACTED]"


def test_two_keys_are_hidden_and_the_text_between_them_is_kept() -> None:
    assert redact_text(f"{key()} middle {key('EC ')}") == "[REDACTED] middle [REDACTED]"


def test_a_public_key_and_plain_talk_about_keys_are_left_alone() -> None:
    dashes = "-" * 5
    text = f"{dashes}BEGIN PUBLIC KEY{dashes} and a PRIVATE KEY is mentioned"
    assert redact_text(text) == text


def test_hostile_input_stays_fast() -> None:
    dashes = "-" * 5
    started = time.perf_counter()
    redact_text(f"{dashes}BEGIN " + "A " * 50_000)
    redact_text(f"{dashes}BEGIN RSA PRIVATE " * 5_000)
    assert time.perf_counter() - started < 2


def test_reading_a_key_file_does_not_hand_over_the_key(tmp_path: Path) -> None:
    (tmp_path / "id.pem").write_text(key(), encoding="utf-8")
    workspace = SandboxedWorkspace(tmp_path)
    assert workspace.read_text("id.pem") == "[REDACTED]"
    inspected = workspace.inspect_text("id.pem")
    assert inspected.content == "[REDACTED]" and inspected.redacted
