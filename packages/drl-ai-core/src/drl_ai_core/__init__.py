"""Shared deterministic utilities for DRL AI components."""

from .bakeoff import (
    BakeoffCandidate,
    load_bakeoff_register,
    run_bakeoff_scaffold,
    selected_candidate,
)
from .bakeoff_harness import (
    BakeoffError,
    BakeoffReport,
    BakeoffTask,
    CandidateRun,
    EvidenceGate,
    GraderSpec,
    RoleQualification,
    TaskResult,
    TaskSuite,
    grade_response,
    load_task_suite,
    qualify,
    run_bakeoff,
    run_candidate,
    summarise_blockers,
)
from .gateway import ModelGateway
from .http_provider import HttpOpenAICompatibleProvider, strip_reasoning
from .mock_provider import MockOpenWeightProvider
from .providers import (
    ChatMessage,
    ClosedWeightRejectedError,
    CompletionConstraints,
    ModelIdentity,
    ModelProvider,
    OutputMode,
    ProviderError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    StructuredModelResponse,
)
from .scripted_provider import ScriptedProvider
from .security import canonical_digest, redact_text
from .structured_output import (
    StructuredOutputError,
    StructuredOutputValidator,
    StructuredParseResult,
    StructuredTraceEvent,
    ValidationIssue,
    clip_middle,
    contains_injection_marker,
    extract_json_candidate,
    validate_against_schema,
)

__all__ = [
    "BakeoffCandidate",
    "BakeoffError",
    "BakeoffReport",
    "BakeoffTask",
    "CandidateRun",
    "ChatMessage",
    "ClosedWeightRejectedError",
    "CompletionConstraints",
    "EvidenceGate",
    "GraderSpec",
    "HttpOpenAICompatibleProvider",
    "MockOpenWeightProvider",
    "ModelGateway",
    "ModelIdentity",
    "ModelProvider",
    "OutputMode",
    "ProviderError",
    "ProviderTimeoutError",
    "ProviderUnavailableError",
    "ScriptedProvider",
    "RoleQualification",
    "StructuredModelResponse",
    "StructuredOutputError",
    "StructuredOutputValidator",
    "StructuredParseResult",
    "StructuredTraceEvent",
    "TaskResult",
    "TaskSuite",
    "ValidationIssue",
    "canonical_digest",
    "clip_middle",
    "contains_injection_marker",
    "extract_json_candidate",
    "grade_response",
    "load_bakeoff_register",
    "load_task_suite",
    "qualify",
    "redact_text",
    "run_bakeoff",
    "run_bakeoff_scaffold",
    "selected_candidate",
    "run_candidate",
    "strip_reasoning",
    "summarise_blockers",
    "validate_against_schema",
]

__version__ = "0.4.0"
