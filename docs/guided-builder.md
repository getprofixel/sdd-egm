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

# Guided Builder Playbook (Plain-English Walkthrough)

This guide is for PMs, analysts, researchers, and anyone who wants a plain-English, step-by-step walkthrough of **SDD-EGM**—without needing to write code or tests by hand.

* **Prefer a visual flip-through first?** Open the [**28-Slide Overview Deck (PDF)**](assets/sdd-egm-overview.pdf).
* **Auditing existing code instead of building from scratch?** See the [**Standalone Audit Guide**](audit-guide.md).
* **Hit an error or stuck state?** Jump to **Troubleshooting & Recovery** ([Antigravity](../harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](../harnesses/claude-code/docs/troubleshooting.md) · [Codex](../harnesses/codex/docs/troubleshooting.md)).

> **Typing the commands:** This guide writes each command in its short form, such as `/sdd-egm-code-audit`. Antigravity takes it as written. Claude Code puts the plugin name in front: `/sdd-egm:sdd-egm-code-audit`. Codex invokes it with `$sdd-egm-code-audit` (or run `/skills` to pick it from the skills menu).

---

## 1. What You Do vs. What the Assistant Does

| Your Job | What SDD-EGM Handles |
| :--- | :--- |
| Describe the problem, who uses it, and what is **in** and **out** of scope. | Turns your answers into structured architectural briefs (`architecture_brief.md`) and subsystem designs (`design.md`). |
| Pick between concrete trade-off options (each comes with a `(Recommended)` default). | Stress-tests the plan with independent **goldfish** critic agents that never saw the chat, catching missing edge cases early. |
| Approve each drafting stage before moving on, and decide which goldfish findings to accept. | Writes failing tests first from the approved design, locks the tests, writes the code to pass them, and runs a 7-goldfish code & security check. |

> [!TIP]
> **Unsure where you are, what to run next, or how a skill works?** Run `/sdd-egm-guide` (with no arguments) at any time to see a progress table and the exact next command to copy and paste—or pass any plain-English question (for example, `/sdd-egm-guide "how does the plugin work?"` or `/sdd-egm-guide "when do I use review?"`) for an interactive explanation of the plugin and its skills.

---

## 2. Plain-English Glossary (10 Terms You Will See)

* **Subsystem (called a "Cut" in `architecture_brief.md`)**: One self-contained building block of a larger project, designed, tested, and built on its own before moving to the next. For example, an expense-review app might break down into three subsystems built in order: `receipt_reader` (pulls vendor, date, and amount from uploaded receipts) → `policy_checker` (flags items that break company spending rules) → `approval_dashboard` (lets managers review and approve flagged expenses).
* **Archetype**: How a subsystem is delivered. Pick **`module`** whenever unsure (normal code, scripts, web logic without Docker, or AI agents). Only pick **`container_service`** when packaging a server with a `Dockerfile`, or **`infra`** when writing Terraform/OpenTofu cloud configs.
* **Elephant**: Your main chat session. It interviews you and writes agreed decisions into files on disk so context is never lost.
* **Goldfish**: Separate critic agents. They read only the written files—never your chat—and their sole job is to find flaws, hidden assumptions, or shortcuts.
* **Invariant (`CINV-1` / `INV-1`)**: A business or technical rule that must never break (for example, *"never send an external email without human confirmation"*).
* **Stage Approval**: During drafting, the assistant pauses 3 times and shows you the draft. Reply **`Approved`** in chat to move forward; if you ask a question or suggest an edit, it updates that stage and waits again.
* **Blocker (`🔴`) / Major (`🟡`) / Nit (`🟢`)**: Finding severities. Only `🔴 Blockers` require an explicit decision from you before advancing; `🟡 Majors` and `🟢 Nits` come with recommended defaults you can accept in bulk.
* **Triage**: Choosing what to do with goldfish findings (`Accept`, `Accept, modified`, `Reject`, or `Defer`).
* **Test Tier (`unit` / `linter` / `probe` / `eval`)**: How a requirement is checked—offline code tests (`unit`), formatting/type checks (`linter`), one-off file checks (`probe`), or live AI model tests (`eval`).
* **Test Lock (`.test_lock.json`)**: A safety snapshot of the test files taken before the coding agent runs, ensuring the coding agent makes the code pass the tests rather than weakening the tests to pass.

---

## 3. Step-by-Step: From Idea to Working Software

### Step 0: Open Your Project Folder & Add a Rules File
Open an empty folder (or an existing repository) in Antigravity, Claude Code, or Codex. SDD-EGM works in `git`, Mercurial (`hg`), Jujutsu (`jj`), or a plain folder without version control. *(If you want version history, run `git init` in the folder first.)*

