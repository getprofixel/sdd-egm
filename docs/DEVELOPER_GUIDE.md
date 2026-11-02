# SDD-EGM Developer's Guide: System Architecture & Practical Walkthrough

Welcome to the **Elephant-Goldfish Memory Core / Spec-Driven Development (SDD-EGM)** Developer's Guide. This document explains how the SDD-EGM workflow engine operates across its **6 core lifecycle skills** (plus 2 ambient commands) and **36 subagents**, the primary problem each skill solves, what actually happens on your screen during execution, and how software moves from a raw concept to verified production code.

To maintain continuous engineering context, every skill in this guide is demonstrated using **one cohesive, easy-to-understand feature case study**: **Building a URL Shortener Service (`url_shortener`)**.

---

## 🎯 The Core Principle: Elephant-Goldfish Memory Partitioning & Two-Tier Model Attribution

SDD-EGM is a structured engineering toolkit designed to help AI agents write better, more robust code across complex, multi-step workflows—preserving architectural constraints, preventing context drift in long sessions, and safeguarding test suite integrity during implementation.

To achieve this, SDD-EGM decouples agent cognition into two complementary memory archetypes—**Elephants** and **Goldfish**—and optimizes inference across two model tiers:

* 🐘 **The Elephant (Long-Horizon Memory & Orchestration)**: Like an elephant that never forgets, the root orchestrator and its persistent on-disk artifacts (`concepts_brief.md`, `design.md`, `spec.md`) carry long-term architectural memory across the entire project lifecycle. Rather than relying on fragile chat history, the Elephant anchors decisions, trade-offs, and requirements on disk as single sources of truth, stepping through **6 user-facing lifecycle skills**: `/sdd-egm-brainstorm`, `/sdd-egm-concept-review`, `/sdd-egm-draft-and-discuss`, `/sdd-egm-review`, `/sdd-egm-spec`, and `/sdd-egm-spec-apply`.
* 🐟 **The Goldfish (Stateless, Zero-History Micro-Auditors)**: Like a goldfish with a fresh short-term memory, each Goldfish subagent is spawned in a clean, isolated context window with zero prior conversation history. Because a Goldfish has no memory of the compromises or rationalizations made during drafting, it evaluates artifacts with cold, independent objectivity and zero context pollution across **27 Goldfish** read-only micro-auditors (`10` brainstorm lenses + `8` review lenses + `9` code/test auditors).
* ⚙️ **Synthesizers, Remediators, Implementers & Spec Critic (Orchestrator Context-Window Shields)**: To protect the main orchestrator's context window from raw multi-agent critique dumps and heavy file-editing churn, SDD-EGM delegates swarm coordination and document mutation to dedicated worker subagents: **4 synthesizers** (`sdd_egm_synthesizer_brainstorm`, `sdd_egm_synthesizer_review`, `sdd_egm_synthesizer_test_audit`, `sdd_egm_synthesizer_code_critic`) fan out the Goldfish waves and condense raw findings into structured reports on disk; **2 remediators** (`sdd_egm_remediator_concept`, `sdd_egm_remediator_design`) apply accepted triage edits directly to markdown artifacts; and **2 implementers** (`sdd_egm_red_implementer`, `sdd_egm_green_implementer`) plus **1 spec critic** (`sdd_egm_spec_critic`) handle test/code authoring and specification parity—totaling **36 specialized background subagents**.
* ⚡ **Two-Tier Model Attribution**: To balance deep architectural reasoning with high-speed parallel execution, the 36 subagents are split across two model tiers:
  * **18 `model: inherit` (frontier reasoning tier)**: Assigned to the 4 wave synthesizers (`sdd_egm_synthesizer_brainstorm`, `sdd_egm_synthesizer_review`, `sdd_egm_synthesizer_test_audit`, `sdd_egm_synthesizer_code_critic`), the 2 implementers (`sdd_egm_red_implementer`, `sdd_egm_green_implementer`), and 12 critical child critics (`sdd_egm_code_auditor_test_rigor`, `sdd_egm_code_auditor_test_provenance`, `sdd_egm_code_auditor_eval_rigor`, `sdd_egm_code_auditor_authenticity`, `sdd_egm_code_auditor_security`, `sdd_egm_code_auditor_agentic_security`, `sdd_egm_gr_zoom_out`, `sdd_egm_gr_boundary`, `sdd_egm_gr_hostile_critic`, `sdd_egm_gr_implementation_readiness`, `sdd_egm_gb_algorithm`, `sdd_egm_gb_subsystem_dag`).
  * **18 `model: flash` (Flash 3.8 high-throughput tier)**: Assigned to 15 focused Goldfish lenses, 1 spec critic (`sdd_egm_spec_critic`), and 2 document remediators (`sdd_egm_remediator_concept`, `sdd_egm_remediator_design`).

