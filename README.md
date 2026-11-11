# Elephant-Goldfish Spec-Driven Development (SDD-EGM)

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

**SDD-EGM (Elephant-Goldfish Memory Core / Spec-Driven Development)** is a multi-agent workflow engine and plugin for **Google Antigravity**. It transforms high-level product ideas into production-ready, test-verified software through a structured Spec-Driven Development (SDD) pipeline powered by **6 core lifecycle skills** (plus 2 ambient commands) and **36 background subagents**.

By combining **Elephant Memory** (long-term structural coherence across design artifacts) with **Goldfish Subagents** (stateless, specialized micro-auditors with focused context windows), SDD-EGM eliminates prompt drift, enforces YAGNI and architectural invariants, and guards code generation with a SHA-256 test lock.

---

## 🚀 What SDD-EGM Does

SDD-EGM is designed to help AI agents write better, more robust software by structuring application development into **discrete, human-gated phases** that preserve architectural context, verify assumptions early, and enforce test suite integrity:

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

### Core Workflow Commands (6 Lifecycle Skills & 2 Ambient Commands)

1. **`/sdd-egm-brainstorm <idea>`**
   Guides 3-stage forward-engineering concept ideation, with your approval after each stage, to establish system boundaries, delivery archetype, an acyclic subsystem DAG, and cross-cut invariants in `concepts_brief.md` (`sdd_status: DRAFT`). Checks for an existing brief or draft first, so earlier work is never overwritten silently.

2. **`/sdd-egm-concept-review`**
   Dispatches a 10-lens Goldfish subagent swarm (YAGNI, Algorithm, Subsystem DAG, Economics, Migration, SRE, Packaging, Security, Infrastructure, Agentic Safety) via `sdd_egm_synthesizer_brainstorm` to stress-test raw product concepts, resolve architectural risks via `sdd_egm_remediator_concept`, and harden `concepts_brief.md` (`sdd_status: HARDENED`).

3. **`/sdd-egm-draft-and-discuss <subsystem_id>`**
   Conducts focused Socratic drilling (1 question per turn) and authors a structured `design.md` across 3 interactive stages with stage approvals across Roadmap, Ad-Hoc, and Standalone Zero-Brief modes.

4. **`/sdd-egm-review <subsystem_id>`**
   Dispatches an 8-Goldfish parallel subagent swarm via `sdd_egm_synthesizer_review` to stress-test `design.md` across architecture, conciseness, codebase grounding, implementation readiness, and operability. Aggregates findings into `goldfish_review_report.md` and applies triage dispositions via `sdd_egm_remediator_design` (also supporting Arbitrary Plan Mode `/sdd-egm-review <path>`).

5. **`/sdd-egm-spec <subsystem_id>`**
   Translates architectural contracts from `design.md` into normative RFC 2119 requirements (`REQ-XXXX`) and executable Gherkin acceptance scenarios grounded against physical files on disk in `spec.md`. Dispatches `sdd_egm_spec_critic` for parity auditing.

6. **`/sdd-egm-spec-apply <subsystem_id>`**
   Executes a 6-step Red-Green TDD implementation lifecycle:
   * **Red Phase**: Unlocks tests via `scripts/sdd_egm_test_lock.py`, compiles failing native unit tests via `sdd_egm_red_implementer`, and asserts a True Red failure state.
   * **Test Audit Swarm & SHA-256 Test Lock**: Dispatches `sdd_egm_synthesizer_test_audit` and 3 test auditors to verify test provenance, test rigor, and eval rigor, then locks test files with SHA-256 hashes via `scripts/sdd_egm_test_lock.py snapshot`.
   * **Green Phase**: Writes production code via `sdd_egm_green_implementer` using stateful `send_message` worker reuse. Any unauthorized test change is caught by `scripts/sdd_egm_test_lock.py verify`, which restores the locked files and keeps the tampered copies in `.test_lock_quarantine/`.
   * **Static Linters & Code Critic Swarm**: Runs configured static linters and dispatches `sdd_egm_synthesizer_code_critic` across 6 specialized code critics (authenticity, contract readability, security, agentic security, runtime resilience, and prompt governance) before finalizing `spec_apply_report.md`.

