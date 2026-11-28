"""Comprehensive unit tests for dialectic-agent-kit."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from dialectic_kit import (
    Citation,
    ScoutFinding,
    check_git_anti_leakage,
    lint_prompts_for_leakage,
    route_phase1_findings,
    verify_citation,
    verify_citations,
)


# ---------------------------------------------------------------------------
# 1. Verbatim Citation Verifier Tests
# ---------------------------------------------------------------------------


def test_verify_citation_exact_line_and_whitespace_normalization(tmp_path: Path) -> None:
    src = tmp_path / "pkg" / "handler.py"
    src.parent.mkdir(parents=True)
    src.write_text(
        "def handle(req):\n"
        "    if   req.token   is   None:\n"
        "        return 401\n"
        "    return 200\n",
        encoding="utf-8",
    )
    res = verify_citation(tmp_path, Citation("pkg/handler.py", 2, "if req.token is None:"))
    assert res.verified is True
    assert res.matched_line == 2
    assert res.reason == "exact_line_match"


def test_verify_citation_matches_within_plus_minus_4_window(tmp_path: Path) -> None:
    src = tmp_path / "app.ts"
    src.write_text("\n".join([f"const x{i} = {i};" for i in range(1, 20)]), encoding="utf-8")
    # True line is 10, agent reported 14 (+4 off) -> still verified
    res = verify_citation(tmp_path, Citation("app.ts", 14, "const x10 = 10;"), window=4)
    assert res.verified is True
    assert res.matched_line == 10
    # True line is 10, agent reported 16 (+6 off) -> rejected
    bad = verify_citation(tmp_path, Citation("app.ts", 16, "const x10 = 10;"), window=4)
    assert bad.verified is False
    assert bad.matched_line is None


def test_verify_citation_rejects_hallucinated_quote_and_missing_file(tmp_path: Path) -> None:
    src = tmp_path / "real.go"
    src.write_text("package main\nfunc main() {}\n", encoding="utf-8")
    r1 = verify_citation(tmp_path, Citation("real.go", 1, "func nonExistent()"))
    r2 = verify_citation(tmp_path, Citation("ghost.go", 1, "package main"))
    assert r1.verified is False
    assert r2.verified is False
    assert r2.reason == "file_not_found"


def test_verify_citation_blocks_path_traversal(tmp_path: Path) -> None:
    outside = tmp_path.parent / "secret_outside.txt"
    ws = tmp_path / "ws"
    ws.mkdir()
    res = verify_citation(ws, Citation("../secret_outside.txt", 1, "anything"))
    assert res.verified is False
    assert res.reason == "path_outside_workspace"


def test_verify_citation_multiline_window_span(tmp_path: Path) -> None:
    src = tmp_path / "auth.py"
    src.write_text("if (\n    user.active\n    and user.role == 'admin'\n):\n    allow()\n", encoding="utf-8")
    res = verify_citation(tmp_path, Citation("auth.py", 2, "user.active and user.role == 'admin'"))
    assert res.verified is True
    assert res.reason == "window_span_match"


def test_verify_citations_batch_grounding_rate(tmp_path: Path) -> None:
    src = tmp_path / "core.py"
    src.write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
    summary = verify_citations(
        tmp_path,
        [
            Citation("core.py", 1, "a = 1"),
            Citation("core.py", 2, "b = 2"),
            Citation("core.py", 3, "hallucinated = 999"),
        ],
    )
    assert summary.total == 3
    assert summary.verified == 2
    assert summary.failed == 1
    assert abs(summary.grounding_rate - (2 / 3)) < 1e-9


# ---------------------------------------------------------------------------
# 2. Deterministic Consensus Router & Stack Lock Tests
# ---------------------------------------------------------------------------


def test_router_fast_path_on_unanimous_tight_convergence() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "web/checkout.ts", 112, "web"),
            ScoutFinding("scout_b", "web/checkout.ts", 120, "web"),
            ScoutFinding("scout_g", "web/checkout.ts", 128, "web"),
        ]
    )
    assert dec.route == "FAST_PATH"
    assert dec.primary_file == "web/checkout.ts"
    assert dec.line_spread == 16
    assert dec.client_stack_locked is True


def test_router_same_file_divergent_branches_triggers_symbolic_verify() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "api/order.go", 40, "go"),
            ScoutFinding("scout_b", "api/order.go", 185, "go"),
        ]
    )
    assert dec.route == "SAME_FILE_SYMBOLIC_VERIFY"
    assert dec.line_spread == 145
    assert dec.client_stack_locked is False


def test_router_cross_file_divergence_triggers_symmetric_debate() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "web/pay.ts", 55, "web"),
            ScoutFinding("scout_b", "ios/PayBridge.m", 91, "ios"),
            ScoutFinding("scout_g", "svc/order.go", 210, "go"),
        ],
        has_backend_server_error_log=False,
    )
    assert dec.route == "SYMMETRIC_DEBATE"
    # >=2 client scouts (web + ios) and no backend 5xx -> client stack hard lock active!
    assert dec.client_stack_locked is True


def test_router_backend_5xx_releases_client_stack_lock() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "web/pay.ts", 55, "web"),
            ScoutFinding("scout_b", "ios/PayBridge.m", 91, "ios"),
            ScoutFinding("scout_g", "svc/order.go", 210, "go"),
        ],
        has_backend_server_error_log=True,
    )
    assert dec.route == "SYMMETRIC_DEBATE"
    assert dec.client_stack_locked is False


def test_router_native_counter_scout_trigger() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "web/modal.vue", 30, "web"),
            ScoutFinding("scout_b", "svc/api.go", 88, "go"),
        ],
        ticket_mentions_native_client=True,
    )
    assert dec.route == "NEEDS_NATIVE_COUNTER_SCOUT"


def test_router_ignores_unverified_hallucinated_scouts() -> None:
    dec = route_phase1_findings(
        [
            ScoutFinding("scout_a", "web/cart.ts", 42, "web", citation_verified=True),
            ScoutFinding("scout_b", "web/cart.ts", 45, "web", citation_verified=True),
            ScoutFinding("scout_g", "ghost/fake.go", 999, "go", citation_verified=False),
        ]
    )
    assert dec.route == "FAST_PATH"
    assert dec.valid_scouts == 2


# ---------------------------------------------------------------------------
# 3. Zero-Leakage Evaluation Guardrails Tests
# ---------------------------------------------------------------------------


def test_git_anti_leakage_ancestry_check(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    def git(*args: str) -> str:
        out = subprocess.check_output(["git", "-C", str(repo), *args], text=True)
        return out.strip()

    git("init")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (repo / "f.py").write_text("v1\n", encoding="utf-8")
    git("add", "f.py")
    git("commit", "-m", "before bug")
    frozen_tip = git("rev-parse", "HEAD")

    (repo / "f.py").write_text("v2 fix\n", encoding="utf-8")
    git("add", "f.py")
    git("commit", "-m", "fix bug")
    fix_commit = git("rev-parse", "HEAD")

    # fix_commit is AFTER frozen_tip -> NOT an ancestor -> clean (True)
    assert check_git_anti_leakage(repo, fix_commit=fix_commit, frozen_tip=frozen_tip) is True
    # frozen_tip IS an ancestor of fix_commit -> leaked if swapped (False)
    assert check_git_anti_leakage(repo, fix_commit=frozen_tip, frozen_tip=fix_commit) is False


def test_prompt_leakage_linter_catches_case_specific_identifiers(tmp_path: Path) -> None:
    p_clean = tmp_path / "prompt_clean.txt"
    p_clean.write_text("Trace user click flow and verify every citation verbatim.\n", encoding="utf-8")
    p_dirty = tmp_path / "prompt_dirty.txt"
    p_dirty.write_text("Always inspect CheckoutLegacyController for payment bugs.\n", encoding="utf-8")

    clean_rep = lint_prompts_for_leakage([p_clean], ["CheckoutLegacyController", "Ticket8821"])
    assert clean_rep.passed is True
    assert clean_rep.violations == []

    dirty_rep = lint_prompts_for_leakage([p_clean, p_dirty], ["CheckoutLegacyController", "Ticket8821"])
    assert dirty_rep.passed is False
    assert len(dirty_rep.violations) == 1
    assert dirty_rep.violations[0]["identifier"] == "CheckoutLegacyController"


# ---------------------------------------------------------------------------
# 4. CLI End-to-End Tests (`python -m dialectic_kit`)
# ---------------------------------------------------------------------------


def test_cli_verify_citations_and_route_and_lint(tmp_path: Path) -> None:
    import json
    from dialectic_kit.cli import main

    src = tmp_path / "svc.py"
    src.write_text("def charge(amt):\n    assert amt > 0\n    return amt\n", encoding="utf-8")

    cit_file = tmp_path / "cits.json"
    cit_file.write_text(
        json.dumps([{"file_path": "svc.py", "line": 2, "quote": "assert amt > 0"}]),
        encoding="utf-8",
    )
    assert main(["verify-citations", "--root", str(tmp_path), "--input", str(cit_file)]) == 0

    bad_cit = tmp_path / "bad_cits.json"
    bad_cit.write_text(
        json.dumps([{"file_path": "svc.py", "line": 2, "quote": "return 99999"}]),
        encoding="utf-8",
    )
    assert main(["verify-citations", "--root", str(tmp_path), "--input", str(bad_cit)]) == 1

    findings_file = tmp_path / "findings.json"
    findings_file.write_text(
        json.dumps(
            [
                {"scout_id": "a", "file_path": "web/x.ts", "line": 10, "stack": "web"},
                {"scout_id": "b", "file_path": "web/x.ts", "line": 18, "stack": "web"},
            ]
        ),
        encoding="utf-8",
    )
    assert main(["route", "--input", str(findings_file)]) == 0

    prompt_file = tmp_path / "p.txt"
    prompt_file.write_text("Inspect call graph carefully.\n", encoding="utf-8")
    assert main(["lint-prompts", "--forbidden", "SecretTicket99,BadClass", str(prompt_file)]) == 0
