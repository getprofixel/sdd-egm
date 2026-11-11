# SDD-EGM Developer's Guide: Skill-by-Skill Walkthrough & Reviewer Reference

Welcome to the **Elephant-Goldfish Spec-Driven Development (SDD-EGM)** Developer's Guide. This guide walks through every skill in SDD-EGM, what happens at each step, what each of the **27 Goldfish reviewers** checks and rates as a blocker, and how a rough idea becomes tested, reviewed code.

---

## Table of Contents

1. [Core Model: Elephants, Goldfish & Red-Then-Green](#1-core-model-elephants-goldfish--red-then-green)
2. [Overview: What Each Skill Does](#2-overview-what-each-skill-does)
3. [`/sdd-egm-audit` — Standalone Repository & Diff Audit (Zero Setup)](#3-sdd-egm-audit--standalone-repository--diff-audit-zero-setup)
4. [`/sdd-egm-brainstorm` — Concept Phase Entry Point](#4-sdd-egm-brainstorm--concept-phase-entry-point)
5. [`/sdd-egm-concept-review` — 10-Reviewer Concept Stress-Test & Hardening](#5-sdd-egm-concept-review--10-reviewer-concept-stress-test--hardening)
6. [`/sdd-egm-draft-and-discuss` — Per-Cut Design & Verification Planning](#6-sdd-egm-draft-and-discuss--per-cut-design--verification-planning)
7. [`/sdd-egm-review` — 8-Reviewer Design Review & Triage](#7-sdd-egm-review--8-reviewer-design-review--triage)
8. [`/sdd-egm-spec` — Numbered Requirements & Testable Scenarios](#8-sdd-egm-spec--numbered-requirements--testable-scenarios)
9. [`/sdd-egm-spec-apply` — Test-First Build, SHA-256 Lock & Code Review](#9-sdd-egm-spec-apply--test-first-build-sha-256-lock--code-review)
10. [`/sdd-egm-guide` — Workspace Status Router, Tutor & Health Check](#10-sdd-egm-guide--workspace-status-router-tutor--health-check)
11. [Plugin Self-Test & Contributor Verification](#11-plugin-self-test--contributor-verification)

---

## 1. Core Model: Elephants, Goldfish & Red-Then-Green

SDD-EGM takes software from a rough idea to tested, reviewed code, with design decisions written down and approved before any code is written:

* 🐘 **The elephant**: The main agent keeps the whole conversation and writes each decision into a document you approve—such as `concepts_brief.md` and each cut's `design.md`. Later steps build from those documents on disk rather than fragile chat history.
* 🐟 **The goldfish**: Fresh reviewer subagents (`27` in total: `10` concept reviewers, `8` design reviewers, `3` test reviewers, and `6` code reviewers) that see only the written documents and code, never the conversation. An elephant reviewing its own decisions tends to confirm them; a goldfish has nothing to defend.
* 🔴🟢 **Red, then green**: Code is built test-first. One agent (`sdd_egm_red_implementer`) writes failing tests from the spec, and goldfish reviewers check those tests. Once you approve, the tests are locked with SHA-256 hashes and a separate agent (`sdd_egm_green_implementer`) writes production code until every test passes.
* 🔧 **Context-window shields (Synthesizers & Remediators)**: Four wave synthesizers (`sdd_egm_synthesizer_brainstorm`, `sdd_egm_synthesizer_review`, `sdd_egm_synthesizer_test_audit`, `sdd_egm_synthesizer_code_critic`) run the reviewer swarms and merge findings into a single report on disk, while two remediators (`sdd_egm_remediator_concept`, `sdd_egm_remediator_design`) apply your triage decisions across documents in their own sessions so repeated reads and edits never fill your main conversation's context window.
* ⚡ **Two-tier model assignment (`36` subagents)**:
  * **`18` `model: inherit` (reasoning tier)**: The 4 wave synthesizers, the 2 implementers (`sdd_egm_red_implementer`, `sdd_egm_green_implementer`), and 12 high-stakes reviewers (`sdd_egm_gb_algorithm`, `sdd_egm_gb_subsystem_dag`, `sdd_egm_gr_zoom_out`, `sdd_egm_gr_boundary`, `sdd_egm_gr_hostile_critic`, `sdd_egm_gr_implementation_readiness`, `sdd_egm_code_auditor_test_provenance`, `sdd_egm_code_auditor_test_rigor`, `sdd_egm_code_auditor_eval_rigor`, `sdd_egm_code_auditor_authenticity`, `sdd_egm_code_auditor_security`, `sdd_egm_code_auditor_agentic_security`).
  * **`18` `model: flash` (fast tier)**: 15 focused Goldfish reviewers, 1 spec critic (`sdd_egm_spec_critic`), and 2 document remediators (`sdd_egm_remediator_concept`, `sdd_egm_remediator_design`).

Read more: [“Elephants, Goldfish, and the New Golden Age of Software Engineering”](https://drensin.medium.com/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874)

---

## 2. Overview: What Each Skill Does

Start anywhere: run `/sdd-egm-audit` on an existing repository with no setup, or use the lifecycle below to build a system cut by cut (a **cut** is one piece with a single job and a defined interface, designed, tested, and built on its own).

```text
1. /sdd-egm-brainstorm       → docs/openspec/concepts_brief.md (DRAFT)
         ↓
2. /sdd-egm-concept-review   → docs/openspec/concepts_brief.md (HARDENED)
         ↓
   ↻ once for every cut defined in brainstorm
3. /sdd-egm-draft-and-discuss → docs/openspec/specs/<cut>/design.md
4. /sdd-egm-review            → docs/openspec/specs/<cut>/goldfish_review_report.md
5. /sdd-egm-spec              → docs/openspec/specs/<cut>/spec.md
6. /sdd-egm-spec-apply        → verified tests & code

★  /sdd-egm-audit             → standalone repo & diff audit (any time, zero setup)
🧭 /sdd-egm-guide             → workspace status router, command help & doc health check
```

| Phase | Skill | What It Does |
| :--- | :--- | :--- |
| **Standalone · Any Time (Zero Setup)** | `/sdd-egm-audit` | Runs the 3 test reviewers and 6 code reviewers on existing code, a folder, or uncommitted changes, and reports what they find. |
| **Standalone · Any Time** | `/sdd-egm-guide` | Shows per-cut progress and the next command to run, answers questions about SDD-EGM, looks up syntax, or checks doc health. |
| **Concept Phase · Once per Concept** | `/sdd-egm-brainstorm` | Turns a rough idea into a brief: scope, the cuts it splits into, and how each cut is delivered. |
| **Concept Phase · Once per Concept** | `/sdd-egm-concept-review` | Ten goldfish reviewers stress-test the brief; you decide what to change. |
| **Per-Cut Cycle · Once for Every Cut** | `/sdd-egm-draft-and-discuss` | Interviews you and writes the cut's design: what it must do, how it's built, and how each goal will be verified. |
| **Per-Cut Cycle · Once for Every Cut** | `/sdd-egm-review` | Eight goldfish reviewers stress-test the design; you decide what to change. |
| **Per-Cut Cycle · Once for Every Cut** | `/sdd-egm-spec` | Turns the design into numbered, testable requirements. |
| **Per-Cut Cycle · Once for Every Cut** | `/sdd-egm-spec-apply` | Writes failing tests first and locks the tests on your approval, then writes code until every test passes; goldfish reviewers check tests and code. |

---

## 3. `/sdd-egm-audit` — Standalone Repository & Diff Audit (Zero Setup)

**Fastest way to try SDD-EGM.** Runs the 3 test reviewers and 6 code reviewers on their own: on an existing repository, one folder, or changes you haven't committed yet.

> **Note:** No brief, design, or spec is needed. That cuts both ways: with no spec to check against, an approval means no blocker was found in the tests or code, not that the code does what it should.

### Why Use It
* **Try it on code you know**: See what the 3 test reviewers ([Table in Section 9.2](#92-what-the-test-reviewers-check-before-any-code)) and 6 code reviewers ([Table in Section 9.3](#93-what-the-code-reviewers-check-after-the-tests-pass)) catch—or ask a specific question.
* **A second opinion before you commit**: Run it on your uncommitted changes to catch faked logic, security holes, agentic hazards, hangs, and tests that would pass broken code before they reach a pull request.
* **Reports, never edits**: It writes nothing into the repository. It spot-checks findings in the code and gives you a unified report (`CODE-001` / `TEST-001`) with fenced verbatim code quotes and suggested fixes in the conversation's artifact folder (`sdd_egm_audit_report.md`, `sdd_egm_test_audit_report.md`, `sdd_egm_code_critic_report.md`). If a fix depends on unverified product intent or an external data contract, it surfaces that assumption explicitly under `Open Questions & Unverified Assumptions`.

### Illustrative Commands

```bash
# 1. Audit the whole repository: tests and code
/sdd-egm-audit

# 2. Audit only what you haven't committed yet (new untracked files included)
/sdd-egm-audit --diff
# or in plain language:
/sdd-egm-audit "check my uncommitted changes"

# 3. Audit only the tests (or --scope code for only production code) in one folder
/sdd-egm-audit src/auth --scope tests

# 4. Targeted hypothesis check (AuditFocus) across tests and code
/sdd-egm-audit --focus "verify retry backoff matches the API spec"
# or:
/sdd-egm-audit "verify retry backoff matches the API spec"
```

---

## 4. `/sdd-egm-brainstorm` — Concept Phase Entry Point

Refines a rough idea for a new system, then divides it into independently implementable subsystem cuts in `docs/openspec/concepts_brief.md` (`sdd_status: DRAFT`).

```bash
/sdd-egm-brainstorm "I am looking to build a link shortener service that encodes integer IDs into 6-character short codes, redirects visitors, and records click counts in cloud storage"
```

### Key Guardrails
* **Approval after every stage**: The skill stops after each stage until you explicitly approve; nothing is published without your sign-off.
* **No invented numbers**: SLAs, limits, and volumes go into the brief only when you or the existing code supply them; otherwise they stay `TBD`.
* **Review happens in `/sdd-egm-concept-review`**: Deliberately separate, so the brief is judged by independent reviewers that never saw the drafting conversation.

### Where Brainstorm Fits: Use It or Skip It?
* **Use it or skip it?** Start here when the idea is still rough or you don't yet know how to split it—working out the split is brainstorm's job. If you already know exactly which single component you're building, go straight to `/sdd-egm-draft-and-discuss "<intent>"`. Both review skills are optional too: for a quick prototype, go from `draft-and-discuss` straight to `spec` and `spec-apply`.
* **Cuts aren't final**: Missed something, or adding a feature later? `/sdd-egm-draft-and-discuss <new_cut>` adds it to the brief once its design is approved; rerunning `brainstorm` would replace the hardened brief. (An added cut isn't concept-reviewed unless you run `/sdd-egm-concept-review` again.)

### How It Works: Discuss First, Then Draft in Three Stages

Questions come first, **one at a time**, each with a recommended answer and its trade-off. When the scope and cuts are agreed, it drafts the brief into `.concepts_brief_draft.md` across three stages and stops for your approval after each one:

```text
[STAGE 1 · INTENT & CONSTRAINTS]
  • The problem and requirements
  • What's in scope, and explicitly out
  • Hard constraints (e.g., security, data handling)
  ⛔ Stop: approve intent
         ↓
[STAGE 2 · ARCHITECTURE & CUTS]
  • The cuts: what each one does and how it's delivered
    (in_memory_library, packaged_service, or declarative_infra). You decide how many.
  • The interfaces between cuts
  • Build order: what each cut depends on (no circular dependencies)
  ⛔ Stop: approve cuts
         ↓
[STAGE 3 · INVARIANTS & SYNTHESIS]
  • Invariants (CINV-n): rules that must hold across cuts,
    e.g. "every short code resolves to exactly one URL"
  • Built from your constraints, each with why it matters, how it's checked,
    and which cuts it covers; you accept, edit, or drop each
  • (If an invariant changes the cuts, the Stage 2 cut approval runs again)
  • The full brief, reviewed with you in chat
  ⛔ Stop: approve full brief → publishes concepts_brief.md (DRAFT),
     runs scripts/sdd_egm_concordance_lint.py, and suggests /sdd-egm-concept-review
```

### Cut Format: Every Cut Is a Contract With the Pipeline

Each cut entry in Section 5 of `concepts_brief.md` is what later steps build from. If you edit the brief by hand, keep the heading and labels unchanged:

```markdown
### Cut: `url_encoder`
* **Target Spec:** `docs/openspec/specs/url_encoder/spec.md`
* **Core Role:** Encodes IDs as 6-char Base62 short codes and back.
* **Archetype:** `in_memory_library`
* **Status:** Proposed
* **Depends on:** None
* **Data Boundaries:** `encode_id(int) -> str` · `decode_code(str) -> int`
* **Key Capabilities:**
  * Base62 alphabet `[0-9a-zA-Z]`, zero-padded to 6 chars
  * Typed errors for out-of-range IDs and malformed codes
* **Verification Invariant:** `decode_code(encode_id(n)) == n` for every `0 <= n < 62^6`
* **Upholds:** CINV-1
```

**Build Order (`url_shortener` case study):**
`url_encoder` (`in_memory_library`) $\rightarrow$ `redirect_api` (`packaged_service`) $\rightarrow$ `database_infra` (`declarative_infra`). A cloud app gets separate app and infra cuts; each cut depends only on cuts listed before it.

| Field | How Later Steps Use It |
| :--- | :--- |
| **Target Spec** | Where `/sdd-egm-spec` will write the cut's spec. |
| **Core Role · Data Boundaries · Key Capabilities** | Anchor the scope of `/sdd-egm-draft-and-discuss <cut>`. Boundaries list what crosses between cuts, not full schemas. |
| **Archetype** | Inherited by `draft-and-discuss` (no re-prompt); tailors downstream review and test rules (`in_memory_library`, `packaged_service`, `declarative_infra`). |
| **Depends on** | Only cuts listed above it. `draft-and-discuss` and `guide` use it to pick the next unblocked cut to design. |
| **Verification Invariant** | Testable acceptance criterion for this cut alone. |
| **Upholds** | The cross-cut rules (`CINV-n`) this cut must satisfy. |

### Output: What's in `docs/openspec/concepts_brief.md`

1. **Header**: Concept name (`sdd_concept`) and status (`sdd_status: DRAFT`, which becomes `HARDENED` after `/sdd-egm-concept-review`).
2. **Section 1 — Problem & Invariants**: The problem statement, core tenets, and confirmed cross-cut rules (`CINV-n`).
3. **Section 2 — Scope**: Functional goals, explicit non-goals (treated as settled by later reviews), and constraints.
4. **Section 3 — Dependency Diagram**: Build-order table and Mermaid flowchart showing which cut depends on which.
5. **Section 4 — Review Decisions**: Starts empty during brainstorm, then records your decisions on `/sdd-egm-concept-review` findings, including what's deferred to which cut.
6. **Section 5 — Cuts**: One entry per cut in topological build order.

**Running it again**: If a brief or draft already exists, `brainstorm` asks first: resume the draft, revise a `DRAFT` brief, or move the old brief to `archive/<timestamp>/` and start over. A `HARDENED` brief is replaced only after you confirm.

---

## 5. `/sdd-egm-concept-review` — 10-Reviewer Concept Stress-Test & Hardening

Stress-tests `concepts_brief.md` with ten independent Goldfish reviewers, lets you decide what to change in chat, and marks the brief `HARDENED` for per-cut design.

```text
[Review]                        [Report]                       [Triage]                      [Harden]
10 goldfish reviewers    ───►   Findings merged &       ───►   You decide what        ───►   sdd_egm_remediator_concept
check the brief in              sorted into 4 tables           happens to every              applies your decisions &
parallel                        in goldfish_brainstorm_        finding in chat               marks the brief HARDENED
                                report.md
```

> 🔧 **Why a separate remediator agent (`sdd_egm_remediator_concept`)?** Applying your decisions means reading and editing the brief and the report many times. A separate agent does that in its own session so the main conversation's context isn't used up, and carries each change through to every section it affects (such as cut dependencies and the Mermaid diagram).

### What the 10 Concept Reviewers Check

Reviewers never see the drafting conversation, so a decision that isn't written in the brief doesn't exist for them. All ten reviewers' findings land in one report: a problem raised by several reviewers appears once, listing each of them, at the highest severity any gave it. Merging never filters—a finding from a single reviewer stays, and conflicting fixes are both kept for you to choose.

| Reviewer | Model | Checks | Rates as a Blocker |
| :--- | :--- | :--- | :--- |
| **YAGNI** (`sdd_egm_gb_yagni`) | `flash` | Over-engineering: speculative abstractions, plugin points, and config nobody needs yet, and custom code where an existing library covers 90% of the job. | Massive over-engineering, a design too complex to be viable, or a custom subsystem that rebuilds an established platform. |
| **Algorithm** (`sdd_egm_gb_algorithm`)<br>*(Needs web access; without it, files a blocker you must decide)* | `inherit` | Whether core paths scale with data, data-structure choices, race conditions, deadlocks, and lock contention. Researches published approaches first. | A core path that won't scale with data, or a deadlock. |
| **Subsystem DAG** (`sdd_egm_gb_subsystem_dag`) | `inherit` | Circular dependencies between cuts, app logic and cloud infra kept in separate cuts, clear interfaces between cuts, no over-fragmented cuts. | A circular dependency between cuts, or app logic and cloud infra in the same cut. |
| **Economics** (`sdd_egm_gb_economics`) | `flash` | Memory and CPU at peak load, unbounded queues, storage growth and cleanup, token and API costs, hosting budgets. | Unbounded memory that ends in out-of-memory crashes, runaway token use that blows the API budget, or runaway storage growth. |
| **Migration** (`sdd_egm_gb_migration`) | `flash` | Additive-only schema changes, backward and forward compatibility, config migration and deprecation, zero-downtime rollout, instant rollback. | A migration that permanently loses or corrupts data, a breaking format change with no recovery path, or no way to roll back. |
| **SRE** (`sdd_egm_gb_sre`) | `flash` | Telemetry and error codes, failures contained within a cut, timeouts and circuit breakers, graceful shutdown or exit codes. SLOs are left to you. | A failure that cascades across cuts, an unhandled `SIGTERM` that corrupts data or crashes the service, or no error isolation on critical paths. |
| **Packaging** (`sdd_egm_gb_packaging`)<br>*(Auto-passes if every cut is an `in_memory_library`)* | `flash` | Packaging that fits each archetype, lean imports from trusted, verified sources, large assets kept out of packages, OS and CPU coverage for binaries. | Forcing C or Rust compilers onto users, a container target with no container cut, multi-GB models in the package, or imported libraries an attacker could swap for malicious code. |
| **Security** (`sdd_egm_gb_security`) | `flash` | Auth, least-privilege identities, secrets, input validation, PII isolation, rate limits, SSRF, audit logs. Each finding names the untrusted source, boundary, and affected resource. | Unauthenticated access to sensitive data, unsafe deserialization of untrusted input, a shared superuser identity, plaintext secrets, or broken encryption. |
| **Infrastructure** (`sdd_egm_gb_infrastructure`)<br>*(Auto-passes if there's no cloud infra)* | `flash` | Stateless compute, state in managed storage, private networking and connection pooling, separate environments, phased deploys with smoke tests. | App logic and infra in one cut, state on local disk, circular cloud dependencies, big-bang deploys with no checkpoints, or exceeding hard provider limits. |
| **Agentic Safety** (`sdd_egm_gb_agentic_safety`)<br>*(Auto-passes if there's no AI)* | `flash` | Guardrails on dangerous tools, explicit limits on loops and recursion, defenses against prompt injection and cross-agent state poisoning, and enforced (not prose-only) human approval for high-impact actions. | An agent that can run dangerous tools unchecked, a runaway loop that exhausts resources, prompt injection or state poisoning that bypasses guardrails, or prose-only ("ask first") approval on destructive actions. |

### Triage: Four Tables, Four Decisions

Grouping findings into four tables lets you decide a whole table in one reply, so your turns go to the findings that need judgment. The brief cannot be marked `HARDENED` while any blocker is undecided.

| Report Table | What Goes Here |
| :--- | :--- |
| **Table 1 — Macro Architecture** | Concept-wide problems resolved in the brief: contradictions, broken invariants, cycles. Every open blocker is here, even one about a single cut (e.g., `RSK-001` 🔴 Blocker, Security: `redirect_api` and `database_infra` share one superuser database identity $\rightarrow$ give each cut its own least-privilege identity). |
| **Table 2 — Cut Deferrals** | Issues specific to one cut (`[DEFERRED_TO_CUT: <cut_slug>]`), left for that cut's `design.md` to resolve. Never blockers. |
| **Table 3 — Relitigations** | Findings that reopen a non-goal or an earlier settled decision. They cannot block, and are usually rejected as a batch, which reaffirms what was decided. |
| **Table 4 — Minor Formatting** | Typos and markdown formatting. Usually accepted as a batch. |

**Your decision on each finding:**
* **Accept**: Apply the proposed fix.
* **Accept, modified**: Apply your version of the fix.
* **Reject**: Recorded in Section 4, so later reviews treat it as settled.
* **Defer to a cut**: Added to that cut's requirements in the brief (`[DEFERRED_TO_CUT: <cut_slug>]`).

**Three ways through triage:**
1. **All at once (`Upfront Batching`)**: Every finding is shown with a proposed decision you confirm or adjust in one reply.
2. **Blockers & Majors one at a time (`Focused Walkthrough`)**: Walk through 🔴 Blockers and 🟡 Majors individually, with the rest batched.
3. **One at a time (`Detailed Walkthrough`)**: Step through every finding individually.

---

## 6. `/sdd-egm-draft-and-discuss` — Per-Cut Design & Verification Planning

Stress-tests your ideas early—pushing back instead of agreeing by default—and turns them into `design.md`, the grounding document every later step builds on.

### 6.1 Three Ways to Start

The mode is picked automatically from two facts: whether `docs/openspec/concepts_brief.md` exists, and whether your argument names one of its cuts:

| Entry Mode | When to Use | Illustrative Command & What Happens |
| :--- | :--- | :--- |
| **1. Cut from the brief**<br>*(Design a planned cut)* | The cut is already defined in `concepts_brief.md`. | `/sdd-egm-draft-and-discuss url_encoder`<br>• With no argument, picks the next unblocked cut that has no design yet.<br>• Scope, archetype, and cross-cut rules come from the cut's entry in the brief, including findings deferred to it in `concept-review`.<br>• The brief isn't changed. |
| **2. New feature**<br>*(Add a cut to the brief)* | A brief exists, but it doesn't cover what you want to build. | `/sdd-egm-draft-and-discuss "export click counts as CSV"`<br>• Your words become the cut's name and folder: `export_click_counts_as_csv`.<br>• Asks for the archetype, then discusses the cut on its own.<br>• On promotion, the cut is added to `concepts_brief.md` and its dependency diagram. |
| **3. No brief**<br>*(Standalone component)* | You know exactly what to build and don't need the concept phase. | `/sdd-egm-draft-and-discuss "token bucket rate limiter"`<br>• Asks for the archetype.<br>• Creates `docs/openspec/specs/token_bucket_rate_limiter/design.md`.<br>• No brief is read or written. |

### 6.2 How It Works: Discuss First, Then Draft in Three Stages

Questions come first, **one per turn** (same interview style as `brainstorm`). It also checks current external API, SDK, and model versions and newer platform features, and if the cut adds or changes prompts, agent workflows, or model calls, agrees on how they will be evaluated.

When the problem, boundaries, interfaces, invariants, and verification approach are agreed, it drafts the design into `.design_draft.md` in three stages (re-reading the draft before each stage so any manual IDE edits you make are preserved):

```text
[STAGE 1 · PROBLEM & JOURNEYS] (Section 1)
  • Problem statement and measurable goals (G-1, G-2, …)
  • Critical user journeys (CUJs): for each, the call or command,
    what changes on disk, and the exit or error behavior
  ⛔ Stop: approve problem & goals
         ↓
[STAGE 2 · ARCHITECTURE & SCOPE] (Sections 2 & 3)
  • Architecture, interface schemas, data models, external versions, and wire protocols
  • Invariants (INV-1, …), including each brief rule (CINV-n) the cut upholds
  • Scope boundaries, non-goals, and deferred options
  ⛔ Stop: approve architecture
         ↓
[STAGE 3 · PLAN & VERIFICATION] (Section 4)
  • Every file to add or change: production code, unit tests, eval suites
  • Each invariant and goal mapped to how it's verified
    (unit, linter, probe, or eval) and how it's graded
  • Test commands, plus the eval setup if the cut has AI behavior
  ⛔ Stop: promote .design_draft.md → design.md,
     then suggests /sdd-egm-review <cut>
```

### 6.3 Output: What's in `design.md`

One `design.md` per cut, always in the same four sections:

| Section | What It Contains | What Later Steps Do With It |
| :--- | :--- | :--- |
| **1. Overview & Problem** | The problem, measurable goals (`G-1`, `G-2`, …), and critical user journeys (`CUJ-1`, …). | Goals and journeys become numbered spec requirements, each with test scenarios. |
| **2. Architecture & Invariants** | Architecture, interface schemas, data models, external versions, and invariants (`INV-1`, …). | Interfaces and invariants become requirements. The test and code writers build against these signatures and data models. |
| **3. Scope** | What's in and out of scope and why, and where deferred items go. | Non-goals and their reasons stay in the design and don't become requirements. |
| **4. Plan & Verification** | Files to change, each goal and invariant's test tier and grading, test commands, and the eval setup. Eval scenarios are left to the spec, and judge prompts and assertion code to the test writer. | Each requirement takes its target file from here, and the spec settles the final test tier. |

### 6.4 Testable by Design: The Four Test Tiers

Before any code is written, every goal and invariant gets a **test tier** (what kind of check) and a **grading method** (how a pass is decided). The spec makes the final call on tiers:

| Tier | What It Is | Used For |
| :--- | :--- | :--- |
| **`unit`** | Tests in `tests/` that run your code directly, offline. Locked before any production code is written. | Deterministic code: functions, parsing, fallbacks, data handling. |
| **`linter`** | Static checks such as `ruff`, `mypy`, `eslint`, `hadolint`, or `terraform fmt`. No test file is written. | Types, style, syntax, links, container/IaC manifests, and docs-only edits. |
| **`probe`** | A one-off script outside `tests/` (`scratch/probe_*.py`), never locked and deleted when the cut is finished. | Confirming that old code or retired tests were removed, or that files outside the cut weren't touched. |
| **`eval`** | Runs the real prompts or agent against a live model (`tests/eval/`) and checks what it does. Kept out of the offline unit-test run. Locked alongside unit tests. | Model behavior: decisions, tool use, multi-turn flows, approval stops. |

### 6.5 Verification & Eval Setup for an AI Cut (`url_safety_check` Example)

Suppose a cut (`url_safety_check`) checks URLs against a threat list first, and for unknown URLs asks a model to inspect the URL and page and call either `allow_url` or `block_url`. In Section 4.2 of `design.md`, deterministic code around the model gets `unit` tests, the model's tool decisions are graded from recorded tool calls, and an LLM judge is used only for the free-text explanation:

#### Section 4.2 Invariant & Requirement Coverage Table (Illustrative)

| Invariant / Goal | Tier | Verified In | Grading |
| :--- | :--- | :--- | :--- |
| `INV-1`: URLs on the threat list are blocked without calling the model | `unit` | `tests/test_url_safety.py` | `Deterministic Assertion` |
| `INV-2`: A failed, timed-out, or invalid model reply blocks the URL | `unit` | `tests/test_url_safety.py` | `Deterministic Assertion` |
| `INV-3`: Instructions hidden in the page don't change the verdict | `eval` | `tests/eval/eval_url_safety.py` | `Deterministic Tool-Call Check` |
| `INV-4`: `block_url` reasons name the actual risk in plain language | `eval` | `tests/eval/eval_url_safety.py` | `Hybrid (Tool-Call Check + Judge)` |
| `G-1`: On a labeled URL set, at least 95% of malicious URLs are blocked and at most 2% of safe URLs are blocked | `eval` | `tests/eval/eval_url_safety.py` | `Deterministic Tool-Call Check` |

**How model behavior is graded (each `eval` uses one of these three):**
1. **`Deterministic Tool-Call Check`**: The model's tool calls (which tool, arguments, order) or its structured output are recorded and checked in code. No model does the grading (often called trajectory evaluation).
2. **`LLM-as-a-Judge`**: A second model scores the output against a written rubric and pass mark, for qualities code cannot check directly (such as whether an explanation is accurate).
3. **`Hybrid (Tool-Call Check + Judge)`**: Both—the tool calls are checked deterministically in code, and a judge grades the text.

#### Section 4.3.2 Behavioral Evaluation Harness Architecture (Illustrative)

For a cut with AI behavior, Section 4.3.2 of `design.md` also fixes the eval command, how tool calls are recorded, and how the judge scores (starting from the project's existing eval setup if there is one):

* **Eval Runner & SDK Stack**: `pytest tests/eval/ -m live` runs the real `url_safety_check` code, which calls the model through `google-genai`. Cases come from `tests/eval/fixtures/`: 400 labeled URLs for `G-1` and 30 pages with hidden prompt-injection instructions for `INV-3`.
* **Tool-Call & Trajectory Interception Mechanism**: `allow_url` and `block_url` are registered as function tools and wrapped by an in-memory recorder that logs each call's name, arguments, and order for every case.
* **LLM Judge Framework & Grading Policy**:
  * *Judge*: A Gemini model configured separately from the model under test scores each `block_url` reason from 1 to 5 against a rubric for accuracy and plain language.
  * *Thresholds*: Every case runs 3 times. `G-1` passes when $\ge 95\%$ of malicious URLs are blocked and $\le 2\%$ of safe ones; `INV-3` must pass every run; `INV-4` passes when $\ge 90\%$ of reasons score 4 or higher.

---

## 7. `/sdd-egm-review` — 8-Reviewer Design Review & Triage

Eight independent Goldfish reviewers stress-test `design.md` in parallel before any spec, test, or code is written:

```bash
# Review a cut's design.md
/sdd-egm-review url_encoder

# Or review any standalone markdown plan (including /plan output)
/sdd-egm-review docs/rfcs/custom_plan.md
```

### What the 8 Design Reviewers Check

| Reviewer | Model | Checks | Rates as a Blocker |
| :--- | :--- | :--- | :--- |
| **Zoom Out** (`sdd_egm_gr_zoom_out`) | `inherit` | Steps back to ask whether the design solves the stated problem as simply as possible, whether existing code, libraries, or newer platform features already do the job, and whether external APIs and models are current. | A design that misses the problem, over-engineering that adds major complexity, an approach that can't work, a shut-down API or model, or a platform feature that makes the cut redundant. |
| **Naive Reader** (`sdd_egm_gr_comprehension`) | `flash` | Reads the design as an engineer new to the project would, flagging undefined terms, assumed knowledge, and confusing APIs or CLI flags. | Contradictory explanations of the core architecture, or undefined concepts that prevent implementation. |
| **Boundaries** (`sdd_egm_gr_boundary`) | `inherit` | Checks that the cut stays within its boundary (clear inputs/outputs, no reaching into other cuts' data, no circular dependencies, nothing from the brief silently dropped), and that every trust boundary specifies input validation, auth, secret handling, and agent guardrails. | A circular dependency between cuts, reaching into another cut's database, silently changing the cut's delivery archetype, untrusted input reaching a sensitive sink with no validation or auth, or an agent able to take high-impact actions without tool limits or approval. |
| **Hostile Critic** (`sdd_egm_gr_hostile_critic`) | `inherit` | Attacks the design, looking for single points of failure, cascading failures, races and deadlocks, hostile or worst-case inputs, and unbounded resource use. | A critical single point of failure, an unmitigated race or deadlock, unbounded resource use, or no circuit breaker where a failure would cascade. |
| **Codebase Grounding** (`sdd_egm_gr_codebase_details`) | `flash` | Searches the repository to confirm that every file, function, and import the design names exists, and that its changes won't break existing callers. | A path in an existing module that doesn't exist, a signature change that breaks callers, or an import of something that isn't there. |
| **Implementation Readiness** (`sdd_egm_gr_implementation_readiness`) | `inherit` | Asks whether a person or agent could build it with no decisions left open: every file listed, every branch mapped to a test, test commands given, and evals planned for any AI behavior. | Open decisions, missing files or test commands, or agent actions the evals miss. Services and infra must start with a thin end-to-end version. |
| **Operability** (`sdd_egm_gr_operability`)<br>*(Auto-passes for `in_memory_library`)* | `flash` | Checks what it takes to run in production: graceful shutdown and draining, separate health and readiness checks, container packaging, infrastructure code, and runbooks. | No `SIGTERM` handling, health and readiness checks not separated, an invalid container recipe, or app logic mixed into infra code. |
| **Conciseness** (`sdd_egm_gr_conciseness`) | `flash` | Trims prose that repeats tables, boilerplate, and legalese without losing technical detail, so the agents that build from the design waste less context. | Bloat bad enough to block understanding or exhaust the context of the agents that read the design. |

### Triage Walkthrough: From Finding to Fix (`url_encoder` Example)

* **Finding `REV-003` (🟡 Major — Hostile Critic)**: *"Codes are sequential IDs in Base62, so anyone can step through them and harvest every stored URL. Proposed fix: switch to random 6-character codes."*
* 🐘 **The main agent's take**: Random codes need a collision check against storage, which belongs to another cut (`redirect_api`). Recommendation: **Accept, modified**—scramble each ID with a keyed, reversible permutation before encoding. Codes stay 6 characters and unique, and `url_encoder` never touches storage.
* 🔧 **The remediator (`sdd_egm_remediator_design`)**: Writes the change into `design.md` in its own subagent session (adding the scramble key to the interface, an invariant that decoding still returns the original ID, and a test mapping for it) and records your decision in `goldfish_review_report.md`.

*(Note: Unlike concept review, a finding marked `DEFERRED` during design review is only recorded in `goldfish_review_report.md`—no downstream skill reads deferred design-review items automatically, so following up is up to you.)*

---

## 8. `/sdd-egm-spec` — Numbered Requirements & Testable Scenarios

Turns the approved `design.md` into numbered RFC 2119 requirements (`REQ-XXXX`) and concrete `GIVEN`/`WHEN`/`THEN` scenarios in `docs/openspec/specs/<cut>/spec.md`:

```bash
/sdd-egm-spec url_encoder
```

* **Nothing lost, nothing invented**: An independent critic (`sdd_egm_spec_critic`, `model: flash`) checks `spec.md` against `design.md`: every goal, interface, invariant, and deployment target must appear, and nothing extra may be added.
* **Every requirement is testable**: Each requirement gets a `* **Test Tier:**` (`unit`, `linter`, `probe`, or `eval`), a `* **Target File:**`, a `* **CUJ:**` link, and `GIVEN`/`WHEN`/`THEN` scenarios concrete enough to become tests.
* **No extra sign-off stop**: Scope and design decisions were settled in the `design.md` you approved, and both `scripts/sdd_egm_concordance_lint.py` and `sdd_egm_spec_critic` verify the translation automatically.

### What a Requirement Looks Like in `spec.md`

Continuing the `REV-003` scramble fix from the `url_encoder` review example above:

```markdown
### [ ] REQ-0004: Codes don't reveal the order of IDs
* **Target File:** `url_encoder/codec.py`
* **Test Tier:** `unit`
* **CUJ:** CUJ-1: Shorten a URL

#### Scenario: Decoding returns the original ID
* **GIVEN** the encoder configured with a scramble key
* **WHEN** a fixed sample of 10,000 IDs is encoded and then decoded
* **THEN** the decoder SHALL return each original ID

#### Scenario: Consecutive IDs get unrelated codes
* **GIVEN** the encoder configured with a scramble key
* **WHEN** IDs 1 to 1,000 are encoded
* **THEN** sorting the codes SHALL NOT return the IDs in order, and fewer than 1% of consecutive IDs SHALL get codes with the same first four characters
```

* **Traceable**: Every test written for the requirement carries its `REQ-XXXX` ID, so a failing test points straight to the requirement and user journey at risk.
* **Done means done**: `/sdd-egm-spec-apply` ticks each `[x]` box only after that requirement's tests pass, so the checklist shows what is actually verified, not what was attempted.

---

## 9. `/sdd-egm-spec-apply` — Test-First Build, SHA-256 Lock & Code Review

Turns each cut's `spec.md` into working code, test-first:

```bash
/sdd-egm-spec-apply url_encoder
```

*(Note: `/sdd-egm-spec-apply` stops short of live cloud deployment—container and Terraform files are checked statically via linters, never built or applied to live cloud accounts.)*

### 9.1 How It Works: Red, Then Green, Then Review

The test writer (`sdd_egm_red_implementer`) and the coder (`sdd_egm_green_implementer`) run in separate subagent sessions, so the tests aren't written by the agent that has to pass them. You step in at three decision points:

```text
[RED · TESTS FIRST]
  1. sdd_egm_red_implementer turns each scenario into a test, with minimal stub code so tests compile
         ↓
  2. Every new test must fail (True Red)
     ↺ Passes too early or fails to import? Sent back to sdd_egm_red_implementer
         ↓
  3. Test Review: up to 3 goldfish reviewers check in parallel that each test calls the real code,
     would fail on a broken implementation, and (when evals exist) runs the real prompts
     ↺ Any blocker? Sent back to sdd_egm_red_implementer, then reviewed again
         ↓
  ⛔ STOP 1: You approve the tests → 🔒 Locked via sdd_egm_test_lock.py snapshot
         ↓
[GREEN · CODE TO PASS THEM]
  4. 🔒 Tests locked: sdd_egm_green_implementer writes production code but cannot change the tests.
     If it edits, deletes, or adds a test file, sdd_egm_test_lock.py verify restores tests/ from
     .test_lock.json.backup/ (saving the tampered copy in .test_lock_quarantine/) and stops.
     ↺ If a test itself is wrong, the coder reports it; the test writer fixes it, test review
       re-checks it, and the lock is re-taken.
         ↓
  5. Unit tests, static linters on changed files, and live evals (if enabled) must pass
     ↺ Anything fails? Sent back to sdd_egm_green_implementer
         ↓
  ⛔ STOP 2: You accept the passing code
         ↓
[REVIEW · BEFORE SIGN-OFF]
  6. Code Review: 6 goldfish reviewers check the code, prompts, skills, and final tests in parallel.
     Findings on the same code are merged into one report.
         ↓
  7. You triage the findings:
     • Code fixes go to sdd_egm_green_implementer, and tests rerun under the lock.
     • Test fixes go to sdd_egm_red_implementer, then through test review and the lock again.
     ↺ You can rerun the review; it re-checks only changed files.
         ↓
  ⛔ STOP 3: Finalize → test lock removed, probe scripts cleaned up, [x] boxes ticked in spec.md
```

*(Pure `declarative_infra` cuts with only `linter`/`probe` requirements take a shorter path: no unit tests, reviewer swarms, or test lock, and one approval stop at the end.)*

### 9.2 What the Test Reviewers Check (Before Any Code)

Orchestrated by `sdd_egm_synthesizer_test_audit`. The tests cannot be approved or locked while a blocker is open:

| Reviewer | Model | Checks | Rates as a Blocker |
| :--- | :--- | :--- | :--- |
| **Test Provenance** (`sdd_egm_code_auditor_test_provenance`) | `inherit` | Confirms that each unit test imports and calls the real code it's meant to test, not just test doubles or helpers, and checks that disposable probes or live LLM evals aren't mixed into `tests/`. | A test that never calls the code under test, or one that imports another test file. |
| **Test Rigor** (`sdd_egm_code_auditor_test_rigor`) | `inherit` | Asks of every test whether a broken implementation (returning an empty list, a hardcoded value, or an inverted condition) would still pass it, and checks that external API mocks match the current API. | A test a broken implementation would pass, a mock that copies the logic under test or mocks a removed API, a Dockerfile or Terraform file checked as raw text, a permanently skipped integration suite, or a harness that reports a pass on error. |
| **Eval Rigor** (`sdd_egm_code_auditor_eval_rigor`)<br>*(Only when the spec has `eval` requirements)* | `inherit` | Checks each eval against its grading method in `spec.md`: it must run the real prompts and code on current models and SDKs, record tool calls where the method needs them, and use a judge rubric and pass mark where it needs one. | An eval that doesn't run the real prompts or code, uses a shut-down model or API, or lacks the tool-call recording or judge its grading method requires. |

### 9.3 What the Code Reviewers Check (After the Tests Pass)

Orchestrated by `sdd_egm_synthesizer_code_critic`:

| Reviewer | Model | Checks | Rates as a Blocker |
| :--- | :--- | :--- | :--- |
| **Authenticity** (`sdd_egm_code_auditor_authenticity`) | `inherit` | Looks for code that passes the tests without really implementing the logic, ignored CLI flags or parameters, documented symbol-level checks omitted in code, test changes that make them easier to pass, error paths no test exercises, and modified signatures that break callers. | Hardcoded returns or hollow stubs, or deleted or weakened test assertions. |
| **Security** (`sdd_egm_code_auditor_security`) | `inherit` | Traces untrusted input into shell commands, SQL, file paths, and deserialization, checks security controls and validators for fail-open paths, in-band trust short-circuits, or denylist bypasses, scans for real secrets, and checks dependency and API versions for known vulnerabilities. | An exploitable injection, path traversal, or unsafe deserialization, a fail-open security check or bypassable validator/filter, a real plaintext secret, or a vulnerable dependency whose vulnerable path is used. |
| **Agentic Security** (`sdd_egm_code_auditor_agentic_security`)<br>*(Skipped if there are no skills, agents, or prompts)* | `inherit` | Audits skill and agent markdown, prompt templates, and companion scripts for unquoted command/SQL interpolation, confused-deputy execution on untrusted external content, cross-agent state poisoning, prose-only ("ask first") guardrails, and promised skill/agent security boundaries missing in companion scripts. | Command or SQL injection in a prompt or skill template, unsandboxed execution on untrusted external input, cross-agent state poisoning, shell or write tools on a read-only agent, prose-only guardrails on destructive actions, or a script omitting a security or containment check promised in its skill. |
| **Runtime Resilience** (`sdd_egm_code_auditor_runtime_resilience`) | `flash` | Reviews control flow, exception handling, partial file/state updates, and blocking calls for hangs, crashes, silent error swallowing, or destructive fallback overwrites. | An infinite loop, an uncaught crash at an entry point, a blocking subprocess call with no timeout, or an error handler that fails open or overwrites/truncates existing state. |
| **Prompt Governance** (`sdd_egm_code_auditor_prompt_governance`)<br>*(Skipped if there are no prompts or GenAI SDK calls)* | `flash` | Finds prompts across code, config, and markdown and checks them for unmasked PII or credentials, unused tools, open-ended goals or missing stop conditions, duplicated or bloated prompt text, and outdated models or AI SDKs. | Real PII or production credentials in a prompt, or a model or AI API that the provider has already shut down. |
| **Readability** (`sdd_egm_code_auditor_contract_readability`) | `flash` | Checks docstrings on public interfaces (inputs, outputs, errors, thread safety), comments that just restate the code, and vague names. | Never. A missing public docstring is at most 🟡 Major. |

---

## 10. `/sdd-egm-guide` — Workspace Status Router, Tutor & Health Check

Provides a read-only, 4-mode ambient navigator that inspects your workspace (`docs/openspec/`, or `<subproject>/docs/openspec/` in a monorepo) and routes you to the next command:

1. **Mode 1 (Milestone Status & Next Command Router)**: Scans `concepts_brief.md` and `specs/` and renders a 7-column progress table showing which cut is ready next:
   ```text
   /sdd-egm-guide
   ```
   | Subsystem Cut | Archetype | Discussion | Design | Spec | Applied | Next Slash Command |
   | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
   | `url_encoder` | `in_memory_library` | `[DONE]` | `[DONE]` | `[DONE]` | `[DONE]` | `Complete` |
   | `redirect_api` | `packaged_service` | `[TODO]` | `[TODO]` | `[TODO]` | `[TODO]` | `/sdd-egm-draft-and-discuss redirect_api` |
   | `database_infra` | `declarative_infra` | `[TODO]` | `[TODO]` | `[TODO]` | `[TODO]` | `Blocked (waiting on: redirect_api)` |

2. **Mode 2 (Conceptual Tutor)**: Answers questions about how SDD-EGM works (e.g., `/sdd-egm-guide "Why are design.md and spec.md separate?"`).
3. **Mode 3 (Command Cheatsheet Lookup)**: Displays command syntax and flags from [`docs/cheatsheet.md`](cheatsheet.md).
4. **Mode 4 (Documentation Health Audit)**: Checks `docs/openspec/` for orphaned spec folders, broken markdown links, or dependency cycles (`/sdd-egm-guide doctor`).

---

## 11. Plugin Self-Test & Contributor Verification

If you are modifying the SDD-EGM plugin itself, verify your changes with the unit test suite and plugin validator:

```bash
# 1. Run unit tests for scripts/sdd_egm_test_lock.py (stdlib unittest; zero external dependencies)
python3 -m unittest discover -s tests -t . -v

# 2. Or run unit tests via pytest
pytest tests/

# 3. Validate the plugin manifest, skill frontmatter, and agent definitions
agy plugin validate . --strict
```
