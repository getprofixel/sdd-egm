# Elephant-Goldfish Spec-Driven Development (SDD-EGM)

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

**SDD-EGM** is a spec-driven development plugin for **Google Antigravity** that takes software from a rough idea to tested, reviewed code—with design decisions written down and approved before any code is written. It includes **8 user-facing skills** and **36 background subagents**.

* 🐘 **The elephant**: The main agent keeps the whole conversation and writes each decision into a document you approve (`concepts_brief.md` and each cut's `design.md`). Later steps build from those documents on disk rather than fragile chat history.
* 🐟 **The goldfish**: Fresh reviewer subagents (`27` in total) that see only those written documents and code, never the drafting conversation. An elephant reviewing its own decisions tends to confirm them; a goldfish has nothing to defend.
* 🔴🟢 **Red, then green**: Code is built test-first. One agent writes failing tests from the spec, and goldfish reviewers audit the tests. Once you approve, the tests are locked with SHA-256 digests and a separate agent writes production code until every test passes.

Read the background post: [“Elephants, Goldfish, and the New Golden Age of Software Engineering”](https://drensin.medium.com/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874)

---

## Start Here: Choose Your Guide

| Who You Are / What You Need | Recommended Starting Point |
| :--- | :--- |
| **PMs, Tech Leads & Domain Experts** building an app or prototype with AI assistance | [**Guided Builder Playbook (`docs/guided-builder.md`)**](docs/guided-builder.md) — plain-English glossary, zero-jargon walkthrough, and how to handle stage approvals & triage |
| **FDEs & Customer Engineers** scoping workshops, fast PoCs, or client repo assessments | [**FDE Field Guide (`docs/fde-field-guide.md`)**](docs/fde-field-guide.md) — 60-min live scoping, same-day PoC fast-track, zero-footprint repo audits, and handoff hygiene |
| **Software Developers** shipping production code, reviewing `/plan` docs, or auditing PRs | [**Developer Workflows (`docs/developer-workflows.md`)**](docs/developer-workflows.md) — entry-point matrix, archetypes, `git`/`hg`/`jj`, Go/TS/Rust test layouts, and AI evals |
| **Visual / Slide Overview** | [**29-Slide Overview Deck (`docs/assets/sdd-egm-overview.pdf`)**](docs/assets/sdd-egm-overview.pdf) |
| **Lookup & Error Recovery** | [**Command Cheatsheet**](docs/cheatsheet.md) · [**27-Reviewer & Schema Reference (`DEVELOPER_GUIDE.md`)**](docs/DEVELOPER_GUIDE.md) · [**Troubleshooting**](docs/troubleshooting.md) |

---

## Quick Overview: The 8 Skills

Start anywhere—run `/sdd-egm-audit` on an existing repository with zero setup, jump straight into `/sdd-egm-draft-and-discuss` for a single feature, or run the full multi-cut pipeline (a **cut** is one piece with a single job and a defined interface, designed, tested, and built on its own):

```mermaid
flowchart TD
    B["1. /sdd-egm-brainstorm<br/>Drafts docs/openspec/concepts_brief.md (DRAFT)"] --> CR["2. /sdd-egm-concept-review<br/>10 goldfish reviewers -> concepts_brief.md (HARDENED)"]
    CR --> DD["3. /sdd-egm-draft-and-discuss<br/>Per-cut 3-stage design -> specs/&lt;cut&gt;/design.md"]
    DD --> RV["4. /sdd-egm-review<br/>8 goldfish reviewers -> goldfish_review_report.md"]
    RV --> SP["5. /sdd-egm-spec<br/>RFC 2119 & Gherkin compiler -> specs/&lt;cut&gt;/spec.md"]
    SP --> AP["6. /sdd-egm-spec-apply<br/>Red tests -> SHA-256 lock -> Green code -> 6 code reviewers"]
    AP -. "next cut in DAG" .-> DD
```

| Phase | Command | Purpose |
| :--- | :--- | :--- |
| **Any Time (Zero Setup)** | `/sdd-egm-audit [path] [--diff] [--scope {all,tests,code}] [--focus "<question>"]` | Runs the 3 test reviewers and 6 code reviewers on a repo, folder, or uncommitted `git`/`hg`/`jj` diff without writing into the repo. |
| **Any Time (Zero Setup)** | `/sdd-egm-guide [query]` | Shows a live per-cut progress table with the next command to run, answers questions, looks up flags, or runs `doctor` link/DAG checks. |
| **Concept (Once per System)** | `/sdd-egm-brainstorm "<idea>"` | One-at-a-time interview + 3 approved stages producing `docs/openspec/concepts_brief.md` (`DRAFT`). |
| **Concept (Optional Hardening)** | `/sdd-egm-concept-review` | 10-reviewer parallel stress-test, 4-table chat triage, and automated remediation (`HARDENED`). |
| **Per Cut** | `/sdd-egm-draft-and-discuss [<cut> \| "<intent>"]` | Designs a planned cut from the brief, adds a new cut, or designs a standalone feature with no brief (`specs/<cut>/design.md`). |
| **Per Cut (Optional Review)** | `/sdd-egm-review [<cut> \| <path/to/plan.md>]` | 8-reviewer stress-test on `design.md` or any standalone Markdown plan / `/plan` output. |
| **Per Cut** | `/sdd-egm-spec <cut>` | Compiles `design.md` into numbered `REQ-XXXX` requirements and `GIVEN`/`WHEN`/`THEN` scenarios (`specs/<cut>/spec.md`). |
| **Per Cut** | `/sdd-egm-spec-apply <cut>` | Test-first Red $\rightarrow$ 3 test reviewers $\rightarrow$ SHA-256 test lock $\rightarrow$ Green $\rightarrow$ 6 code reviewers $\rightarrow$ `[x]` verified boxes ticked in `spec.md`. |

---

## Install & Setup

| Method | Command |
| :--- | :--- |
| **Antigravity (from GitHub)** | `agy plugin install https://github.com/google/sdd-egm` |
| **Antigravity (from a local clone)** | `agy plugin install /path/to/sdd-egm` |
| **Local clone (plugin development)** | `ln -s /path/to/sdd-egm ~/.gemini/config/plugins/sdd-egm` |

Install the whole repository (not only `skills/`), since the skills dispatch `agents/` and invoke `scripts/`. Validate with `agy plugin validate /path/to/sdd-egm`, restart Antigravity, and run `/sdd-egm-guide` to confirm.

### Before Your First Run
* **Works with `git`, `hg`, `jj`, or plain folders**: `/sdd-egm-spec-apply` and `/sdd-egm-audit` detect `git`, Mercurial (`hg`), Jujutsu (`jj`), or non-VCS folders automatically.
* **Host toolchains by archetype**: Standard `in_memory_library` cuts need only your project's test runner (`pytest`, `go test`, `npm test`, `cargo test`). Only `packaged_service` cuts targeting a `Dockerfile`/`Containerfile` require `hadolint`, and only `declarative_infra` cuts targeting `*.tf`/`*.tofu` require `terraform` or `tofu` (checked upfront in Step 1).
* **No `.env` required for the plugin**: SDD-EGM uses the models configured in your Antigravity session. [`.env.example`](.env.example) is only a reference template for target projects that declare live `Test Tier: eval` suites.

<details>
<summary><strong>Background Reviewer URL Permissions (Optional — avoids fetch prompts during unattended reviews)</strong></summary>

Reviewers run unattended in the background. Web searches never prompt, whereas fetching a documentation page prompts unless pre-approved (reviewers stop fetching after the first denied fetch). To allow trusted documentation and package-registry fetches without prompts, add these domains in **Settings > General > Global Permissions** (or `"chat.tools.urls.autoApprove"` in `settings.json`):

```json
{
  "chat.tools.urls.autoApprove": [
    "python.org", "pypa.io", "pypi.org", "pytest.org",
    "npmjs.com", "nodejs.org", "typescriptlang.org", "developer.mozilla.org",
    "go.dev", "rust-lang.org", "crates.io", "docs.rs",
    "endoflife.date", "osv.dev", "nist.gov",
    "ai.google.dev", "cloud.google.com",
    "arxiv.org", "rfc-editor.org", "ietf.org"
  ]
}
```

Allow specific documentation/registry domains rather than `*`, code forges (`github.com`, `githubusercontent.com`), or multi-tenant hosts (`readthedocs.io`, `run.app`): each allowed domain matches all of its subdomains and becomes reachable from sandboxed terminal commands.
</details>

---

## Plugin Self-Test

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