---

## 🔄 The 6-Step Spec-Driven Development Lifecycle

```text
[Rough Idea for a New System]
         |
         v
Step 1: /sdd-egm-brainstorm ─────────────► concepts_brief.md (DRAFT)
         |
         v
Step 2: /sdd-egm-concept-review ─────────► concepts_brief.md (HARDENED)
         |
         v (Iterate per Cut)
Step 3: /sdd-egm-draft-and-discuss ──────► design.md
         |
         v
Step 4: /sdd-egm-review ─────────────────► goldfish_review_report.md
         |
         v
Step 5: /sdd-egm-spec ───────────────────► spec.md
         |
         v
Step 6: /sdd-egm-spec-apply ─────────────► Verified Tests & Implementation
         |
         v
[Verified Production Implementation]

[Ambient Commands]
/sdd-egm-audit [target_path] ───────────► Test & Code Audit Reports (artifact folder)
/sdd-egm-guide [query] ──────────────────► Ambient Navigator & Project Status
```

---

## 🛠️ Step-by-Step Skill Deep Dive (`url_shortener` Case Study)

---

### Step 1: `/sdd-egm-brainstorm` — 3-Stage Interactive Concept Drafting

#### What Problem It Solves
When given a rough idea for a new system, AI models tend to produce agreeable summaries that skip hard engineering realities. They mix cloud infrastructure into application code, ignore failure domains, and attempt to build everything as one giant, tangled block of code. `/sdd-egm-brainstorm` guides a 3-stage interactive concept drafting flow to anchor problem scope, delivery archetype, and an acyclic subsystem cut DAG in `docs/openspec/concepts_brief.md` (`sdd_status: DRAFT`).

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-brainstorm "I am looking to build a link shortener service that encodes integer IDs into 6-character short codes, redirects visitors, and records click counts in cloud storage"
   ```

2. **Turn 1 (Probing Delivery Model)**:
   After checking for an existing brief or draft, the agent asks one focused question per turn, each with a recommended answer, to anchor the system's operational boundaries:
   > *"How do you plan to run this—as a local library/CLI tool, a container you deploy yourself, or a hosted cloud web service? Since click counts go to cloud storage, I'd suggest a hosted cloud service—confirm or pick another."*

3. **You Respond**:
   > *"A hosted web service on AWS, using Postgres to store the links and Redis to keep redirects fast."*

4. **Turn 2 (Probing Scope Boundaries & Non-Goals)**:
   The agent follows up with a single question to lock down scope before drafting:
   > *"Should click counts be updated synchronously before redirecting the user, or recorded asynchronously in the background so redirects never wait on database writes?"*

5. **You Respond**:
   > *"Asynchronously in the background—redirect speed is the top priority, and we don't need user accounts or custom vanity URLs for v1."*

6. **3-Stage Interactive Concept Drafting into `docs/openspec/concepts_brief.md`**. Each stage ends with an approval gate, and the agent does not move on until you approve:
   * **Stage 1 (Intent & Archetype)**: Captures the problem, goals, non-goals, and hard constraints, and confirms the delivery archetype. Drafts the frontmatter, Section 1, and Section 2.
   * **Stage 2 (Architecture & Candidate Cuts)**: Proposes independently testable cuts (you decide how many), each with a cut archetype (`in_memory_library`, `packaged_service`, `declarative_infra`) and its dependencies, declared in build order (`url_encoder` $\rightarrow$ `redirect_api` $\rightarrow$ `database_infra`). Drafts Section 3 (Mermaid DAG) and Section 5.
   * **Stage 3 (Invariants & Synthesis)**: Proposes cross-cut invariants (`CINV-1`, ...) from your constraints for you to accept, edit, or drop, links each one to the cuts it applies to, then presents the full brief. On approval, writes `docs/openspec/concepts_brief.md` with frontmatter `sdd_status: DRAFT` and checks it with `scripts/sdd_egm_concordance_lint.py`. Section 4 stays empty for `/sdd-egm-concept-review`.

#### Output Deliverable Generated
* `docs/openspec/concepts_brief.md` (`sdd_status: DRAFT`): The initial project concept brief and topological subsystem cut DAG ready for adversarial swarm hardening in Step 2.

---

### Step 2: `/sdd-egm-concept-review` — 10-Lens Goldfish Swarm & Concept Hardening

#### What Problem It Solves
Before committing engineering time to detailed subsystem designs, `/sdd-egm-concept-review` stress-tests `docs/openspec/concepts_brief.md` across a **10-lens Goldfish review swarm** orchestrated by `sdd_egm_synthesizer_brainstorm`:

* **YAGNI & Anti-Overengineering (`sdd_egm_gb_yagni`, `model: flash`)**: Strips out speculative scope creep, premature abstraction layers, plugin frameworks with only a single implementation, and features that were never requested in the user's core mission.
* **State-of-the-Art & Algorithms (`sdd_egm_gb_algorithm`, `model: inherit`)**: Evaluates data structures, time/space complexity bounds, collision probabilities, concurrency primitives, and adherence to established RFCs and industry standards instead of fragile homegrown algorithms.
* **Subsystem Graph (`sdd_egm_gb_subsystem_dag`, `model: inherit`)**: Enforces **Single-SUT Purity** (ensuring pure in-memory libraries, network services, and declarative cloud infrastructure are never mixed in the same cut) and verifies that the Section 5 cut roadmap forms a strictly acyclic dependency graph (DAG) with clean execution order.
* **Resource Budgets (`sdd_egm_gb_economics`, `model: flash`)**: Audits compute, memory, network bandwidth, storage growth, and LLM token/API cost scaling—catching unbounded in-memory caches, N+1 query patterns, or unthrottled fan-out calls before they are designed.
* **Evolution & Rollout (`sdd_egm_gb_migration`, `model: flash`)**: Evaluates schema evolution, wire-protocol backward compatibility, state migration paths, and whether a bad deployment can be rolled back cleanly without data loss or downtime.
* **Resilience & SRE (`sdd_egm_gb_sre`, `model: flash`)**: Stress-tests cross-cut failure domains, downstream dependency outages, timeout/backpressure behavior, cache stampedes, and graceful shutdown (`SIGTERM` draining for services; deterministic exit codes for libraries/CLIs).
* **Packaging & Portability (`sdd_egm_gb_packaging`, `model: flash`)**: Audits build hermeticity, third-party dependency bloat, OS/runtime portability, and container image hygiene so cuts remain reproducible across developer machines and CI environments.
* **Security & Attack Surface (`sdd_egm_gb_security`, `model: flash`)**: Probes trust boundaries, authentication/authorization gaps, untrusted input parsing (such as open-redirect URL schemes, path traversal, or SSRF), secret handling, and deserialization hazards.
* **Infrastructure Topology (`sdd_egm_gb_infrastructure`, `model: flash`)**: Verifies cloud topology boundaries, IAM least-privilege separation, network ingress/egress isolation, and clean decoupling between application code and declarative infrastructure-as-code (`declarative_infra`) cuts.
* **Agentic & Prompt Safety (`sdd_egm_gb_agentic_safety`, `model: flash`)**: Audits AI/agentic workflows for indirect prompt injection surfaces, overly permissive subagent tool grants, context-window saturation risks, and missing loop-termination or circuit-breaker bounds.

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-concept-review
   ```