7. **`/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}]`**
   Standalone whole-codebase and pending-changes pre-commit audit engine running the Test Rigor and Code Critic swarms on demand and writing its test-audit and code-critic reports to the conversation's artifact folder.

8. **`/sdd-egm-guide [query]`**
   4-mode interactive onboarding mentor, milestone status router, conceptual tutor, and documentation health diagnostic.

---

## 🔥 Key Architectural Innovations

* **Elephant-Goldfish Partitioning**: Combines persistent long-term design specs (Elephant) with 27 zero-history, stateless Goldfish read-only micro-auditors (`10` brainstorm lenses + `8` review lenses + `9` code/test auditors) to keep context windows hyper-focused and objective.
* **SHA-256 Test Lock**: Detects when an AI implementer edits, deletes, or adds test files to force a green build, restores the locked versions, and keeps the tampered copies for review. The lock file lives in the workspace, so it detects changes rather than preventing them.
* **Live Disk Merge**: Merges manual developer edits made in the IDE into working draft artifacts (`.design_draft.md`) before generating subsequent design stages.
* **Two-Tier Model Attribution**: Attributes `model: inherit` to 18 reasoning-critical agents (4 wave synthesizers, 2 implementers, and 12 critical child critics) and `model: flash` (Flash 3.8 tier) to 18 high-throughput agents (15 focused Goldfish lenses, 1 spec critic, and 2 document remediators).
* **Archetype-Governed Scope**: Tailors architecture rules by cut archetype (`in_memory_library`, `packaged_service`, `declarative_infra`) to eliminate operational bloat in pure algorithmic libraries.

---

## 📦 Install

| How | Command |
| :--- | :--- |
| **Antigravity (from GitHub)** | `agy plugin install https://github.com/google/sdd-egm` |
| **Antigravity (from a local clone)** | `agy plugin install /path/to/sdd-egm` |
| **Local clone (plugin development)** | `ln -s /path/to/sdd-egm ~/.gemini/config/plugins/sdd-egm` |

Install the whole repository, not just `skills/`: the skills dispatch the agents in `agents/` and run the scripts in `scripts/`. Check the package with `agy plugin validate /path/to/sdd-egm`, then restart Antigravity and run `/sdd-egm-guide` to verify.

**Background runs.** Reviewers run unattended. Web searches never prompt, but fetching a page does, so reviewers fetch only when a search does not answer the question and stop fetching after the first denied fetch. To let those fetches run without prompting you, allow these sites once in Settings > General > Global Permissions (or `"chat.tools.urls.autoApprove"` in `settings.json`): `read_url(python.org)`, `read_url(pypa.io)`, `read_url(pypi.org)`, `read_url(pytest.org)`, `read_url(npmjs.com)`, `read_url(nodejs.org)`, `read_url(typescriptlang.org)`, `read_url(developer.mozilla.org)`, `read_url(go.dev)`, `read_url(rust-lang.org)`, `read_url(crates.io)`, `read_url(docs.rs)`, `read_url(endoflife.date)`, `read_url(osv.dev)`, `read_url(nist.gov)`, `read_url(ai.google.dev)`, `read_url(cloud.google.com)`, `read_url(arxiv.org)`, `read_url(rfc-editor.org)`, `read_url(ietf.org)`. Allow specific documentation/registry domains rather than `read_url(*)`, code forges (`github.com`, `githubusercontent.com`), or multi-tenant hosts (`readthedocs.io`, `run.app`): every allowed domain matches all of its subdomains and becomes reachable from sandboxed terminal commands.

---

## 🛠️ Step-by-Step Usage Guide

