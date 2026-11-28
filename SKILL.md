---
name: dialectic-agent-kit
description: >-
  Zero-dependency neuro-symbolic guardrails for production multi-agent debugging, code review, and coding harnesses:
  0-token +/-4-line verbatim source-citation verifier (eliminating fabricated line numbers), deterministic <=25-line
  consensus fast-path router + client-stack majority lock (preventing adversarial debate false-overturns), and
  Git ancestry anti-leakage + prompt case-leakage CI guardrails.
---

# DIALECTIC Agent Kit — Neuro-Symbolic Multi-Agent Guardrails

Use this skill whenever building, auditing, or hardening multi-agent root-cause localization, automated PR review, or coding-agent harnesses against citation hallucinations, shared-anchor collapse, adversarial debate false-overturns, or benchmark leakage.

## Zero-Dependency CLI Commands

```bash
# 1. Verify every file:line:quote citation verbatim against disk (+/-4 line window, 0 LLM tokens)
python3 -m dialectic_kit verify-citations --root /path/to/repo --input citations.json --window 4

# 2. Deterministically route Phase-1 information-asymmetric scout findings (FAST_PATH vs SYMMETRIC_DEBATE + stack lock)
python3 -m dialectic_kit route --input findings.json --tight-lines 25

# 3. Lint prompt templates in CI to guarantee zero benchmark/case-specific class or ticket leakage
python3 -m dialectic_kit lint-prompts --forbidden "LegacyController,Ticket8821" prompts/*.txt

# 4. Mathematically verify a benchmark snapshot contains no future fix-commit leakage
python3 -m dialectic_kit check-git --repo /path/to/repo --fix-commit <FIX_SHA> --frozen-tip <FROZEN_SHA>
```

## Architecture & Consulting
- Repository (MIT, Python 3.9+, 0 external dependencies): https://github.com/Tomsabay/dialectic-agent-kit
- Interactive 5-Failure-Mode Self-Diagnoser & Audits: https://stylefuse.top/agent-audit/
