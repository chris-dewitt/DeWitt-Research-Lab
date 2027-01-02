"""Atticus Core plans by default, the script is the backup, and a run says which it was."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml
from atticus_control_plane import server
from atticus_control_plane.cli import describe_plan_source, describe_planner
from atticus_control_plane.model_planner import ModelPlanner, planner_limitation
from atticus_control_plane.planner import FixturePlanner
from atticus_control_plane.runtime import (
    CORE_MODEL,
    CORE_MODEL_LICENSE,
    build_model_backed_runtime,
    build_runtime_from_env,
)
from drl_ai_core import load_bakeoff_register, selected_candidate
from drl_ai_core.http_provider import THINKING_OFF_HINTS
from drl_protocol import RunState, TaskRequest

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "models" / "bakeoff" / "candidates.yaml"
REQUEST = TaskRequest(
    "core-model-test",
    "Using inflation and Federal Reserve evidence, run a bear-steepener bank scenario",
    public_session=True,
    as_of="2026-07-24",
)
NOBODY_HOME = "http://127.0.0.1:9/v1"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("", "_BASE_URL", "_LICENSE", "_NO_THINKING"):
        monkeypatch.delenv(f"ATTICUS_MODEL{name}", raising=False)


def _provider(runtime: Any) -> Any:
    assert isinstance(runtime.planner, ModelPlanner)
    return runtime.planner.gateway.provider()


def test_core_plans_when_nothing_is_set() -> None:
    provider = _provider(build_runtime_from_env())
    assert provider.identity.revision == CORE_MODEL
    assert provider.identity.license_label == CORE_MODEL_LICENSE
    assert provider.extra_payload == THINKING_OFF_HINTS
    assert provider.identity.runtime == "local server"  # which one is unknown


def test_another_model_keeps_its_own_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATTICUS_MODEL", "test:0b")
    provider = _provider(build_runtime_from_env())
    assert provider.identity.revision == "test:0b"
    assert provider.identity.license_label == "unreviewed"
    assert not provider.extra_payload


@pytest.mark.parametrize("value", ["scripted", "SCRIPTED", " scripted "])
def test_scripted_contacts_no_model(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("ATTICUS_MODEL", value)
    runtime = build_runtime_from_env()
    assert isinstance(runtime.planner, FixturePlanner)
    assert describe_planner(runtime).startswith("scripted planner")


def test_a_missing_model_falls_back_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATTICUS_MODEL_BASE_URL", NOBODY_HOME)
    runtime = build_runtime_from_env()
    result = runtime.run(REQUEST)
    assert result.state is RunState.COMPLETED
    assert describe_plan_source(runtime).startswith("fallback:")
    assert describe_planner(runtime).startswith(f"scripted planner, because {CORE_MODEL}")
    assert "A scripted planner chose these steps. No model planned this run." in result.limitations


def test_the_public_server_never_reaches_a_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """Visitors must not be able to spend the operator's model, whatever is configured."""
    monkeypatch.setenv("ATTICUS_MODEL", CORE_MODEL)
    assert isinstance(server.build_local_runtime().planner, FixturePlanner)
    assert not hasattr(server, "build_runtime_from_env")
    assert not hasattr(server, "build_model_backed_runtime")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("model", f"{CORE_MODEL} chose these steps. It is an open model"),
        ("model+integrated-coverage", "and Atticus added the steps it left out"),
        ("fallback: response failed plan schema", "No model planned this run."),
        ("not-run", "No model planned this run."),
    ],
)
def test_the_limits_name_whoever_really_planned(source: str, expected: str) -> None:
    planner = build_model_backed_runtime(model=CORE_MODEL).planner
    assert isinstance(planner, ModelPlanner)
    planner.last_plan_source = source
    assert expected in planner_limitation(planner)


def test_an_unknown_planner_is_not_called_scripted() -> None:
    class Custom:
        pass

    assert planner_limitation(Custom()) == "Custom chose these steps."


