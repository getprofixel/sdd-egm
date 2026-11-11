# Elephant-Goldfish Spec-Driven Development (SDD-EGM)

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

**SDD-EGM** is a spec-driven development plugin for **Google Antigravity** that takes software from a rough idea to tested, reviewed code—with design decisions written down and approved before any code is written. It includes **8 user-facing skills** and **36 background subagents**.

* 🐘 **The elephant**: The main agent keeps the whole conversation and writes each decision into a document you approve, such as the concept brief and each cut's design. Later steps build from those documents rather than chat history.
* 🐟 **The goldfish**: Fresh reviewer agents that see only those documents and code, never the drafting conversation. An elephant reviewing its own decisions tends to confirm them; a goldfish has nothing to defend.
* 🔴🟢 **Red, then green**: Code is built test-first. One agent writes failing tests from the spec, and goldfish reviewers check the tests. Once you approve, the tests are locked with SHA-256 digests and a separate agent writes production code until every test passes.

Read the background post: [“Elephants, Goldfish, and the New Golden Age of Software Engineering”](https://drensin.medium.com/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874)

---

## What Each Skill Does

Start anywhere: run `/sdd-egm-audit` on an existing repository with no setup, or use the workflow below to build a system cut by cut (a **cut** is one piece with a single job and a defined interface—designed, tested, and built on its own).

```text
[Rough Idea for a New System]
         |
         v
Step 1: /sdd-egm-brainstorm ─────────────► concepts_brief.md (DRAFT)
         |
         v
Step 2: /sdd-egm-concept-review ─────────► concepts_brief.md (HARDENED)
         |
         v  ↻ once for every cut defined in brainstorm
Step 3: /sdd-egm-draft-and-discuss ──────► design.md
         |
         v
Step 4: /sdd-egm-review ─────────────────► goldfish_review_report.md
         |
         v
Step 5: /sdd-egm-spec ───────────────────► spec.md
         |
         v
Step 6: /sdd-egm-spec-apply ─────────────► verified tests & code

[Standalone · Any Time (Zero Setup)]
/sdd-egm-audit [target] ─────────────────► standalone repo & diff audit
/sdd-egm-guide [query] ──────────────────► project status, command help & health check
```

### Standalone · Any Time (Zero Setup)

* **`/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}] [--focus "<question>"]`**
  Runs the 3 test reviewers (provenance, test rigor, eval rigor) and 6 code reviewers (authenticity, security, agentic security, runtime resilience, prompt governance, readability) on an existing repository, one folder, or uncommitted changes. No brief, design, or spec is needed, and nothing is written into the repository—reports go to the conversation's artifact folder.
  ```bash
  /sdd-egm-audit                                       # Whole repo: tests and code
  /sdd-egm-audit --diff                                # Only uncommitted changes (new files included)
  /sdd-egm-audit src/auth --scope tests                # Only the tests in one folder
  /sdd-egm-audit "verify retry backoff matches spec"   # Targeted question (AuditFocus) across tests & code
  ```
* **`/sdd-egm-guide [query]`**
  Inspects your workspace and shows a per-cut progress table with the next command to run, answers questions about how SDD-EGM works, looks up command syntax, or checks documentation links and cut dependencies.

### Concept Phase · Once per Concept

1. **`/sdd-egm-brainstorm "<idea>"`**
   Interviews you one question at a time (each with a recommended answer and trade-off), then drafts `docs/openspec/concepts_brief.md` (`sdd_status: DRAFT`) across 3 stages—stopping for your approval after each stage—to define scope, how the system splits into independently testable cuts, each cut's delivery archetype (`in_memory_library`, `packaged_service`, `declarative_infra`), build order, and cross-cut invariants (`CINV-n`).
2. **`/sdd-egm-concept-review`**
   Ten goldfish reviewers stress-test the brief in parallel (YAGNI, Algorithm, Subsystem DAG, Economics, Migration, SRE, Packaging, Security, Infrastructure, Agentic Safety). Findings are merged and grouped into four tables for you to triage in chat, and a separate remediator agent applies your decisions and marks the brief `HARDENED`.

### Per-Cut Cycle · Once for Every Cut

3. **`/sdd-egm-draft-and-discuss [<cut> | "<intent>"]`**
   Works from a planned cut in the brief, adds a new cut to an existing brief, or designs a standalone component with no brief at all. Interviews you one question per turn, checks current external API/SDK/model versions, and drafts `specs/<cut>/design.md` in 3 stages with your approval after each stage: (1) Problem, measurable goals & user journeys, (2) Architecture, interfaces, invariants & scope, and (3) Files to change, test tiers (`unit`, `linter`, `probe`, `eval`), grading methods, and test/eval commands.
4. **`/sdd-egm-review [<cut> | <path/to/plan.md>]`**
   Eight goldfish reviewers stress-test `design.md` (or any existing markdown plan, including `/plan` output) across Zoom Out, Naive Reader, Boundaries, Hostile Critic, Codebase Grounding, Implementation Readiness, Operability, and Conciseness before any spec, test, or code is written.
5. **`/sdd-egm-spec <cut>`**
   Turns the approved `design.md` into numbered RFC 2119 requirements (`REQ-XXXX`), test tiers, and concrete `GIVEN`/`WHEN`/`THEN` scenarios in `specs/<cut>/spec.md`, checked against the design by an independent spec critic (`sdd_egm_spec_critic`).
6. **`/sdd-egm-spec-apply <cut>`**
   Builds the cut test-first:
   * **Red (Tests First)**: `sdd_egm_red_implementer` turns each scenario into a failing test. Three goldfish test reviewers check that every test calls the real code and would fail on a broken implementation. Once you approve, `scripts/sdd_egm_test_lock.py snapshot` records SHA-256 hashes and backs up the test files.
   * **Green (Code to Pass Them)**: `sdd_egm_green_implementer` (a separate agent session) writes code until tests, static linters, and any live evals pass. After every turn, `scripts/sdd_egm_test_lock.py verify` checks the locked tests and restores them from backup if any test was edited, deleted, or added.
   * **Review (Before Sign-Off)**: Six goldfish code reviewers check the finished code, prompts, skills, and tests. After you triage their findings and any fixes pass, the lock is removed and verified requirement boxes (`[x]`) are ticked in `spec.md`.

For a complete slide-by-slide walkthrough of every skill, reviewer table, and triage flow, see the [**Developer's Guide (`docs/DEVELOPER_GUIDE.md`)**](docs/DEVELOPER_GUIDE.md) and the [**Command Cheatsheet (`docs/cheatsheet.md`)**](docs/cheatsheet.md).

---

## Install

| How | Command |
| :--- | :--- |
| **Antigravity (from GitHub)** | `agy plugin install https://github.com/google/sdd-egm` |
| **Antigravity (from a local clone)** | `agy plugin install /path/to/sdd-egm` |
| **Local clone (plugin development)** | `ln -s /path/to/sdd-egm ~/.gemini/config/plugins/sdd-egm` |

Install the whole repository, not just `skills/`: the skills dispatch the agents in `agents/` and run the scripts in `scripts/`. Check the package with `agy plugin validate /path/to/sdd-egm`, then restart Antigravity and run `/sdd-egm-guide` to verify.

**Background runs.** Reviewers run unattended. Web searches never prompt, but fetching a page does, so reviewers fetch only when a search does not answer the question and stop fetching after the first denied fetch. To let those fetches run without prompting you, allow these sites once in Settings > General > Global Permissions (or `"chat.tools.urls.autoApprove"` in `settings.json`): `read_url(python.org)`, `read_url(pypa.io)`, `read_url(pypi.org)`, `read_url(pytest.org)`, `read_url(npmjs.com)`, `read_url(nodejs.org)`, `read_url(typescriptlang.org)`, `read_url(developer.mozilla.org)`, `read_url(go.dev)`, `read_url(rust-lang.org)`, `read_url(crates.io)`, `read_url(docs.rs)`, `read_url(endoflife.date)`, `read_url(osv.dev)`, `read_url(nist.gov)`, `read_url(ai.google.dev)`, `read_url(cloud.google.com)`, `read_url(arxiv.org)`, `read_url(rfc-editor.org)`, `read_url(ietf.org)`. Allow specific documentation/registry domains rather than `read_url(*)`, code forges (`github.com`, `githubusercontent.com`), or multi-tenant hosts (`readthedocs.io`, `run.app`): every allowed domain matches all of its subdomains and becomes reachable from sandboxed terminal commands.

---

## Subagent Topology & Base Profiles

The plugin defines **8 user-facing skills**, **36 background subagents** (**18 `model: inherit`** for deep reasoning and **18 `model: flash`** for high-speed parallel checks and document edits), and **5 base prompt profiles**:

| Role Category | Count | Base Profile | Subagent IDs |
| :--- | :--- | :--- | :--- |
| **Brainstorm Goldfish** | 10 | `BaseGoldfishProfile.md` | `sdd_egm_gb_yagni`, `sdd_egm_gb_algorithm`, `sdd_egm_gb_subsystem_dag`, `sdd_egm_gb_economics`, `sdd_egm_gb_migration`, `sdd_egm_gb_sre`, `sdd_egm_gb_packaging`, `sdd_egm_gb_security`, `sdd_egm_gb_infrastructure`, `sdd_egm_gb_agentic_safety` |
| **Review Goldfish** | 8 | `BaseGoldfishProfile.md` | `sdd_egm_gr_zoom_out`, `sdd_egm_gr_comprehension`, `sdd_egm_gr_boundary`, `sdd_egm_gr_hostile_critic`, `sdd_egm_gr_codebase_details`, `sdd_egm_gr_implementation_readiness`, `sdd_egm_gr_operability`, `sdd_egm_gr_conciseness` |
| **Code & Test Auditor Goldfish** | 9 | `BaseGoldfishProfile.md` | `sdd_egm_code_auditor_authenticity`, `sdd_egm_code_auditor_test_rigor`, `sdd_egm_code_auditor_contract_readability`, `sdd_egm_code_auditor_test_provenance`, `sdd_egm_code_auditor_eval_rigor`, `sdd_egm_code_auditor_security`, `sdd_egm_code_auditor_agentic_security`, `sdd_egm_code_auditor_runtime_resilience`, `sdd_egm_code_auditor_prompt_governance` |
| **Spec Critic** | 1 | `BaseVerifierProfile.md` | `sdd_egm_spec_critic` |
| **Synthesizers** | 4 | `BaseSynthesizerProfile.md` | `sdd_egm_synthesizer_brainstorm`, `sdd_egm_synthesizer_review`, `sdd_egm_synthesizer_code_critic`, `sdd_egm_synthesizer_test_audit` |
| **Implementers** | 2 | `BaseImplementerProfile.md` | `sdd_egm_red_implementer`, `sdd_egm_green_implementer` |
| **Remediators** | 2 | `BaseRemediatorProfile.md` | `sdd_egm_remediator_concept`, `sdd_egm_remediator_design` |

---

## Package & Directory Layout

```text
sdd-egm/
├── plugin.json                 # Antigravity plugin manifest
├── README.md                   # Overview, quick start, and subagent topology
├── profiles/                   # 5 base markdown prompt profiles
│   ├── BaseGoldfishProfile.md      # Read-only isolation for 27 Goldfish reviewers
│   ├── BaseSynthesizerProfile.md   # Parallel wave dispatch & report merging for 4 Synthesizers
│   ├── BaseVerifierProfile.md      # Design-to-spec verification for 1 Spec Critic
│   ├── BaseImplementerProfile.md   # Bounded execution & test-lock rules for 2 Implementers
│   └── BaseRemediatorProfile.md    # Scoped document editing & cross-section updates for 2 Remediators
├── skills/                     # 8 user-facing slash commands
│   ├── sdd-egm-brainstorm/SKILL.md        # /sdd-egm-brainstorm: 3-stage concept drafting
│   ├── sdd-egm-concept-review/SKILL.md    # /sdd-egm-concept-review: 10-reviewer concept review & hardening
│   ├── sdd-egm-draft-and-discuss/SKILL.md # /sdd-egm-draft-and-discuss: interview & 3-stage design drafting
│   ├── sdd-egm-review/SKILL.md            # /sdd-egm-review: 8-reviewer design review
│   ├── sdd-egm-spec/SKILL.md              # /sdd-egm-spec: numbered RFC 2119 & Gherkin spec compiler
│   ├── sdd-egm-spec-apply/SKILL.md        # /sdd-egm-spec-apply: Red-Green TDD engine with test lock
│   ├── sdd-egm-audit/SKILL.md             # /sdd-egm-audit: standalone repo & diff audit
│   └── sdd-egm-guide/SKILL.md             # /sdd-egm-guide: status router, tutor & health check
├── agents/                     # 36 subagent definitions (<agent_name>.md with YAML frontmatter)
├── rules/                      # Always-on critical thinking & anti-sycophancy rules
├── scripts/                    # Deterministic CLI utilities
│   ├── sdd_egm_concordance_lint.py    # Link, cut-heading, DEFERRED_TO_CUT & spec schema linter
│   └── sdd_egm_test_lock.py           # SHA-256 test lock (unlock / snapshot / verify)
├── docs/                       # Detailed documentation
│   ├── DEVELOPER_GUIDE.md          # Complete skill-by-skill guide, reviewer tables & case studies
│   └── cheatsheet.md               # Single-page command reference & parameter routing
└── tests/                      # Unit tests for the SHA-256 test lock
```

---

## Plugin Self-Test

Run the unit test suite in `tests/`:

```bash
# Run unit tests with the Python standard library (zero external dependencies)
python3 -m unittest discover -s tests -t . -v

# Or run unit tests via pytest
pytest tests/
```

---

## Security & License

Licensed under the [Apache License, Version 2.0](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).
