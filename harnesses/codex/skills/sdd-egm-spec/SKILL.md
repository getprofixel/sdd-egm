---
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
name: sdd-egm-spec
disable-model-invocation: true
description: Normative Gherkin specification compiler. Translates approved technical designs into formal RFC 2119 requirements and executable, self-contained Gherkin acceptance scenarios.
---

# $sdd-egm-spec: Normative Gherkin Specification Compiler & Critic Audit

**Codex invocation & subagent dispatch**: Invoke this skill via `$sdd-egm-spec` (or run `/skills` to pick it from the skills menu). Resolve `<plugin_root>` as the absolute directory 3 levels above this `SKILL.md` (`<plugin_root>/skills/sdd-egm-spec/SKILL.md`). Launch each subagent this skill names via `spawn_agent` as a general-purpose subagent with fresh-context isolation: inspect the active `spawn_agent` schema and pass `fork_context: false` when `fork_context` is present or `fork_turns: "none"` when `fork_turns` is present (never inherit parent conversation turns), and when `task_name` is present pass a unique lowercase `task_name` on every spawn (for example `<agent_name>_1`, `<agent_name>_2`—never reuse a `task_name` in the same session). Begin every subagent prompt with: `"Read and follow your role persona in <plugin_root>/agents/<agent_name>.md (for example <plugin_root>/agents/sdd_egm_spec_critic.md; PluginRoot: <plugin_root>) before inspecting any target files."` Call `wait_agent` matching its active schema (`targets` in V1, or `{timeout_ms}` only in V2 where final replies arrive via `<inter_agent_message>`), read the subagent\'s final reply, and close it via `close_agent` when exposed.

**Usage:** `$sdd-egm-spec <subsystem_slug> [--spec-root <path>]`

---

## Overview

The `$sdd-egm-spec` skill orchestrates the automated compilation and verification of normative specifications (`spec.md`) from approved technical design documents (`design.md`) for the Elephant-Goldfish Spec-Driven Development (SDD) plugin.

It ingests architectural decisions, CUJs, goals, interface contracts, and operational contracts from Sections 1 through 4 of `design.md` directly without blocking on review milestone status. It translates design contracts into formal RFC 2119 requirements with continuous `REQ-XXXX` numbering, `* **Target File:** [<path>](/<abs_path_to_repo>/<path>)` attribution metadata inherited from `design.md` Section 4 Target Files Delta Table, and executable Gherkin acceptance scenarios grounded in physical disk files. It then dispatches the `sdd_egm_spec_critic` verifier for closed-loop parity and continuity auditing before providing a downstream handoff to `$sdd-egm-spec-apply`.

---

## Execution Rules