To build a new system using SDD-EGM in Antigravity:

```bash
# Step 1 & 2: Brainstorm a new system concept and stress-test it with the 10-lens Goldfish swarm
/sdd-egm-brainstorm "I am looking to build a link shortener service that encodes integer IDs into 6-character short codes, redirects visitors, and records click counts in cloud storage"
/sdd-egm-concept-review

# Step 3: Resolve subsystem boundaries and draft technical design across 3 interactive stages
# (Adding a feature to a project that already has a brief? Start here: /sdd-egm-draft-and-discuss <new_cut>)
/sdd-egm-draft-and-discuss url_encoder

# Step 4: Run 8-Goldfish review swarm and apply accepted safeguards
/sdd-egm-review url_encoder

# Step 5: Compile RFC 2119 requirements and Gherkin scenarios
/sdd-egm-spec url_encoder

# Step 6: Run 6-step Red-Green TDD engine to write verified production code
/sdd-egm-spec-apply url_encoder

# Ambient Commands: Audit uncommitted diffs or inspect project status at any time
/sdd-egm-audit --diff
/sdd-egm-guide
```

---

## 📊 Subagent Subsystem Topology & Base Profiles

The plugin defines **8 user-facing skills**, **36 background subagents**, and **5 single-source base prompt profiles**:

| Role Category | Subagent Count | Base Prompt Profile | Subagent Member IDs |
| :--- | :--- | :--- | :--- |
| **Brainstorm Goldfish** | 10 | `BaseGoldfishProfile.md` | `sdd_egm_gb_yagni`, `sdd_egm_gb_algorithm`, `sdd_egm_gb_subsystem_dag`, `sdd_egm_gb_economics`, `sdd_egm_gb_migration`, `sdd_egm_gb_sre`, `sdd_egm_gb_packaging`, `sdd_egm_gb_security`, `sdd_egm_gb_infrastructure`, `sdd_egm_gb_agentic_safety` |
| **Review Goldfish** | 8 | `BaseGoldfishProfile.md` | `sdd_egm_gr_zoom_out`, `sdd_egm_gr_comprehension`, `sdd_egm_gr_boundary`, `sdd_egm_gr_hostile_critic`, `sdd_egm_gr_codebase_details`, `sdd_egm_gr_implementation_readiness`, `sdd_egm_gr_operability`, `sdd_egm_gr_conciseness` |
| **Code & Test Auditor Goldfish** | 9 | `BaseGoldfishProfile.md` | `sdd_egm_code_auditor_authenticity`, `sdd_egm_code_auditor_test_rigor`, `sdd_egm_code_auditor_contract_readability`, `sdd_egm_code_auditor_test_provenance`, `sdd_egm_code_auditor_eval_rigor`, `sdd_egm_code_auditor_security`, `sdd_egm_code_auditor_agentic_security`, `sdd_egm_code_auditor_runtime_resilience`, `sdd_egm_code_auditor_prompt_governance` |
| **Spec Critic** | 1 | `BaseVerifierProfile.md` | `sdd_egm_spec_critic` |
| **Synthesizers** | 4 | `BaseSynthesizerProfile.md` | `sdd_egm_synthesizer_brainstorm`, `sdd_egm_synthesizer_review`, `sdd_egm_synthesizer_code_critic`, `sdd_egm_synthesizer_test_audit` |
| **Implementers** | 2 | `BaseImplementerProfile.md` | `sdd_egm_red_implementer`, `sdd_egm_green_implementer` |
| **Remediators** | 2 | `BaseRemediatorProfile.md` | `sdd_egm_remediator_concept`, `sdd_egm_remediator_design` |

**Total Topology**: 36 background subagents (27 Goldfish + 4 Synthesizers + 2 Implementers + 1 Spec Critic + 2 Remediators), 8 user-facing skills, and 5 base prompt profiles.

---

## 📁 Package & Directory Layout

