# Guided Builder Playbook (Plain-English Walkthrough)

This guide is for PMs, analysts, researchers, and anyone who wants a plain-English, step-by-step walkthrough of **SDD-EGM**—without needing to write code, tests, or Gherkin specifications by hand.

* **Prefer a visual flip-through first?** Open the [**29-Slide Overview Deck (PDF)**](assets/sdd-egm-overview.pdf).
* **Hit an error or stuck state?** Jump to [**Troubleshooting & Recovery**](troubleshooting.md).

---

## 1. What You Do vs. What the Assistant Does

| Your Job | What SDD-EGM Handles |
| :--- | :--- |
| Describe the problem, who uses it, and what is **in** and **out** of scope. | Turns your answers into structured architecture briefs (`concepts_brief.md`) and per-piece designs (`design.md`). |
| Pick between concrete trade-off options (each comes with a `(Recommended)` default). | Stress-tests the plan with independent **Goldfish** reviewers that never saw the chat, catching missing edge cases early. |
| Approve each drafting stage before moving on, and decide which review findings to accept. | Writes numbered requirements (`spec.md`), writes failing tests first, locks the tests, writes the code to pass them, and runs a 6-reviewer code audit. |

> [!TIP]
> **Unsure where you are or what to run next?** Run `/sdd-egm-guide` (with no arguments) at any time. It scans your folder, shows a progress table, and prints the exact next command to copy and paste.

---

## 2. Plain-English Glossary (10 Terms You Will See)

* **Cut**: One self-contained building block of your project (for example, `url_encoder` or `billing_rules`) designed, tested, and built on its own.
* **Archetype**: How a cut is delivered. Pick **`in_memory_library`** whenever unsure (ordinary code, logic, CLI modules, or functions). Only pick **`packaged_service`** when you need a Dockerfile + HTTP/daemon entrypoint, or **`declarative_infra`** when writing Terraform/OpenTofu cloud config.
* **Elephant**: Your main chat session. It remembers your goals and writes decisions into files on disk so context is never lost.
* **Goldfish**: Fresh background reviewer agents. They read only the written files—never your chat—so they critique the plan objectively instead of agreeing with earlier assumptions.
* **Invariant (`CINV-1` / `INV-1`)**: A business or technical rule that must never break (for example, *"every short code resolves to at most one URL"*).
* **Stage Approval**: During drafting, the assistant pauses 3 times and shows you the draft. Reply **`Approved`** in chat to move forward; if you ask a question or suggest an edit, it updates that stage and waits again.
* **Blocker (`🔴`) / Major (`🟡`) / Nit (`🟢`)**: Review finding severities. Only `🔴 Blockers` must be decided before advancing; `🟡 Majors` and `🟢 Nits` have recommended defaults you can accept in bulk.
* **Triage**: Choosing what to do with review findings (`Accept`, `Accept, modified`, `Reject`, or `Defer`).
* **Test Tier (`unit` / `linter` / `probe` / `eval`)**: How a requirement is checked—offline code tests (`unit`), formatting/type checks (`linter`), one-off file checks (`probe`), or live AI model tests (`eval`).
* **Test Lock (`.test_lock.json`)**: A safety snapshot of the test files taken before the coding agent runs, ensuring the coding agent makes the code pass the tests rather than weakening the tests to pass.

---

## 3. Step-by-Step: From Idea to Working Software

### Step 0: Open Your Project Folder
Open an empty folder (or an existing repository) in Antigravity. SDD-EGM works in `git`, Mercurial (`hg`), Jujutsu (`jj`), or a plain folder without version control. *(If you want version history, run `git init` in the folder first.)*

### Step 1: Pick Your Starting Command

* **Single component, CLI tool, or module?** Skip the multi-part brainstorm and start directly with:
  ```text
  /sdd-egm-draft-and-discuss "Build a Python CLI that redacts PII and API keys from support call transcripts before indexing"
  ```