2. **10-Lens Swarm Execution & 4-Table Report Synthesis**:
   `sdd_egm_synthesizer_brainstorm` dispatches all 10 Goldfish lenses in parallel and compiles `docs/openspec/goldfish_brainstorm_report.md` into four tables:

   * **Table 1 — Macro Architecture Findings** *(cross-cutting hazards to resolve in `concepts_brief.md`)*:

     | ID | Severity | Lens | Hazard Summary | Proposed Safeguard |
     | :--- | :--- | :--- | :--- | :--- |
     | `RSK-001` | 🔴 Blocker | Security | Unvalidated redirect URLs in `redirect_api` allow `javascript:`/`data:` URI phishing. | Enforce `http`/`https` scheme allowlisting and RFC 3986 host validation at API ingress. |
     | `RSK-002` | 🟡 Major | SRE, Economics | Unbounded in-memory click queue will exhaust RAM if Postgres writes stall. | Bound channel capacity (10,000 events) with a non-blocking drop-oldest policy. |

   * **Table 2 — Candidate Cut Deferrals** *(implementation hazards routed to a specific cut's `design.md`)*:

     | ID | Severity | Lens | Target Cut & Hazard Summary | Proposed Safeguard |
     | :--- | :--- | :--- | :--- | :--- |
     | `RSK-003` | 🟡 Major | Algorithm | `[DEFERRED_TO_CUT: url_encoder]` IDs exceeding $62^6 - 1$ overflow the 6-char width. | Guard `0 <= id < 62^6` in `url_encoder` and raise a typed `ValueError` on overflow. |

   * **Table 3 — Relitigation Findings** *(populated on re-audit turns if a lens challenges an already-locked Section 4 decision)*:

     | ID | Severity | Lens | Locked Invariant Challenged | Proposed Override |
     | :--- | :--- | :--- | :--- | :--- |
     | — | — | — | *None on Iteration 1 baseline.* | — |

   * **Table 4 — Minor Formatting & Mechanical Quality** *(structural or metadata nits in `concepts_brief.md`)*:

     | ID | Severity | Lens | Mechanical Finding | Proposed Fix |
     | :--- | :--- | :--- | :--- | :--- |
     | `RSK-004` | 🟢 Nit | Subsystem DAG | `database_infra` cut in Section 5 omits its `sdd_cut_archetype` tag. | Add `sdd_cut_archetype: declarative_infra` to `database_infra`. |

3. **Chat-Native Executive Triage**:
   The orchestrator presents the triage options in chat (`Upfront Batching`, `Focused Walkthrough`, or `Detailed Walkthrough`). As you accept or modify safeguards (e.g., `RSK-001`: enforcing `http`/`https` scheme validation to prevent open-redirect phishing), decisions are captured directly in the chat-native triage table.

4. **Automated Concept Remediation & Concordance Linting**:
   * Dispatches `sdd_egm_remediator_concept` to apply your accepted safeguards across `docs/openspec/concepts_brief.md` and cascade any boundary updates across the cut DAG. Because `concepts_brief.md` must be read numerous times to locate and edit the exact target sections during remediation, isolating this work in a separate subagent session avoids polluting the main conversation's context window with repeated reads of essentially the same document.
   * Executes `scripts/sdd_egm_concordance_lint.py` to deterministically verify relative links, Section 5 cut headings, and `DEFERRED_TO_CUT` slug concordance, then promotes `docs/openspec/concepts_brief.md` frontmatter to `sdd_status: HARDENED`.

#### Output Deliverables Generated
* `docs/openspec/goldfish_brainstorm_report.md`: Synthesized 10-lens review report structured into 4 tables per review iteration.
* `docs/openspec/concepts_brief.md` (`sdd_status: HARDENED`): Concordance-verified concept roadmap.

---

### Step 3: `/sdd-egm-draft-and-discuss` — Consolidated Socratic Discovery & 3-Stage Design Drafting

#### What Problem It Solves
Consolidates 1-question-at-a-time Socratic requirement discovery and 3-stage structured technical design drafting into a single seamless workflow. Supports three entry modes:
* **Mode A (Roadmap Mode)**: `/sdd-egm-draft-and-discuss url_encoder` — pulls cut boundaries and assigned `RSK-XXX` safeguards from `docs/openspec/concepts_brief.md`.
* **Mode B (Ad-Hoc Cut Mode)**: `/sdd-egm-draft-and-discuss <new_cut>` — appends or drafts an emergent subsystem cut alongside an existing brief.
* **Mode C (Standalone Zero-Brief Mode)**: `/sdd-egm-draft-and-discuss "Build a Base62 URL encoder library"` — bypasses `/sdd-egm-brainstorm` and `/sdd-egm-concept-review` entirely for self-contained features when no `concepts_brief.md` exists.

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-draft-and-discuss url_encoder
   ```

2. **Phase 1: 1-Question-per-Turn Socratic Discovery**:
   The agent inspects `concepts_brief.md` (or your standalone intent) and asks one focused question at a time to resolve technical ambiguities (alphabet ordering `[0-9a-zA-Z]`, 6-character zero-padding, and custom exceptions `InvalidIDError` and `InvalidCodeError`).

3. **Phase 2: 3-Stage Interactive `.design_draft.md` Authoring & Promotion to `design.md`**:
   Enforcing the **Live Disk Merge Invariant** (re-reading `.design_draft.md` before each stage to preserve manual IDE edits):
   * **Stage 1 (Overview, Measurable Goals & CUJ Matrix)**: Authors Section 1 into `docs/openspec/specs/url_encoder/.design_draft.md` and pauses at the human promotion gate.
   * **Stage 2 (Technical Architecture, Signatures & Invariants)**: Authors Section 2 (`encode_id`, `decode_code`, and invariants `INV-1`..`INV-3`) and Section 3 (Scope Boundaries & Non-Goals) into `.design_draft.md`.
   * **Stage 3 (Implementation Delta, Coverage Table & Promotion)**: Authors Section 4 (Target Files Delta Table, Requirement & Invariant Coverage Table, and Hermetic Verification Plan) and promotes `.design_draft.md` to `docs/openspec/specs/url_encoder/design.md`.

#### Output Deliverable Generated
* `docs/openspec/specs/url_encoder/design.md`: The authoritative technical design contract.

---

### Step 4: `/sdd-egm-review` — 8-Goldfish Adversarial Review Swarm

#### What Problem It Solves
`/sdd-egm-review` stress-tests `design.md` across an **8-Goldfish adversarial review swarm** before any specifications or code are compiled. It also supports **Arbitrary Plan Mode** (`/sdd-egm-review <path/to/plan.md>`), allowing you to run the 8-Goldfish review swarm and `sdd_egm_remediator_design` against any standalone markdown RFC or design document outside `docs/openspec/`.

`sdd_egm_synthesizer_review` dispatches **8 specialized review lenses** in parallel:
* **Macro Feasibility & Anti-Overengineering (`sdd_egm_gr_zoom_out`, `model: inherit`)**: Audits problem alignment, radical simplicity, YAGNI, current platform versions, and newer platform features that supersede or simplify the design.
* **Naive Reader & Comprehension (`sdd_egm_gr_comprehension`, `model: flash`)**: Evaluates self-containment, API usability, and naming clarity.
* **Subsystem Boundary, Encapsulation & Trust (`sdd_egm_gr_boundary`, `model: inherit`)**: Enforces Single-SUT Purity and upstream alignment with `concepts_brief.md`, and checks every trust boundary for input validation, authorization, secret handling, and agent safety (tool scoping, loop limits, parameterized command execution, untrusted data and cross-agent state isolation, deterministic approval gates, and prompt-to-script alignment).
* **Adversarial Architecture Critic (`sdd_egm_gr_hostile_critic`, `model: inherit`)**: Stress-tests worst-case inputs, SPOFs, concurrency hazards, and unhandled edge cases.
* **Structural Conciseness & Anti-Bloat (`sdd_egm_gr_conciseness`, `model: flash`)**: Audits document density, eliminating repetitive boilerplate, redundant tables, and inline implementation dumps in `design.md`.
* **Physical Codebase Grounding (`sdd_egm_gr_codebase_details`, `model: flash`)**: Searches the repository to verify that target file paths, imports, and AST signatures genuinely exist.
* **Zero-Decision Implementation Readiness (`sdd_egm_gr_implementation_readiness`, `model: inherit`)**: Verifies that every file mutation and 1:1 test coverage mapping is unambiguous.
* **Operational Architecture (`sdd_egm_gr_operability`, `model: flash`)**: Audits packaging hygiene, IaC declarations, graceful shutdown, and exception hierarchy clarity.

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-review url_encoder
   ```
   *(Or in Arbitrary Plan Mode: `/sdd-egm-review docs/rfcs/custom_plan.md`.)*

2. **Parallel 8-Goldfish Swarm & Report Synthesis**:
   `sdd_egm_synthesizer_review` dispatches all 8 review lenses in parallel and writes `docs/openspec/specs/url_encoder/goldfish_review_report.md`, structured into 4 tables per review iteration (`Table 1: Macro Architecture Findings`, `Table 2: Implementation Deferrals`, `Table 3: Relitigation Findings`, and `Table 4: Minor Formatting & Mechanical Quality`).

3. **Chat-Native Triage & Automated Design Remediation**:
   * You select your triage path (`Upfront Batching`, `Focused Walkthrough`, or `Detailed Walkthrough`) and resolve findings (e.g., `REV-001`: raising `InvalidCodeError` on empty or non-Base62 strings).
   * The orchestrator dispatches `sdd_egm_remediator_design` to apply accepted safeguards into `docs/openspec/specs/url_encoder/design.md` and runs `scripts/sdd_egm_concordance_lint.py` to verify relative link integrity.

#### Output Deliverables Generated
* `docs/openspec/specs/url_encoder/goldfish_review_report.md`: 8-Goldfish review audit report structured into 4 tables per iteration.
* `docs/openspec/specs/url_encoder/design.md`: Hardened technical design contract.

---

### Step 5: `/sdd-egm-spec` — Normative Specification & Gherkin Compiler

#### What Problem It Solves
Translates design prose from `design.md` into a lean, machine-verifiable specification (`spec.md`) composed of RFC 2119 requirements (`REQ-XXXX` using `SHALL`, `MUST`, `MUST NOT`) and deterministic Gherkin acceptance scenarios (`GIVEN` / `WHEN` / `THEN`) grounded against physical target files.

Crucially, `/sdd-egm-spec` is the authoritative classifier for **SDD-EGM's 4-Tier Testing Methodology**. Every `REQ-XXXX` block is assigned a mandatory `* **Test Tier:**` (`unit | eval | probe | linter`) based on the intrinsic nature of the requirement so that `tests/` only contains high-signal, maintainable tests:
* **`unit` (Permanent Hermetic Unit Tests in `tests/`)**: Reserved strictly for deterministic code contracts, pure algorithms, functions, classes, data structures, YAML frontmatter schemas, and canonical inventory invariants. Sealed in `.test_lock.json` during `/sdd-egm-spec-apply`. Never used to scrape English prompt prose or simulate LLM workflows.
* **`eval` (Behavioral LLM Evaluations in `tests/eval/`)**: Used for agent prompt instructions, multi-turn conversational pacing, human promotion gates, and autonomous tool-calling decisions that require an executing LLM. Isolated from offline `pytest` runs, supporting both fast offline `--dry-run` harness validation and `--live` LLM-judge grading.
* **`probe` (Ephemeral Scratch Verification Scripts in `scratch/probe_*.py`)**: Used for one-off narrative documentation walkthroughs, ASCII diagrams, test-suite retirement checks, and git scope-boundary non-goals. Executed during `/sdd-egm-spec-apply` and unlinked in Step 6 finalization so `tests/` is never polluted with brittle prose-scraping or sibling-importing meta-tests.
* **`linter` (Deterministic Static Analysis & Formatting)**: Used for syntax, type-safety, and style invariants (`ruff`, `mypy`, `eslint`, `hadolint`, `terraform fmt`) verified during Step 4a static linting without generating extra test files.

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-spec url_encoder
   ```

2. **Normative RFC 2119, Test-Tier & Gherkin Compilation**:
   Compiles `docs/openspec/specs/url_encoder/spec.md` with structured `REQ-XXXX` blocks, explicit `* **Test Tier:**` assignments, and Gherkin scenarios for `src/encoder.py` and `tests/test_encoder.py`, then executes `scripts/sdd_egm_concordance_lint.py --target docs/openspec/specs/url_encoder/spec.md` to verify gapless sequential numbering, metadata bullets, and scenario structure before critic dispatch.

3. **Closed-Loop `sdd_egm_spec_critic` (`model: flash`) Parity Verification**:
   Dispatches `sdd_egm_spec_critic` (`model: flash`) to audit `spec.md` against `design.md` for 100% goal and invariant coverage (`G-1`..`G-3`, `INV-1`..`INV-3`), valid test-tier classification (rejecting disguised prompt-scraping unit tests), and strict RFC 2119 compliance before marking `spec.md` ready for implementation.

#### Output Deliverable Generated
* `docs/openspec/specs/url_encoder/spec.md`: Normative requirements, test-tier assignments, and Gherkin specification verified by `sdd_egm_concordance_lint.py` and `sdd_egm_spec_critic`.

---

### Step 6: `/sdd-egm-spec-apply` — 6-Step Red-Green TDD Engine & Dual Critic Swarms

#### What Problem It Solves
Executes a **6-step hermetic Red-Green TDD lifecycle** that detects and reverses test tampering by AI implementers with a SHA-256 test lock (`scripts/sdd_egm_test_lock.py`), reuses implementer workers statefully via `send_message`, enforces deterministic static linting (`ruff`, `mypy`, `eslint`, `cargo clippy`), and audits both test rigor (Gate 1) and production code quality (Gate 2).

#### What Happens On Your Screen

1. **You Run the Command**:
   ```bash
   /sdd-egm-spec-apply url_encoder
   ```

2. **6-Step Red-Green TDD Execution**:
   * **Step 1 (Pre-Flight & Test Unlock)**: Validates `spec.md` and runs `python3 scripts/sdd_egm_test_lock.py unlock` to open the test tree for Red-phase test authoring.
   * **Step 2 (Red Phase — Failing Test Compilation)**: Spawns `sdd_egm_red_implementer` to author unit tests (`tests/test_encoder.py`) from the Gherkin scenarios in `spec.md` and verifies a True Red failure state via the project test runner (`pytest`).
   * **Step 3 (Gate 1 Test Audit Swarm & SHA-256 Test Lock)**:
     * Dispatches `sdd_egm_synthesizer_test_audit`, which orchestrates the 3 Gate 1 test auditors in parallel to verify that compiled tests match their declared `spec.md` test tiers and exercise real production code:
       * `sdd_egm_code_auditor_test_provenance` (`model: inherit`) — enforces **4-Tier Perimeter Separation** and **SUT Call-Graph Grounding**, verifying that `tests/` directly calls `TargetProductionFiles` (banning sibling-test imports and prompt-scraping theater) and flagging any disposable `probe` or probabilistic LLM `eval` misrouted into `tests/`.
       * `sdd_egm_code_auditor_test_rigor` (`model: inherit`) — conducts sabotage/mutation analysis to catch vacuous assertions, circular mocks, missing negative fault checks (`pytest.raises`), raw text-scraping of declarative configs that belong in the `linter` tier, and mocks of removed or deprecated external APIs.
       * `sdd_egm_code_auditor_eval_rigor` (`model: inherit`) — audits `eval`-tier suites in `tests/eval/` against their declared `* **Eval Harness:**` and `* **Grading Method:**` (tool-call trajectory checks and/or LLM judge rubrics), verifies negative/adversarial guardrail coverage, and checks that eval and judge models are current (pruned upstream when no `tests/eval/` files are touched).
     * If Gate 1 identifies test defects, the orchestrator resumes the existing `sdd_egm_red_implementer` statefully via `send_message` to repair the tests.
     * Once Gate 1 passes, executes `python3 scripts/sdd_egm_test_lock.py snapshot` to record SHA-256 hashes of all test files in `.test_lock.json` and copy the files to `.test_lock.json.backup/` (no git required).
   * **Step 4 (Green Phase — Production Implementation, Static Linter Gate & Lock Verification)**:
     * Spawns `sdd_egm_green_implementer` to author production code (`src/encoder.py`) until the unit test suite and configured static linters pass 100% green.
     * Runs `python3 scripts/sdd_egm_test_lock.py verify` after every Green turn—any unauthorized change to `tests/` is detected, the locked files are restored from the backup copy, and the tampered copies are kept in `.test_lock_quarantine/`.
   * **Step 5 (Gate 2 Code Critic Swarm)**:
     * Dispatches `sdd_egm_synthesizer_code_critic`, which orchestrates the 6 Gate 2 code critics in parallel:
       * `sdd_egm_code_auditor_authenticity` (`model: inherit`) — detects hardcoded stubs, fake returns, and mock traps
       * `sdd_egm_code_auditor_contract_readability` (`model: flash`) — audits interface contracts, docstrings, and maintainability
       * `sdd_egm_code_auditor_security` (`model: inherit`) — audits injection vectors, path traversal, credential hygiene, and end-of-life or vulnerable dependency versions
       * `sdd_egm_code_auditor_agentic_security` (`model: inherit`) — audits skill definitions, agent manifests, prompt command templates, and companion scripts for in-context command/SQL injection, indirect prompt injection, cross-agent state poisoning, self-policing guardrails, and prompt-to-script drift
       * `sdd_egm_code_auditor_runtime_resilience` (`model: flash`) — audits bounded timeouts, resource cleanup, and exception handling
       * `sdd_egm_code_auditor_prompt_governance` (`model: flash`) — audits prompts and agent configs for static PII/credential leaks, unused tools, goal scope, token waste, and outdated model or AI API versions
     * If Gate 2 flags production defects, `sdd_egm_green_implementer` is resumed statefully via `send_message` to remediate them while `scripts/sdd_egm_test_lock.py verify` guards `tests/`.
   * **Step 6 (Unlock, Requirement Check-Off & Reporting)**: Runs `python3 scripts/sdd_egm_test_lock.py unlock` to remove the temporary `.test_lock.json` and its backup (and unlinks any `scratch/probe_*.py` scripts), marks all satisfied requirements `[x]` in `spec.md`, and emits `docs/openspec/specs/url_encoder/spec_apply_report.md`.

#### Output Deliverables Generated
* `src/encoder.py` & `tests/test_encoder.py`: Verified production code and Gate 1-audited unit test suite.
* `docs/openspec/specs/url_encoder/test_audit_report.md`, `code_critic_report.md`, and `spec_apply_report.md`.

---

## 🧭 Ambient Commands

### `/sdd-egm-audit` — Standalone Codebase & Pre-Commit Diff Auditor

#### What Problem It Solves
Allows developers to run the Gate 1 Test Audit Swarm (`sdd_egm_synthesizer_test_audit`) and Gate 2 Code Critic Swarm (`sdd_egm_synthesizer_code_critic`) on demand against any repository directory or uncommitted changes (git or Mercurial)—even outside an active OpenSpec cut.

#### What Happens On Your Screen

```bash
# Audit uncommitted changes before committing
/sdd-egm-audit --diff

# Audit a specific directory or scope ({all,tests,code})
/sdd-egm-audit src/ --scope code
```

* Discovers and partitions candidate test and production files across the target path (or uncommitted `--diff` changes) and sequentially dispatches the requested Gate 1 (`sdd_egm_synthesizer_test_audit`) and/or Gate 2 (`sdd_egm_synthesizer_code_critic`) auditor swarms.
* Writes `sdd_egm_test_audit_report.md` and `sdd_egm_code_critic_report.md` to the conversation's artifact folder (nothing is written into the audited repo) and presents a unified executive triage dashboard in chat.

---

### `/sdd-egm-guide` — 4-Mode Ambient Navigator & Project Status Router

#### What Problem It Solves
Provides a read-only, 4-mode ambient navigator that inspects your workspace and routes you to the exact next command:
1. **Mode 1 (Dynamic Project Status & Milestone Router)**: Scans `docs/openspec/` and renders a live cut progress table routing incomplete cuts to `/sdd-egm-draft-and-discuss <cut>`, `/sdd-egm-review <cut>`, `/sdd-egm-spec <cut>`, or `/sdd-egm-spec-apply <cut>`.
2. **Mode 2 (Conceptual SDD Tutor)**: Answers architectural questions about Elephant-Goldfish memory partitioning, cut archetypes, and swarm gates.
3. **Mode 3 (Command Cheatsheet Lookup)**: Renders fast syntax references from `docs/cheatsheet.md`.
4. **Mode 4 (Workspace & Documentation Health Audit)**: Verifies frontmatter status progression and artifact concordance across `docs/openspec/`.

```text
/sdd-egm-guide
```

| Subsystem Cut | Archetype | Design | Review | Spec | Applied | Next Slash Command |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `url_encoder` | `in_memory_library` | `[DONE]` | `[DONE]` | `[DONE]` | `[DONE]` | Complete |
| `redirect_api` | `packaged_service` | `[TODO]` | `[TODO]` | `[TODO]` | `[TODO]` | `/sdd-egm-draft-and-discuss redirect_api` |
| `database_infra` | `declarative_infra` | `[TODO]` | `[TODO]` | `[TODO]` | `[TODO]` | Blocked (waiting on: `redirect_api`) |

---

## 🧪 Plugin Self-Test & Contributor Verification

If you are modifying the SDD-EGM plugin itself, the repository includes two verification layers:

### 1. Offline Hermetic Unit Tests (`tests/`)
Validates the runtime CLI utilities (`scripts/sdd_egm_concordance_lint.py`, `scripts/sdd_egm_test_lock.py`) with zero external dependencies:

```bash
# Run unit tests via pytest (excludes tests/eval via norecursedirs)
pytest tests/
```

### 2. Behavioral LLM Evaluation Suites (`tests/eval/`)
Validates multi-turn agent workflows, `PipelineToolRecorder` traces, and LLM judge rubrics across evaluation harnesses (isolated from offline `pytest` runs via `norecursedirs`):

```bash
# Fast offline dry-run validation of eval harnesses, tool recorders, and judge rubrics
for f in tests/eval/eval_*.py; do python3 "$f" --dry-run; done

# Live LLM evaluation mode (requires GEMINI_API_KEY)
GEMINI_API_KEY="<your_key>" python3 tests/eval/eval_standalone_entrypoints.py --live
```