```text
sdd-egm/
├── plugin.json                 # Antigravity Declarative Plugin Manifest
├── README.md                   # Package overview, workflow guide, and topology
├── profiles/                   # 5 Single-sourced base markdown prompt profiles
│   ├── BaseGoldfishProfile.md      # Read-only isolation for 27 Goldfish subagents
│   ├── BaseSynthesizerProfile.md   # Batch wave concurrency & triage for 4 Synthesizers
│   ├── BaseVerifierProfile.md      # Least-privilege auditing for 1 Spec Critic
│   ├── BaseImplementerProfile.md   # Bounded execution & test-lock rules for 2 Implementers
│   └── BaseRemediatorProfile.md    # Scoped document editing & ripple updates for 2 Remediators
├── skills/                     # 8 user-facing slash commands
│   ├── sdd-egm-brainstorm/SKILL.md        # /sdd-egm-brainstorm: 3-stage concept drafting
│   ├── sdd-egm-concept-review/SKILL.md    # /sdd-egm-concept-review: 10-lens concept review swarm & hardening
│   ├── sdd-egm-draft-and-discuss/SKILL.md # /sdd-egm-draft-and-discuss: Socratic discovery & 3-stage design drafting
│   ├── sdd-egm-review/SKILL.md            # /sdd-egm-review: 8-Goldfish technical design review swarm
│   ├── sdd-egm-spec/SKILL.md              # /sdd-egm-spec: Normative Gherkin specification compiler
│   ├── sdd-egm-spec-apply/SKILL.md        # /sdd-egm-spec-apply: 6-step Red-Green TDD implementation engine
│   ├── sdd-egm-audit/SKILL.md             # /sdd-egm-audit: Standalone codebase & diff audit engine
│   └── sdd-egm-guide/SKILL.md             # /sdd-egm-guide: 4-mode SDD onboarding mentor & workflow router
├── agents/                     # 36 self-describing subagents (<agent_name>.md with YAML frontmatter)
│   ├── sdd_egm_gb_*.md                # 10 Brainstorm Goldfish lenses (including sdd_egm_gb_agentic_safety)
│   ├── sdd_egm_gr_*.md                # 8 Review Goldfish lenses (including sdd_egm_gr_conciseness)
│   ├── sdd_egm_code_auditor_*.md      # 9 Code & Test Auditor Goldfish
│   ├── sdd_egm_synthesizer_*.md       # 4 Wave Synthesizers (brainstorm, review, test_audit, code_critic)
│   ├── sdd_egm_spec_critic.md         # 1 Normative Specification Critic
│   ├── sdd_egm_red_implementer.md     # Red-Phase Failing Unit Test Author
│   ├── sdd_egm_green_implementer.md   # Green-Phase Production Code Implementer
│   ├── sdd_egm_remediator_concept.md  # Concept Brief Remediation Agent
│   └── sdd_egm_remediator_design.md   # Technical Design Remediation Agent
├── scripts/                    # Deterministic runtime & verification CLI utilities
│   ├── sdd_egm_concordance_lint.py    # Relative link, DEFERRED_TO_CUT slug & spec schema verifier
│   └── sdd_egm_test_lock.py           # SHA-256 test lock (unlock/snapshot/verify)
├── docs/                       # Package documentation
│   ├── DEVELOPER_GUIDE.md          # Comprehensive developer guide & 6-step url_shortener walkthrough
│   └── cheatsheet.md               # Fast 8-command copy-pasteable cheatsheet & 6-step ASCII map
└── tests/                      # Unit tests for the SHA-256 test lock
```

---

## 🧪 Plugin Self-Test

Run the unit test suite in `tests/`:

```bash
# Run unit tests with the Python standard library (zero external dependencies)
python3 -m unittest discover -s tests -t . -v

# Or run unit tests via pytest
pytest tests/
```

---

## 🔒 Security & License

Licensed under the [Apache License, Version 2.0](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).

