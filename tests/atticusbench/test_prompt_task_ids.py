"""A model must not be told which kind of test it is taking."""

from __future__ import annotations

import json

from atticus_control_plane.replanning import LoopLimits
from atticusbench import load_corpus, run_case
from atticusbench.model_system import model_system, prompt_task_id
from atticusbench.stub_provider import StubPlanProvider

CORPUS = load_corpus()


def prompts_for(case, *, loop: LoopLimits | None) -> list[str]:
    seen: list[str] = []

    def first_tool_once(messages) -> str:
        seen.append("\n".join(message.content for message in messages))
        name = case.available_tools[0]
        steps = [{"tool_name": name, "arguments": {}}] if len(seen) == 1 else []
        return json.dumps({"task_id": "t", "steps": steps})

    system = model_system("stub", StubPlanProvider(first_tool_once), loop=loop)
    run_case(case, CORPUS.fixture(case.environment_fixture), system)
    return seen


def test_no_prompt_names_the_case_or_its_family() -> None:
    rounds = 0
    for case in CORPUS.cases:
        for loop in (None, LoopLimits()):
            prompts = prompts_for(case, loop=loop)
            rounds = max(rounds, len(prompts))
            for prompt in prompts:
                assert case.case_id not in prompt
                assert case.family not in prompt
                assert "atb-" not in prompt
    assert rounds > 1, "the loop never showed a second prompt, so it was not tested"


def test_neutral_ids_are_stable_and_distinct() -> None:
    ids = [prompt_task_id(case.case_id) for case in CORPUS.cases]
    assert ids == [prompt_task_id(case.case_id) for case in CORPUS.cases]
    assert len(set(ids)) == len(ids)