1. **Read-Only Design Ingest**: Never modify `design.md` during specification compilation.
2. **Physical Disk Grounding & Anti-Tautology Rule**: Gherkin acceptance criteria and preconditions for declarative configurations, prompts, schemas, and manifests MUST assert directly against physical files on disk. Permanent unit tests (`Test Tier: unit`) under `tests/` MUST exercise executable code or bounded structural/schema invariants (e.g., YAML frontmatter parsing via `yaml.safe_load` or canonical inventory set membership), NEVER English prose, narrative walkthroughs, or ASCII art scraping on prompts or documentation. For container packaging (`Dockerfile`), IaC (`Terraform`), and cloud infrastructure, acceptance criteria MUST specify native static validation commands (`hadolint Dockerfile`, `dockerfile_lint`, `terraform validate`, `tofu validate`), NEVER raw substring or regex assertions. Authoring synthetic in-test prompt simulators or mock state machines is prohibited.
3. **Continuous REQ-XXXX Numbering**: Maintain sequential, zero-padded 4-digit requirement numbering (`REQ-0001`, `REQ-0002`...) starting at `REQ-0001` (or the subsystem sequence start) without gaps, resets, or duplicates across the entire specification document. Author requirements using Markdown checkboxes: `### [ ] REQ-XXXX: <Title>`.
4. **RFC 2119 Rigor**: Every requirement statement MUST use strict uppercase RFC 2119 normative keywords (`SHALL`, `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, `MAY`).
5. **Deployment & Operational Parity**: If `design.md` specifies container packaging, infrastructure provisioning, or cloud deployment, `spec.md` MUST preserve these requirements with explicit operational verification scenarios. Degrading cloud deployment to offline unit test mocks is prohibited.
6. **Single-Responsibility Requirements**: A single `REQ-XXXX` MUST NOT bundle disparate concerns (e.g., mixing Python in-memory validation with Docker build directives or live cloud endpoints) and MUST NOT mix disparate test tiers across its scenarios (e.g., bundling static schema assertions with dynamic agent workflow execution). If a feature spans distinct operational concerns or execution tiers, it MUST be decomposed into separate sequential requirements.
7. **Plugin Script Resolution & No Temp Files**: Resolve `<plugin_root>` by ascending 3 directory levels from the discovered absolute path of this skill file (`<plugin_root>/skills/sdd-egm-spec/SKILL.md`); never substitute files from the user's repository for bundled plugin personas or scripts. Use `exec_command` only for read-only workspace/docroot inspection (`cat`, `sed`, `rg`, `ls`) and invoking `python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/specs/<subsystem_slug>/spec.md"`; write `{openspec_root}/specs/<subsystem_slug>/spec.md` via `apply_patch`. Target files created MUST be strictly bounded to `{openspec_root}/specs/<subsystem_slug>/spec.md` with zero `.sh` script files or `.tmp` shadow staging files generated (`ScriptFilesGenerated = 0`).

---

## Workflow Steps

### Step 1: Docroot Discovery & Ingest Pre-Flight Pass

1. **Parse Target Subsystem Slug**:
   * Extract `<subsystem_slug>` from user command arguments (e.g. `spec_compiler`).
   * Validate `<subsystem_slug>` against regex `^[a-z0-9_]+$`. If invalid, halt immediately with `InvalidSubsystemSlugError`.
2. **Resolve Docroot & Spec Root**:
   * If `--spec-root <path>` is supplied, verify directory existence and path containment within workspace root (`CanonicalPath(spec_root) <= CanonicalPath(workspace_root)`). If invalid, non-existent, or attempting path traversal outside project root, halt immediately with `InvalidSpecRootError`.
   * Discover `{openspec_root}` by locating `docs/openspec/` with fallback to `.openspec/` (or `<subproject>/docs/openspec/` with fallback `<subproject>/.openspec/` when scoped to a subproject in a monorepo). If neither exists, halt immediately with `OpenSpecRootNotFoundError`.
3.  **Bounded Turn 1 Loading of `design.md`**:
    *   Read `{openspec_root}/specs/<subsystem_slug>/design.md` on Turn 1 (and
        `{openspec_root}/architecture_brief.md` only if needed to inherit
        `sdd_implements`). Do **NOT** read sibling SDD skills, subagent `.md`
        files (`sdd_egm_spec_critic.md`), `sdd_egm_concordance_lint.py` source
        code, or review reports (`goldfish_review_report.md`).
4. **Missing Design Document Error Handling**:
    * If `design.md` does not exist on disk, is missing, or is 0 bytes:

        * Halt immediately on Turn 1 without creating or modifying any files with `MissingDesignArtifactError`.
        * Emit an informative error message directing the user to draft the technical design first via `$sdd-egm-draft-and-discuss <subsystem_slug>`:

        ```text
        Error [MissingDesignArtifactError]: Technical design document not found at {openspec_root}/specs/<subsystem_slug>/design.md.
        Please run $sdd-egm-draft-and-discuss <subsystem_slug> to author the technical design before compiling specifications.
        ```
5.  **Frontmatter Ingestion & Archetype Validation**:

    *   Parse `sdd_cut_archetype` from `design.md` Line-1 YAML frontmatter
        (accepting either a top `<!-- ... -->` comment block or a Line-1
        `--- ... ---` YAML fence starting within the first 20 lines), validating
        case-insensitively against `{module, container_service, infra}`.
    *   If the frontmatter block is unclosed (`<!--` or `---`), contains invalid
        YAML syntax, or evaluates to a non-dictionary structure, halt
        immediately with `MalformedFrontmatterError`.
    *   If tag is missing or frontmatter block is absent, default to `module`
        with `fallback_applied: true` and log an audit message.
    *   If explicit tag is provided but unmapped (e.g. `docker_app`), halt
        immediately with `InvalidArchetypeError`.

---

### Step 2: Compile Normative Specification

1. **Line-1 OpenSpec YAML Metadata Header Emission**:
    * Prepend the standard OpenSpec metadata comment block starting at Line 1 (`LineNumber = 1`) with zero leading whitespace:

        ```markdown
        <!--
        sdd_cut_archetype: <normalized_archetype>
        sdd_spec_id: SPEC-<subsystem_slug>
        sdd_level: COMPONENT
        sdd_implements: <inherited_from_design_or_architecture_brief.md>
        sdd_status: DRAFT
        -->
        ```
    * Explicitly include keys: `sdd_cut_archetype:`, `sdd_spec_id: SPEC-<subsystem_slug>`, `sdd_level: COMPONENT`, `sdd_implements`, and initial status `sdd_status: DRAFT`. Retain `sdd_status: DRAFT` upon clean critic audit; do NOT mutate status to `VERIFIED` during specification compilation.
2. **Specification Document Structure**:
    * Eliminate `## Overview`, `## Baseline Pre-Conditions`, `## Changelog`, and discursive narrative descriptions from `spec.md` (all background context, rationale, and non-goals remain solely in `design.md`). Do NOT author descriptive body paragraphs under `### [ ] REQ-XXXX`.
    * Restrict `{openspec_root}/specs/<subsystem_slug>/spec.md` to:
        1. Line-1 YAML frontmatter (`sdd_cut_archetype`, `sdd_spec_id`, `sdd_status: DRAFT`).
        2. Title heading: `# SPEC-<subsystem_slug>: <Title>`.
        3. Continuous `### [ ] REQ-XXXX: <Title>` checklist blocks translated from `design.md` Sections 1–4 containing ONLY:
        * `* **Target File:** [<path>](/<abs_path_to_repo>/<path>)` (inherited directly from `design.md` Section 4 Target Files Delta Table)
        * `* **Test Tier:** unit | eval | probe | linter` (mandatory prerequisite for `$sdd-egm-spec-apply`)
        * On `Test Tier: eval` requirements, two additional mandatory contract bullets immediately following `* **Test Tier:** eval`:
          - `* **Eval Harness:** [<tests/eval/eval_suite.py>](/<abs_path_to_repo>/<tests/eval/eval_suite.py>) (<Declared Runner / Tool Interception / Judge SDK>)`
          - `* **Grading Method:** Deterministic Tool-Call Check | LLM-as-a-Judge | Hybrid (Tool-Call Check + Judge)`
        * `* **CUJ:** <CUJ Title>`
        8.  At least one `#### Scenario: <Scenario Name>` with deterministic
            `* **GIVEN**`, `* **WHEN**`, and `* **THEN**` steps (or, on
            `Test Tier: unit` requirements only,
            `#### Scenario Outline: <Scenario Name>` paired with a non-empty
            `Examples:` Markdown table; `eval`, `probe`, and `linter`
            requirements MUST use discrete `#### Scenario:` blocks).
3. **Translate Architecture into RFC 2119 Requirements & Gherkin Scenarios**:
    *   **Specification Authority on Test Tiers**: The specification (`spec.md`)
        is the definitive, authoritative source determining whether each
        requirement is `unit`, `eval`, `probe`, or `linter` based on the
        intrinsic behavioral nature of the requirement. Do NOT suppress `eval`
        or `probe` classifications merely because `design.md` did not
        pre-allocate `tests/eval/` or `scratch/` files.
        *   **Test Tier Classification Rules**:
        *   Static structural properties (YAML frontmatter keys, configuration
            schemas, static AST/regex invariants, CLI helper invocations) MUST
            be classified as `unit` or `linter`.
        *   `unit`: Permanent offline hermetic unit tests under `tests/` (sealed
            in `.test_lock.json`) verifying deterministic executable code
            contracts, pure algorithms, functions, classes, path arithmetic,
            data structures, or static schema/YAML frontmatter parsing (via
            `yaml.safe_load`). When `design.md` marks existing files, functions,
            or configuration stores as `MODIFY`, include preservation scenarios
            verifying that surrounding content, trailing sections, or existing
            baseline behaviors remain intact. Parameterized pure input/output
            matrices MAY use `#### Scenario Outline: <Scenario Name>` with
            `<placeholder>` steps and a non-empty `Examples:` Markdown table
            (compiled into parameterized tests such as
            `@pytest.mark.parametrize` during Red phase).
        *   `linter`: Static analysis, syntax/link verification, and simple
            documentation updates (`ruff`, `mypy`, `eslint`, `hadolint`,
            `terraform fmt`, `sdd_egm_concordance_lint.py`, or prose/diagram
            edits in `docs/*.md` / `README.md` that require no test script);
            generates zero test files during Red phase.
        *   `probe`: One-off ephemeral scratch verification scripts under
            `scratch/probe_*.py` or `.tmp_probes/` (never enters `tests/`, never
            locked into `.test_lock.json`, and unlinked in Step 6 Finalization)
            used to verify that obsolete code, retired test functions
            (`Target File: tests/test_*.py`), or banned legacy symbols were
            removed, or that out-of-scope files were not
        *   `eval`: Behavioral LLM evaluation suites under `tests/eval/`
            verifying agent prompt definitions, persona constraints, autonomous
            tool decisioning, multi-turn reasoning, conversational interview
            pacing, human approval stage halts, natural language query parsing,
            dynamic routing recommendations, and runtime LLM workflow
            progression (e.g. executing the workflow steps in the project's
            agent prompt or skill files). Target files located under
            `tests/eval/` MUST declare `Test Tier: eval`.
            - **Grading Method Homogeneity & 5-Bullet Eval Contract Schema**: Each `Test Tier: eval` requirement block (`### [ ] REQ-XXXX`) MUST be homogeneous in its `* **Grading Method:**` (splitting distinct grading methods for the same SUT—such as one `Deterministic Tool-Call Check` and one `Hybrid (Tool-Call Check + Judge)`—into separate `REQ-XXXX` blocks). Every `Test Tier: eval` requirement MUST declare five metadata bullets above its `#### Scenario:` blocks:
            * `* **Target File:** [<sut_path>](/<abs_path_to_repo>/<sut_path>)`
            * `* **Test Tier:** eval`
            * `* **Eval Harness:** [<tests/eval/eval_suite.py>](/<abs_path_to_repo>/<tests/eval/eval_suite.py>) (<Declared Runner / Tool Interception / Judge SDK>)`
            * `* **Grading Method:** Deterministic Tool-Call Check | LLM-as-a-Judge | Hybrid (Tool-Call Check + Judge)`
            * `* **CUJ:** <CUJ Title>`
            - **1-by-1 Scenario Grading Criteria**: Each `#### Scenario:` (`GIVEN`/`WHEN`/`THEN`) inside an `eval` requirement defines the 1-by-1 behavioral test case, stating the required tool-call trajectory assertions and/or judge evaluation criteria and acceptance condition in its `* **THEN**` steps.
            - **Offline Test Run Isolation**: Eval suites MUST NOT run as part of the project's offline unit-test command; exclude them using the project's own test-runner configuration (for example, `norecursedirs` in a pytest project).
            - **Declared Execution**: Live runs use the eval command and model credentials recorded in `design.md` Section 4.3 (`Eval Runner & SDK Stack`), never a hardcoded CLI flag or provider-specific credential variable. Suites MUST also load without model calls (for example, by compiling or collecting them) so `$sdd-egm-spec-apply` can check them when live evaluation is skipped.
            - **SDK Leverage**: Evaluators should take advantage of official SDKs (`google-genai` / `@google/genai` or project-configured agent SDKs) rather than hand-crafting HTTP transport. (Antigravity SDK is project-specific to SDD-EGM rather than general guidance).
        *   **Strict Prohibition on Disguised `unit` Tests**:
        *   **NEVER `unit` for Agent Workflows (`MUST be eval`)**: Never assign
            `unit` to runtime LLM workflows, multi-turn dialogues, human
            approval gates, or dynamic agent routing (for example, the project's
            agent prompt or workflow files), and never disguise an LLM workflow
            as a `unit` test via `"GIVEN <skill_or_agent_file> on disk WHEN
            inspecting markdown instructions/rules THEN the orchestrator/agent
            SHALL infer/prompt/execute..."`. Unit tests on Markdown prompt files
            are restricted to YAML frontmatter/schema parsing
            (`yaml.safe_load`), never English prose scraping.
        *   **NEVER `unit` for Documentation Prose or Removal Checks**: Simple
            documentation edits require no test script (`linter`); one-off
            removal/deletion checks (`Target File: tests/test_*.py` or legacy
            cleanup) MUST use `probe` so `tests/` is never polluted with
            prose-scraping or sibling-test-importing unit tests.
        *   **Static Manifest Validation & Command Allowlist**: For
            `container_service` and `infra` archetypes, compile Gherkin
            scenarios specifying native static linting and syntax validation
            commands (`hadolint Dockerfile`, `dockerfile_lint`,
            `dockerfile_lint Dockerfile`, `terraform validate`, `tofu validate`)
            asserting exit code 0. Filter static commands against
            `ALLOWED_STATIC_COMMANDS` allowlist (`ALLOWED_STATIC_COMMANDS =
            {"hadolint Dockerfile", "dockerfile_lint", "dockerfile_lint
            Dockerfile", "terraform validate", "tofu validate"}`), halting
            immediately with `InvalidStaticValidationCommandError` if any
            un-allowlisted command or shell metacharacter is detected. Automated
            acceptance scenarios MUST strictly excise live `docker build`
            container daemon execution.
        *   **Module Operational Exemption**: For `module` archetypes with zero
            operational requirements in `design.md` Section 4, omit operational
            requirements entirely; do NOT generate narrative placeholder
            headings or sections (such as
            `## Operational & Deployment Requirements`). If `design.md` Section
            4 declares explicit in-process operational constraints (such as
            thread safety or memory limits), compile these strictly into
            discrete `REQ-XXXX` items.
        *   ☁️ **Operational Deployment Scenarios**: Subsystems targeting cloud
            infrastructure MUST specify explicit deployment scenarios.
        *   ❌ **Prohibition on Synthetic Fault-Injection & Latency Scenarios**:
            Do NOT author abstract in-memory fault-injection or static file
            latency scenarios.
        *   **Exhaustive Branch, Threshold & Fallback Determinism (No
            Disjunctive `"or"` Compression)**:
        *   Never collapse distinct failure conditions, mount/health states,
            circuit-breaker rejection thresholds, or execution runs (such as
            `abort` vs. `clean` runs in `finally` blocks) with disjunctive
            `"or"` clauses in `* **GIVEN**` or `* **THEN**`—enumerate every
            condition or run as a separate deterministic case (`(a)`, `(b)`,
            `(c)` or `Run 1`, `Run 2` or separate `#### Scenario:` blocks) with
            its exact exit code and output/log state, and include bounded
            in-threshold allow cases alongside circuit-breaker rejection
            thresholds.
        *   Preserve every primary, fallback, and error/unreadable lookup
            branch, cross-verification check, schema/enum/actor negative rule,
            and initial-load vs. update path from `design.md` (including any
            adapter named in a scenario title) explicitly in both `* **GIVEN**`
            and `* **THEN**`.
4. **Draft Persistence & Pre-Critic Concordance Linting**:
    * Write the compiled draft specification to `{openspec_root}/specs/<subsystem_slug>/spec.md` as a plain workspace file, retaining `sdd_status: DRAFT` in frontmatter.
    * Execute pre-critic structural concordance linting:

        ```bash
        python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/specs/<subsystem_slug>/spec.md"
        ```
    * If `sdd_egm_concordance_lint.py` exits non-zero, resolve all reported numbering, metadata, eval contract, scenario structure, or link errors in `{openspec_root}/specs/<subsystem_slug>/spec.md` and re-run the linter until it exits `0` before dispatching `sdd_egm_spec_critic`.

---

### Step 3: Automated Parity Audit (`sdd_egm_spec_critic`) & Closed-Loop Reconciliation

1. **Dispatch Spec Verifier Subagent**:
   * Launch `sdd_egm_spec_critic` via fresh-context `spawn_agent` (using a unique `task_name` such as `spec_critic_1` when `task_name` is exposed), prepending the `<plugin_root>/agents/sdd_egm_spec_critic.md` persona preamble and passing: `Audit {openspec_root}/specs/<subsystem_slug>/spec.md for parity with {openspec_root}/specs/<subsystem_slug>/design.md.`
2.  **Await Verification Report & Structured JSON Payload Extraction**:
    * Wait for `sdd_egm_spec_critic` via `wait_agent`, read its final reply, and close it via `close_agent` when exposed. Extract structured `CriticResponseReport` JSON payload containing `parity_verdict` (`"PASS"` or `"FAIL"`) and `defects`.
    *   If response payload cannot be extracted or deserialized as JSON, retry once by launching a fresh `sdd_egm_spec_critic` via `spawn_agent` (with a new `task_name` when exposed, prepending the `<plugin_root>/agents/sdd_egm_spec_critic.md` persona preamble) with the prompt: `Audit {openspec_root}/specs/<subsystem_slug>/spec.md for parity with {openspec_root}/specs/<subsystem_slug>/design.md and emit ONLY a valid CriticResponseReport JSON code block.`, then wait via `wait_agent` and close it via `close_agent` when exposed.
    * If parsing fails on the second attempt, halt deterministically with `CriticResponseParseError`.
3. **Closed-Loop Discrepancy Reconciliation**:
    * If `sdd_egm_spec_critic` reports parity discrepancies, missing requirements, numbering gaps, or non-RFC 2119 keywords:
        * Execute a closed-loop reconciliation cycle (capped at a maximum of 5 iterations).
        * Update `{openspec_root}/specs/<subsystem_slug>/spec.md` on disk to resolve defects and align with `design.md`.
        * Renumber requirements to maintain sequential, gapless `REQ-XXXX` continuity and re-run `python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/specs/<subsystem_slug>/spec.md"` asserting exit code `0`.
        *   Launch a fresh `sdd_egm_spec_critic` via `spawn_agent` (with a unique `task_name` per iteration when exposed, prepending `<plugin_root>/agents/sdd_egm_spec_critic.md`) for verification, wait via `wait_agent`, and close it via `close_agent` when exposed.
4. **Final Clean Pass**:
   * Upon clean audit (`parity_verdict == "PASS"`) and clean concordance lint (`exit code 0`), retain `{openspec_root}/specs/<subsystem_slug>/spec.md` on disk with `sdd_status: DRAFT`.

---

### Step 4: Persistence & Downstream Handoff

1. **Present Completion Summary & Downstream Handoff**:
    * Present a concise completion summary in chat with a link to `{openspec_root}/specs/<subsystem_slug>/spec.md`.
    * Instruct the user to proceed to the test-driven implementation phase via:

        ```markdown
        `$sdd-egm-spec-apply <subsystem_slug>`
        ```
