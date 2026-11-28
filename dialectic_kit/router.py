"""
Deterministic Multi-Agent Consensus Router & Stack-Level Majority Lock.

Prevents two common production multi-agent failure modes:
1. Adversarial False-Overturn: forcing debate when independent scouts already
   converged tightly (<=25 lines in the same file) causes prosecutors to invent
   counter-arguments that overturn correct root causes.
2. Cross-Stack Blame Shifting: when >=2 scouts isolate a frontend/client defect
   and production logs show zero server 5xx/panic errors, a mechanical stack lock
   prevents the final arbiter from shifting blame to backend microservices.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import List, Optional, Sequence

CLIENT_STACKS = frozenset({"ios", "android", "web", "h5", "miniapp", "frontend", "client"})
BACKEND_STACKS = frozenset({"go", "php", "java", "python", "node", "rust", "backend", "server"})


@dataclass(frozen=True)
class ScoutFinding:
    scout_id: str
    file_path: str
    line: int
    stack: str  # e.g. "ios", "android", "web", "go", "backend"
    citation_verified: bool = True
    confidence: float = 0.8


@dataclass(frozen=True)
class RouteDecision:
    route: str  # "FAST_PATH" | "SAME_FILE_SYMBOLIC_VERIFY" | "SYMMETRIC_DEBATE" | "NEEDS_NATIVE_COUNTER_SCOUT"
    primary_file: Optional[str]
    line_spread: Optional[int]
    client_stack_locked: bool
    reason: str
    valid_scouts: int


def route_phase1_findings(
    findings: Sequence[ScoutFinding],
    *,
    tight_line_threshold: int = 25,
    has_backend_server_error_log: bool = False,
    ticket_mentions_native_client: bool = False,
) -> RouteDecision:
    """
    Deterministically route Phase-1 information-asymmetric scout findings.

    Only scouts with `citation_verified=True` participate in consensus routing.
    """
    valid = [f for f in findings if f.citation_verified]
    if not valid:
        return RouteDecision(
            route="SYMMETRIC_DEBATE",
            primary_file=None,
            line_spread=None,
            client_stack_locked=False,
            reason="no_verified_scouts_fallback_to_full_investigation",
            valid_scouts=0,
        )

    stacks = [f.stack.lower() for f in valid]
    client_votes = sum(1 for s in stacks if s in CLIENT_STACKS)
    has_native_scout = any(s in {"ios", "android"} for s in stacks)

    # Native counter-scout trigger: ticket explicitly cites iOS/Android, yet 0 scouts inspected native code
    if ticket_mentions_native_client and not has_native_scout:
        return RouteDecision(
            route="NEEDS_NATIVE_COUNTER_SCOUT",
            primary_file=valid[0].file_path,
            line_spread=None,
            client_stack_locked=False,
            reason="ticket_mentions_native_client_but_no_native_repo_inspected",
            valid_scouts=len(valid),
        )

    # Stack-level client majority hard lock: >=2 client scouts + no backend 5xx/error/panic log
    client_stack_locked = (client_votes >= 2) and (not has_backend_server_error_log)

    file_counts = Counter(f.file_path for f in valid)
    top_file, top_count = file_counts.most_common(1)[0]
    same_file_lines = [f.line for f in valid if f.file_path == top_file]
    spread = max(same_file_lines) - min(same_file_lines) if same_file_lines else 0

    # Green fast-path: >=2 verified scouts independently converged on the same file within <=25 lines
    if top_count >= 2 and top_count == len(valid) and spread <= tight_line_threshold:
        return RouteDecision(
            route="FAST_PATH",
            primary_file=top_file,
            line_spread=spread,
            client_stack_locked=client_stack_locked,
            reason=f"unanimous_tight_convergence_spread_{spread}_skip_debate",
            valid_scouts=len(valid),
        )

    # Majority tight convergence (>=2 out of 3 on exact same spot <=25 lines)
    if top_count >= 2 and spread <= tight_line_threshold:
        return RouteDecision(
            route="FAST_PATH",
            primary_file=top_file,
            line_spread=spread,
            client_stack_locked=client_stack_locked,
            reason=f"majority_tight_convergence_{top_count}_of_{len(valid)}_spread_{spread}",
            valid_scouts=len(valid),
        )

    # Same file, divergent branches (>25 lines apart) -> symbolic dry-run verification
    if top_count == len(valid) and len(valid) >= 2 and spread > tight_line_threshold:
        return RouteDecision(
            route="SAME_FILE_SYMBOLIC_VERIFY",
            primary_file=top_file,
            line_spread=spread,
            client_stack_locked=client_stack_locked,
            reason=f"same_file_divergent_branches_spread_{spread}",
            valid_scouts=len(valid),
        )

    # Cross-file divergence -> symmetric tournament debate
    return RouteDecision(
        route="SYMMETRIC_DEBATE",
        primary_file=top_file,
        line_spread=spread,
        client_stack_locked=client_stack_locked,
        reason=f"cross_file_divergence_across_{len(file_counts)}_files",
        valid_scouts=len(valid),
    )
