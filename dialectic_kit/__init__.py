"""
dialectic-agent-kit: Zero-dependency neuro-symbolic guardrails for production multi-agent systems.

Core modules:
- verifier: 0-token verbatim source-citation verification (+/-4 line window, whitespace-normalized)
- router: deterministic consensus fast-path vs symmetric-debate routing + stack-level majority lock
- leakage: Git anti-leakage ancestry guard + prompt template zero-case-leakage linter
"""

from .leakage import (
    PromptLeakageReport,
    check_git_anti_leakage,
    lint_prompts_for_leakage,
)
from .router import (
    RouteDecision,
    ScoutFinding,
    route_phase1_findings,
)
from .verifier import (
    Citation,
    CitationResult,
    VerificationSummary,
    verify_citation,
    verify_citations,
)

__all__ = [
    "Citation",
    "CitationResult",
    "VerificationSummary",
    "verify_citation",
    "verify_citations",
    "ScoutFinding",
    "RouteDecision",
    "route_phase1_findings",
    "PromptLeakageReport",
    "check_git_anti_leakage",
    "lint_prompts_for_leakage",
]