* **Multi-part application or service where you aren't sure how to split the pieces yet?** Start with:
  ```text
  /sdd-egm-brainstorm "Build a documentation Q&A service that indexes Markdown release notes, answers questions with cited sources, and serves a webhook API"
  ```

### Step 2: Answer the One-at-a-Time Interview & Approve 3 Stages

1. **Expect constructive pushback**: During `/sdd-egm-brainstorm` and `/sdd-egm-draft-and-discuss`, the assistant is instructed not to flatter ideas or agree reflexively. It will point out risks and ask **one question per turn**, paired with a `(Recommended)` option and its main trade-off.
2. **Don't guess numbers**: If it asks about traffic volume, latency targets, or budgets you haven't decided yet, say *"Leave as TBD for now"*—SDD-EGM records `TBD` instead of inventing numbers.
3. **Approve each of the 3 drafting stages**: Once your questions are settled, the assistant writes the draft in 3 stages and pauses after each one:

![Three drafting stages of /sdd-egm-brainstorm with explicit approval stops](assets/diagrams/brainstorm-stages.png)

   * To advance to the next stage, reply **`Approved`** in plain chat.
   * Anything else (a question or a tweak) revises the current stage and waits for your **`Approved`** again.

### Step 3: Harden the Plan With Goldfish Agents

Before any tests or code are written, run the Goldfish review pass to catch missing edge cases, security risks, and unclear assumptions while changes are still cheap:

* After `/sdd-egm-brainstorm`, run **`/sdd-egm-concept-review`** (10 goldfish agents stress-test the brief and promote it to `HARDENED`).
* After `/sdd-egm-draft-and-discuss`, run **`/sdd-egm-review <cut_name>`** (8 goldfish agents stress-test that cut's `design.md`).

#### How to Handle Review Triage Without Getting Overwhelmed
When reviewers finish, you are offered 3 ways to review their findings:
1. **Pick `Option 2: Focused Walkthrough` (or `Option 1: Upfront Batching`)**:
   * For each **`🔴 Blocker`**, the main Elephant agent explains the issue in plain language and gives its recommended fix (including when `"Accept, modified"` is simpler than what the reviewer asked for). You can reply in plain English: *"Accept your recommended fix for RSK-001."*
   * For **Table 3 (Relitigations)** and **Table 4 (Minor Formatting)**, simply confirm the suggested batch defaults in one message.

### Step 4: Compile Requirements & Build Code (`/sdd-egm-spec` → `/sdd-egm-spec-apply`)

Once a cut has its `design.md` (for example, `docs/openspec/specs/transcript_redactor/design.md`), run two commands:

```text
/sdd-egm-spec transcript_redactor
/sdd-egm-spec-apply transcript_redactor
```

`/sdd-egm-spec` creates the numbered checklist (`spec.md`) automatically. Then `/sdd-egm-spec-apply` builds and verifies the software across three phases, pausing at **3 confirmation checkpoints**:

![Red, Green, and Review workflow in /sdd-egm-spec-apply](assets/diagrams/spec-apply-red-green.png)

1. **Checkpoint 1 (`Proceed to Green Phase`)**: Failing tests have been written and checked by 3 test reviewers. Select **`1. Proceed to Green Phase (Recommended)`** to lock the tests and let the coder build the implementation.
2. **Checkpoint 2 (`Proceed to Code Critic Swarm`)**: All tests pass. Select **`1. Proceed to Code Critic Swarm (Recommended)`** to run the 6 security, resilience, and authenticity reviewers. *(If your project includes live AI evaluations and you don't have an API key set up yet, choose **`Skip Live LLM Evaluations (EVAL_PENDING)`** at the start of the run—you can re-run `/sdd-egm-spec-apply` later once you have credentials.)*
3. **Checkpoint 3 (`Proceed to Finalization`)**: After triaging any code review findings, select **`1. Proceed to Finalization (Recommended)`**. Verified `[x]` boxes are checked off in `spec.md`.

### Step 5: Move to the Next Cut
If your project has multiple cuts, run `/sdd-egm-guide` to see the updated progress table and copy the command for the next unblocked cut.
