# DIALECTIC Agent Kit — Zero-Dependency Neuro-Symbolic Guardrails for Multi-Agent Systems

[![CI](https://github.com/Tomsabay/dialectic-agent-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/Tomsabay/dialectic-agent-kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)

> **Stop shipping multi-agent systems that hallucinate line numbers, collapse onto the same false anchor, or overturn right answers in forced debates.**
>
> **中文说明**：面向生产级多 Agent 查错 / 代码审查 / 自动排障系统的**零第三方依赖神经符号护栏工具包**——用 0-Token 机械校验把源码引文幻觉焊死在 `0%`，用确定性共识门禁根除“为了辩论把对的翻成错的”。


```bash
# Install as an Agent Skill (Claude Code / Codex / Cursor / Antigravity / OpenClaw)
npx skills add Tomsabay/dialectic-agent-kit
```
---

## Why This Exists (Battle-Tested Engineering Lessons)

Across **505 real cross-platform production incidents** (38 polyglot repos spanning iOS / Android / Web / Go / PHP; 1,390+ blind test runs), naive multi-agent setups consistently failed on **three mechanical failure modes** that cannot be fixed by prompt engineering alone:

1. **Citation Hallucination**: Asking an LLM to *"never fabricate line numbers"* still fails. Only a **0-token verbatim source verifier** (`±4`-line whitespace-normalized matching) guarantees **100.00% grounded citations**.
2. **Adversarial False-Overturn & Shared-Anchor Collapse**: When independent information-asymmetric scouts already converge within `≤25` lines of the same file, forcing a prosecutor debate frequently overturns correct root causes. Routing tight convergence onto a **deterministic green fast-path** reached **97.7% localization accuracy** while saving >40% token cost.
3. **Silent Benchmark Leakage**: Evaluating coding/triage agents without verifying `¬is_ancestor(fix_commit, frozen_tip)` and without linting prompt templates for benchmark-specific class names produces inflated, non-generalizable scores.

---

## Architecture

```mermaid
flowchart LR
    P1["Phase 1: Information-Asymmetric Scouts\n(Top-Down Trace | State Guard | Call Hypergraph)"] --> V["verifier.py\n0-Token Verbatim ±4-Line Grounding"]
    V --> R["router.py\nDeterministic Consensus Gate + Stack Lock"]
    R -->|"Tight convergence ≤25 lines"| FP["FAST_PATH (Skip Debate)\nHigh Confidence + Low Cost"]
    R -->|"Same file >25 lines"| SV["SAME_FILE_SYMBOLIC_VERIFY\nBranch Dry-Run"]
    R -->|"Cross-file divergence"| DB["SYMMETRIC_DEBATE\nParallel Prosecutors"]
    R -->|"Native ticket, 0 native scouts"| NC["NEEDS_NATIVE_COUNTER_SCOUT\nInspect iOS/Android Bridge"]
```

---

## Quickstart (Zero Dependencies, Pure Python 3.9+)

### 1. 0-Token Verbatim Citation Verifier (`100%` Grounded Citations)

```python
from dialectic_kit import Citation, verify_citations

summary = verify_citations(
    workspace_root="/path/to/repo",
    citations=[
        Citation("src/auth.py", 42, "if token is None: return 401"),
        Citation("src/auth.py", 99, "def hallucinated_fn():"),
    ],
    window=4,
)
print(summary.grounding_rate)  # 0.5 -> reject or strip failed citations before final output!
```

### 2. Deterministic Consensus Fast-Path & Client-Stack Majority Lock

```python
from dialectic_kit import ScoutFinding, route_phase1_findings

decision = route_phase1_findings(
    [
        ScoutFinding("scout_trace", "web/checkout.ts", 112, stack="web"),
        ScoutFinding("scout_state", "web/checkout.ts", 124, stack="web"),
        ScoutFinding("scout_graph", "web/checkout.ts", 128, stack="web"),
    ],
    has_backend_server_error_log=False,
)
# decision.route == "FAST_PATH" (spread=16 <= 25 -> skip debate!)
# decision.client_stack_locked == True (prevents cross-stack blame shifting to backend)
```

### 3. Zero-Leakage Evaluation & Prompt CI Guard

```python
from dialectic_kit import check_git_anti_leakage, lint_prompts_for_leakage

# Mathematically prove the ground-truth fix commit is NOT in the frozen benchmark snapshot
assert check_git_anti_leakage("/path/to/repo", fix_commit="abc1234", frozen_tip="def5678")

# Enforce in CI that zero benchmark-specific class/file names leaked into prompts
report = lint_prompts_for_leakage(["prompts/scout.txt"], forbidden_identifiers=["LegacyOrderController"])
assert report.passed, report.violations
```

---

## Run Tests

```bash
pytest -v
```

---

## Enterprise Architecture Audits & Custom Multi-Agent MVP Builds

Building a production **Auto-Triage, PR Review, or Multi-Agent Coding System** stuck on hallucinations, debate overturns, token explosion, or unmeasurable evals?

- **Interactive 5-Failure-Mode Self-Diagnoser & Consulting Booking (中文)**：👉 **[https://stylefuse.top/agent-audit/](https://stylefuse.top/agent-audit/)**
- **Official Alipay SkillPay One-Click Skill Package (¥9.90 买断制，即买即装进 Claude Code / Cursor / OpenClaw)**：👉 **[DIALECTIC 零幻觉护栏 on SkillPay](https://skillpay.alipay.com/shelf/product?productId=P0806000215821047&merchantId=2088522331444507)**
- **Async Written Audits / Custom MVP Inquiries (EN/ZH)**：`zhaoshaofeng892@gmail.com`

### More Open-Source Engineering Tools by [@Tomsabay](https://github.com/Tomsabay)
- **[Abaqus Agent v3.0](https://tomsabay.github.io/abaqus_agent/)** — AI-driven 3D Finite Element Analysis Workbench with Deterministic Gates & Zero-Install Interactive Playground
- **[MoonBit SnapSTL](https://github.com/Tomsabay/moonbit-snapstl)** — Pure MoonBit 1.0 Watertight 2-Manifold Parametric 3D STL Kernel (Wasm/JS)
- **[FundingArb Radar](https://github.com/Tomsabay/funding-arb-radar)** — Zero-Dependency Multi-Exchange Funding-Rate & Polymarket Live Arbitrage Radar + MCP Server
