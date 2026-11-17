<!--
 Copyright 2026 Google LLC

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at

     https://www.apache.org/licenses/LICENSE-2.0

 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# Standalone Codebase & Diff Audits (`/sdd-egm-audit`)

Run SDD-EGM's **3 test goldfish** and **7 code goldfish** on any existing repository, folder, or uncommitted diff (`git`, `hg`, or `jj`) with **zero setup**—no `architecture_brief.md`, `design.md`, or `spec.md` required, and **nothing is ever written into your repository**.

* **0-to-1 Build Workflows**: [**Developer Workflows**](developer-workflows.md) · **Flag Matrix**: [**Command Cheatsheet**](cheatsheet.md) · **28 Goldfish Rubrics**: [**Technical Reference (`reference.md`)**](reference.md) · **Errors**: [**Troubleshooting**](troubleshooting.md)

---

## 1. Common Commands

You can pass structured flags or write what you want in plain English:

| Goal | Command |
| :--- | :--- |
| **Audit a repository or subdirectory** | `/sdd-egm-audit` or `/sdd-egm-audit src/auth` |
| **Pre-PR check on uncommitted changes** (`git`, `hg`, or `jj`, including untracked files) | `/sdd-egm-audit --diff` *(or `/sdd-egm-audit "check my uncommitted changes"`)* |
| **Audit an early prototype that has no tests yet** | `/sdd-egm-audit --scope code` *(skips the Test Audit's zero-test blocker)* |
| **Audit test & AI eval quality only** | `/sdd-egm-audit tests/ --scope tests` |
| **Check a specific risk or contract claim (`--focus`)** | `/sdd-egm-audit src/api --focus "verify retry backoff matches the API spec"` |

* **Large repositories (`>150` candidate files)**: The skill prints file counts per top-level directory and asks you to narrow `target_path` or confirm before launching subagents.
* **Ignored & vendored paths**: Automatically respects `.gitignore` / `hg` / `jj` ignore rules and skips `vendor/`, `third_party/`, `node_modules/`, lockfiles, build outputs, and `docs/openspec/specs/**`.

---

## 2. What the 10 Goldfish Critics Check

`/sdd-egm-audit` partitions your target files into **production code**, **unit/integration tests**, **live LLM/agent evals**, and **prompt/agent files**, then runs two audits in sequence:

1. **Test Rigor Audit (3 goldfish)**:
   * **Test Rigor**: Flags tautological assertions, missing boundary or error-path coverage, and tests that still pass when logic breaks.
   * **Test Fidelity**: Verifies tests invoke real production modules (no SUT bypass), checks fake/stub contract fidelity against real dependencies, catches shared state leaks, and flags brittle change-detector expectations.
   * **Eval Rigor** *(runs automatically when test files call real LLM/agent SDKs)*: Checks live evaluation rubrics, thresholds, and mock masquerading.
   * *Note*: Under `--scope all` (default) or `--scope tests`, executable code with zero test files triggers a `NO_TEST_FILES_GENERATED` blocker—pass `--scope code` when auditing intentionally untested spikes.
2. **Code Critic Audit (7 goldfish)**:
   * **Authenticity**: Hunts hardcoded returns, hollow stubs, ignored parameters, weakened tests in `TestDiff` (`--diff`), and mismatches between code and `README.md` / doc promises.
   * **Security**: Injection flaws, auth/input validation gaps, path traversal, and hardcoded secrets.
   * **Agentic Security**: Inspects both code and agent/prompt blueprints (`SKILL.md`, `agents/*.md`, `rules/*.md`, `.prompt`, `plugin.json`) for prompt injection, unsafe tool/shell execution, and missing guardrails.
   * **Runtime Resilience**: Missing timeouts, unbounded retries or queues, swallowed exceptions, and resource leaks.
   * **General Defects**: Reads code and executable prompt/skill files as a whole without a narrow checklist and flags concrete inputs, prior states, or call sequences where actual behavior diverges from intended behavior.
   * **Prompt Governance**: Inspects prompts and LLM SDK calls for unpinned models, brittle output parsing, and contradictory instructions.
   * **Contract & Readability**: Dead code, broken error contracts, and type/interface mismatches.

---

## 3. Reading the Report

* **Zero repository footprint**: Sub-reports and the unified `sdd_egm_audit_report.md` are saved only in the conversation's artifact directory and rendered in chat.
* **Spot-checked provenance**: Before presenting the report, the main agent re-reads cited lines for Blocker and Major findings and labels each one **`Confirmed in code (<file>:<lines>)`** vs. **`Reported by auditor`**.
* **Focus answers**: When `--focus "<question>"` is supplied, Section 2 (`Executive Summary`) includes a dedicated **`Audit Focus Resolution`** answering your question with code citations.
* **What `🟢 APPROVED` means without a spec**: Because standalone mode has no `spec.md` defining intended behavior, `APPROVED` means no blocker was found in the existing code or tests—*not* that the code implements every product requirement you had in mind.