**Add a rules file (recommended, once per project):** Copy the [**starter rules file**](repo-rules-starter.md) into the folder as `AGENTS.md`. It tells the assistant how to name things, document the code, and split it into files, and `/sdd-egm-build` hands it to every writer and goldfish in Step 4. Nothing creates this file for you. Without it you still get working software, but unclear names and missing doc comments are caught only after the code is written, and the file-layout rules do not apply.

### Step 1: Pick Your Starting Command

* **Smaller, self-contained project (most builds start here)**—such as an email triage bot, a dashboard to display key metrics, or a single tool: skip `/sdd-egm-architect` and start directly with:
  ```text
  /sdd-egm-draft-and-discuss "Build a web dashboard that displays weekly support volume, response time, and open escalations"
  ```
* **Larger, open-ended project with multiple subsystems and lots of open questions?** Start with:
  ```text
  /sdd-egm-architect "Build an expense review app that reads uploaded receipts, flags items that break company spending rules, and gives managers an approval dashboard"
  ```

### Step 2: Answer the One-at-a-Time Interview & Approve 3 Stages

1. **Expect constructive pushback**: During `/sdd-egm-architect` and `/sdd-egm-draft-and-discuss`, the assistant is instructed not to flatter ideas or agree reflexively. It will point out risks and ask **one question per turn**, paired with a `(Recommended)` option and its main trade-off.
2. **Don't guess numbers**: If it asks about traffic volume, latency targets, or budgets you haven't decided yet, say *"Leave as TBD for now"*—SDD-EGM records `TBD` instead of inventing numbers.
3. **Approve each of the 3 drafting stages**: Once your questions are settled, the assistant writes the draft in 3 stages and pauses after each one:

![Three drafting stages of /sdd-egm-architect with explicit approval stops](assets/diagrams/architect-stages.png)

   * To advance to the next stage, reply **`Approved`** in plain chat.
   * Anything else (a question or a tweak) revises the current stage and waits for your **`Approved`** again.

### Step 3: Harden the Plan With Goldfish Critics

Before any tests or code are written, run the goldfish review pass to catch missing edge cases, security risks, and unclear assumptions while changes are still cheap:

* If you ran `/sdd-egm-architect`, run **`/sdd-egm-architect-review`** next (10 goldfish stress-test `architecture_brief.md` and mark it `HARDENED`, then run `/sdd-egm-draft-and-discuss` on your first subsystem).
* After `/sdd-egm-draft-and-discuss`, run **`/sdd-egm-review <subsystem>`** (8 goldfish stress-test that subsystem's `design.md`).

![Review, Report, Triage, and off-thread Remediator loop](assets/diagrams/review-triage-loop.png)

#### How to Handle Review Triage Without Getting Overwhelmed
When the goldfish finish, you are offered 3 ways to review their findings:
* Pick **`Option 2: Focused Walkthrough`** (or **`Option 1: Upfront Batching`**):
  * For each **`🔴 Blocker`**, the main Elephant agent explains the issue in plain language and gives its recommended fix (including when `"Accept, modified"` is simpler than what the goldfish asked for). You can reply in plain English: *"Accept your recommended fix for RSK-001."*
  * For previously settled questions or minor wording nits, confirm the suggested batch defaults in one message.

### Step 4: Build Code (`/sdd-egm-build`)

Once your subsystem has a reviewed `design.md` (for example, `docs/openspec/specs/support_dashboard/design.md`), run one command:

```text
/sdd-egm-build support_dashboard
```

`/sdd-egm-build` works straight from the approved `design.md` and builds and verifies the software across three phases, pausing at **3 confirmation checkpoints**:

![Red, Green, and Review workflow in /sdd-egm-build](assets/diagrams/build-red-green.png)

1. **Checkpoint 1 (`Proceed to Green Phase`)**: Failing tests have been written and checked by 4 test goldfish. Select **`1. Proceed to Green Phase (Recommended)`** to lock the tests and let the coding agent build the implementation.
2. **Checkpoint 2 (`Proceed to Code Critic Swarm`)**: All tests pass. Select **`1. Proceed to Code Critic Swarm (Recommended)`** to run the 7 security, resilience, defect, and authenticity goldfish—making sure the coding agent didn't take shortcuts just to make the tests pass. *(If your project includes live AI evaluations and you don't have an API key set up yet, choose **`Skip Live LLM Evaluations (EVAL_PENDING)`** at the start of the run—you can re-run `/sdd-egm-build` later once you have credentials.)*
3. **Checkpoint 3 (`Proceed to Finalization`)**: After triaging any code review findings, select **`1. Proceed to Finalization (Recommended)`**. Verified deliverables are checked off (`[x]`) in the Deliverable Status table of `design.md`.

### Step 5: Move to the Next Subsystem
If your project has multiple subsystems, run `/sdd-egm-guide` to see the updated progress table and copy the command for the next unblocked subsystem.
