"""
Zero-Leakage Evaluation Guardrails.

1. Git Ancestry Anti-Leakage Check: mathematically proves that a ground-truth
   `fix_commit` is NOT an ancestor of the `frozen_tip` benchmark snapshot
   (`not is_ancestor(fix_commit, frozen_tip)`).
2. Prompt Template Case-Leakage Linter: enforces that no benchmark-specific
   class names, filenames, or ticket IDs leak into system prompts.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence


@dataclass(frozen=True)
class PromptLeakageReport:
    passed: bool
    violations: List[Dict[str, str]]


def check_git_anti_leakage(
    repo_path: str | Path,
    fix_commit: str,
    frozen_tip: str,
) -> bool:
    """
    Return True iff `fix_commit` is strictly NOT an ancestor of `frozen_tip`.

    Uses `git merge-base --is-ancestor`:
    - exit code 0 => fix_commit IS an ancestor of frozen_tip => LEAKED (returns False)
    - exit code 1 => fix_commit is NOT an ancestor => CLEAN (returns True)
    - other exit codes => raises RuntimeError (invalid SHA / repo error)
    """
    proc = subprocess.run(
        ["git", "-C", str(repo_path), "merge-base", "--is-ancestor", fix_commit, frozen_tip],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 1:
        return True
    if proc.returncode == 0:
        return False
    raise RuntimeError(f"git merge-base failed (rc={proc.returncode}): {proc.stderr.strip()}")


def lint_prompts_for_leakage(
    prompt_files: Iterable[str | Path],
    forbidden_identifiers: Sequence[str],
    *,
    case_sensitive: bool = False,
) -> PromptLeakageReport:
    """
    Scan prompt template files for any benchmark-specific class/file/ticket identifiers.
    Intended to be wired into CI unit tests to guarantee 0% benchmark overfitting.
    """
    flags = 0 if case_sensitive else re.IGNORECASE
    compiled = [
        (ident, re.compile(rf"(?<![A-Za-z0-9_]){re.escape(ident)}(?![A-Za-z0-9_])", flags))
        for ident in forbidden_identifiers
        if ident.strip()
    ]
    violations: List[Dict[str, str]] = []
    for pf in prompt_files:
        p = Path(pf)
        content = p.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(content.splitlines(), start=1):
            for ident, rx in compiled:
                if rx.search(line):
                    violations.append(
                        {
                            "file": str(p),
                            "line": str(lineno),
                            "identifier": ident,
                            "snippet": line.strip()[:120],
                        }
                    )
    return PromptLeakageReport(passed=(len(violations) == 0), violations=violations)