def test_the_code_and_the_register_name_the_same_model() -> None:
    register = load_bakeoff_register(REGISTER)
    core = selected_candidate(register, "core")
    assert core is not None
    assert core["serving"]["model"] == CORE_MODEL
    assert core["license_label"] == CORE_MODEL_LICENSE
    assert selected_candidate(register, "edge") is None
    choice = json.loads((ROOT / "runs/bakeoff/choice.json").read_text(encoding="utf-8"))
    assert core["id"] in json.dumps(choice)


@pytest.mark.parametrize(
    "change",
    [
        {"decided_by": None},
        {"decided_by": "DIR-004"},
        {"core": "core-nobody"},
        {"core": "edge-qwen3-1.7b"},
        {"core": "core-gemma4-26b"},  # a tag, not an exact file
        {"edge": "core-qwen35-9b-class"},
    ],
)
def test_a_bad_selection_is_refused(tmp_path: Path, change: dict[str, Any]) -> None:
    data = yaml.safe_load(REGISTER.read_text(encoding="utf-8"))
    data["selection"].update(change)
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValueError, match="selected"):
        load_bakeoff_register(bad)


@pytest.mark.parametrize(
    "label",
    ["gguf-sha256:" + "z" * 64, "gguf-sha256:" + "a" * 63, "a" * 64, "ollama:" + "a" * 64, ""],
)
def test_a_selected_file_needs_a_real_sha256(tmp_path: Path, label: str) -> None:
    data = yaml.safe_load(REGISTER.read_text(encoding="utf-8"))
    for row in data["candidates"]:
        if row["id"] == data["selection"]["core"]:
            row["revision_label"] = label
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValueError, match="exact open-weight file"):
        load_bakeoff_register(bad)


@pytest.mark.parametrize("change", ["no-edge", "no-block", "status-says-none"])
def test_an_unclear_selection_is_refused(tmp_path: Path, change: str) -> None:
    data = yaml.safe_load(REGISTER.read_text(encoding="utf-8"))
    if change == "no-edge":
        del data["selection"]["edge"]
    elif change == "no-block":
        del data["selection"]
    else:
        data["selection_status"] = "not_selected"
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValueError, match="select"):
        load_bakeoff_register(bad)


def _recorder() -> ModuleType:
    path = ROOT / "scripts" / "record_reference_replays.py"
    spec = importlib.util.spec_from_file_location("record_reference_replays", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _pretend_the_file_is_core(
    module: ModuleType, monkeypatch: pytest.MonkeyPatch, *, dirty: str = ""
) -> None:
    core = selected_candidate(load_bakeoff_register(REGISTER), "core")
    assert core is not None
    digest = core["revision_label"].removeprefix("gguf-sha256:")
    monkeypatch.setattr(module, "_sha256", lambda _: digest)
    monkeypatch.setattr(module, "_git", lambda *args: dirty if args[0] == "status" else "0" * 40)
    monkeypatch.setattr(module, "_server_build", lambda: "test server")


def test_the_recorder_refuses_another_model_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wrong = tmp_path / "other.gguf"
    wrong.write_bytes(b"not the model")
    out = tmp_path / "out"
    code = _recorder().main(
        ["--model-file", str(wrong), "--hardware", "test", "--out", str(out)]
    )
    assert code == 1
    assert "not the model file" in capsys.readouterr().err
    assert not out.exists()


def test_the_recorder_refuses_uncommitted_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _recorder()
    _pretend_the_file_is_core(module, monkeypatch, dirty=" M file.py")
    out = tmp_path / "out"
    assert module.main(["--model-file", "x", "--hardware", "test", "--out", str(out)]) == 1
    assert "commit the code first" in capsys.readouterr().err
    assert not out.exists()


def test_the_recorder_refuses_a_run_the_model_did_not_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _recorder()
    _pretend_the_file_is_core(module, monkeypatch)
    real = module.build_model_backed_runtime
    monkeypatch.setattr(
        module,
        "build_model_backed_runtime",
        lambda **kwargs: real(**kwargs, base_url=NOBODY_HOME),
    )
    out = tmp_path / "out"
    assert module.main(["--model-file", "x", "--hardware", "test", "--out", str(out)]) == 1
    assert "was planned by fallback" in capsys.readouterr().err
    assert not out.exists()
