"""
0-Token Verbatim Source-Citation Verifier.

Eliminates LLM code-citation hallucinations by verifying every reported
`file:line:quote` against the real workspace file within a configurable
`+/- window` line band using whitespace normalization.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class Citation:
    file_path: str
    line: int
    quote: str


@dataclass(frozen=True)
class CitationResult:
    citation: Citation
    verified: bool
    matched_line: Optional[int]
    reason: str


@dataclass(frozen=True)
class VerificationSummary:
    total: int
    verified: int
    failed: int
    grounding_rate: float
    results: List[CitationResult]


def verify_citation(
    workspace_root: str | Path,
    citation: Citation,
    window: int = 4,
) -> CitationResult:
    """Verify a single `file:line:quote` citation against real source on disk."""
    root = Path(workspace_root).resolve()
    rel = citation.file_path.lstrip("/").replace("\\", "/")
    target = (root / rel).resolve()

    # Path traversal protection: must stay inside workspace_root
    try:
        target.relative_to(root)
    except ValueError:
        return CitationResult(citation, False, None, "path_outside_workspace")

    if not target.is_file():
        return CitationResult(citation, False, None, "file_not_found")

    needle = _norm_ws(citation.quote)
    if not needle:
        return CitationResult(citation, False, None, "empty_quote")

    if citation.line < 1:
        return CitationResult(citation, False, None, "invalid_line_number")

    try:
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return CitationResult(citation, False, None, f"read_error:{exc}")

    if not lines:
        return CitationResult(citation, False, None, "empty_file")

    start = max(1, citation.line - window)
    end = min(len(lines), citation.line + window)

    # 1) Single-line match within +/- window
    for ln in range(start, end + 1):
        if needle in _norm_ws(lines[ln - 1]):
            return CitationResult(citation, True, ln, "exact_line_match")

    # 2) Multi-line normalized span match across the +/- window
    span_text = _norm_ws(" ".join(lines[start - 1 : end]))
    if needle in span_text:
        return CitationResult(citation, True, citation.line, "window_span_match")

    return CitationResult(
        citation,
        False,
        None,
        f"quote_not_found_in_lines_{start}_{end}",
    )


def verify_citations(
    workspace_root: str | Path,
    citations: Iterable[Citation],
    window: int = 4,
) -> VerificationSummary:
    """Batch-verify all citations in an agent report and compute exact grounding rate."""
    results = [verify_citation(workspace_root, c, window=window) for c in citations]
    total = len(results)
    verified = sum(1 for r in results if r.verified)
    failed = total - verified
    rate = 1.0 if total == 0 else verified / total
    return VerificationSummary(
        total=total,
        verified=verified,
        failed=failed,
        grounding_rate=rate,
        results=results,
    )
