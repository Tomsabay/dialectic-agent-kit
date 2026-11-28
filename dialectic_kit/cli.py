"""
CLI entrypoint for dialectic-agent-kit (`python -m dialectic_kit`).

Subcommands:
- verify-citations --root <repo> --input <citations.json> [--window 4]
- route --input <findings.json> [--tight-lines 25] [--backend-error] [--native-ticket]
- lint-prompts --forbidden <id1,id2,...> <prompt_file1> [prompt_file2 ...]
- check-git --repo <repo> --fix-commit <sha> --frozen-tip <sha>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

from .leakage import check_git_anti_leakage, lint_prompts_for_leakage
from .router import ScoutFinding, route_phase1_findings
from .verifier import Citation, verify_citations


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="dialectic-check",
        description="0-Token Neuro-Symbolic Guardrails for Production Multi-Agent Systems",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ver = sub.add_parser("verify-citations", help="Verify file:line:quote citations verbatim on disk")
    p_ver.add_argument("--root", required=True, help="Workspace repository root")
    p_ver.add_argument("--input", required=True, help="JSON file containing list of {file_path, line, quote}")
    p_ver.add_argument("--window", type=int, default=4, help="Line tolerance window (+/-N, default 4)")

    p_rt = sub.add_parser("route", help="Deterministically route Phase-1 scout findings")
    p_rt.add_argument("--input", required=True, help="JSON file containing list of ScoutFinding objects")
    p_rt.add_argument("--tight-lines", type=int, default=25, help="Tight convergence threshold (default 25)")
    p_rt.add_argument("--backend-error", action="store_true", help="Production logs contain backend 5xx/panic")
    p_rt.add_argument("--native-ticket", action="store_true", help="Ticket explicitly mentions iOS/Android native client")

    p_lp = sub.add_parser("lint-prompts", help="Lint prompt templates for benchmark case-identifier leakage")
    p_lp.add_argument("--forbidden", required=True, help="Comma-separated forbidden class/file/ticket identifiers")
    p_lp.add_argument("files", nargs="+", help="Prompt template files to scan")

    p_git = sub.add_parser("check-git", help="Verify fix_commit is NOT an ancestor of frozen_tip")
    p_git.add_argument("--repo", required=True, help="Git repository path")
    p_git.add_argument("--fix-commit", required=True, help="Ground-truth fix commit SHA")
    p_git.add_argument("--frozen-tip", required=True, help="Frozen benchmark snapshot SHA")

    args = parser.parse_args(argv)

    if args.cmd == "verify-citations":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        cits = [Citation(r["file_path"], int(r["line"]), str(r["quote"])) for r in raw]
        summary = verify_citations(args.root, cits, window=args.window)
        out = {
            "total": summary.total,
            "verified": summary.verified,
            "failed": summary.failed,
            "grounding_rate": round(summary.grounding_rate, 4),
            "results": [
                {
                    "file_path": r.citation.file_path,
                    "line": r.citation.line,
                    "verified": r.verified,
                    "matched_line": r.matched_line,
                    "reason": r.reason,
                }
                for r in summary.results
            ],
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if summary.failed == 0 else 1

    if args.cmd == "route":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        findings = [
            ScoutFinding(
                scout_id=str(r["scout_id"]),
                file_path=str(r["file_path"]),
                line=int(r["line"]),
                stack=str(r["stack"]),
                citation_verified=bool(r.get("citation_verified", True)),
                confidence=float(r.get("confidence", 0.8)),
            )
            for r in raw
        ]
        dec = route_phase1_findings(
            findings,
            tight_line_threshold=args.tight_lines,
            has_backend_server_error_log=args.backend_error,
            ticket_mentions_native_client=args.native_ticket,
        )
        print(json.dumps(dec.__dict__, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "lint-prompts":
        forbidden = [s.strip() for s in args.forbidden.split(",") if s.strip()]
        rep = lint_prompts_for_leakage(args.files, forbidden)
        print(json.dumps({"passed": rep.passed, "violations": rep.violations}, ensure_ascii=False, indent=2))
        return 0 if rep.passed else 1

    if args.cmd == "check-git":
        clean = check_git_anti_leakage(args.repo, args.fix_commit, args.frozen_tip)
        print(json.dumps({"clean": clean, "fix_commit": args.fix_commit, "frozen_tip": args.frozen_tip}, indent=2))
        return 0 if clean else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
