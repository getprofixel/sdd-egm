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

# `$sdd-egm-build` Reference: Practical Verification & Iterative Learning

Passing unit tests proves the code matches what tests checked; it does not prove the software solves the user's problem cleanly. Use this guide in Step 4c (after automated tests pass and before Confirmation 2) and after Step 5 repairs.

**Core loop:** Understand the desired outcome -> Identify uncertainties -> Implement -> Try it -> Learn -> Improve -> Verify -> Independently review.

## 1. Plan What to Try (Step 1.4 Working Build Plan)

Before Step 2 (Red), draft a brief working plan (5–8 concise bullets in chat or scratch notes—never a formal spec requiring review):
1. **First useful slice:** The smallest working vertical slice that lets you try the real behavior early.
2. **Top uncertainties:** 1–3 user-experience, operational, or real-environment assumptions that unit tests alone cannot prove.
3. **Verification split:** What automated unit tests cover (Red), what direct practical trials cover (Elephant in the real authorized environment), and what requires the user. Honor `design.md` Section 4's testing strategy and any repository rules (such as project rules limiting stand-ins or reserving specific rows for real-environment trials).
4. **Authorized environment & cleanup:** Which local server, browser, CLI, or scratch directory you will use and how you will tear it down.

Update the working plan freely as you learn—never ask for a separate approval gate just to adjust which trial you run next.

## 2. How to Try the Real Software

Exercise the real artifact against realistic data and realistic user conditions, not toy one-line inputs:

* **Web / Browser UI:** Start the local server strictly on `127.0.0.1` (ephemeral port) against an isolated temporary fixture directory (never mutating real user docs or config). Exercise the live page in a real browser (browser tool or headless Chrome via CDP / `--dump-dom` + `--screenshot`), testing:
  * A realistic scenario end-to-end (long content, similar titles, recommendations/trade-offs, partial failure or recovery, reload/resume).
  * Both desktop (`1280px`) and narrow (`480px`) viewports, checking readability, scannability, zero horizontal overflow, zero console/page errors, and zero external network requests.
  * Visual inspection: save rendered PNG screenshots to a scratch path outside the repository and inspect them directly with `view_image` (or local image inspection) to judge what a real user sees.
  * Always shut down the local server and clean up temporary directories before finishing the command/step. (In single-command or sandboxed shells where background servers do not persist across commands, run the temporary server, browser check/screenshot capture, and teardown inside one self-contained script, then inspect the saved PNG screenshots with `view_image` (or local image inspection).)
* **CLI / Local Tool:** Run the real command end-to-end against isolated scratch files covering happy paths, missing/partial input, retries, and invalid input. Read the exact stdout, stderr, exit codes, and persisted files as a first-time operator who has not read the documentation: is it immediately clear what happened, what remains safe, and what to do next?
* **Stateful / Repeated Workflows:** Run multiple consecutive cycles (not just the first cycle) with realistic data to catch steady-state defects or unintended behavior (such as repeated outputs, stale caches, or accumulating state).
* **API / Local Service:** Send real HTTP/local requests against an isolated loopback instance and inspect status codes, headers, error bodies, and persisted side effects.
* **Inaccessible Real Environments (e.g., external game, live cloud, hardware):** Never build a fake engine simulator or claim the check passed. Verify locally testable logic and call wiring with minimal plain-value/call-recording stand-ins, then write a concise, actionable human trial checklist (3–5 concrete steps and what to observe) and mark those checks explicitly pending.

## 3. Judge Like the User, Not Like a Test Runner

When inspecting what you just tried, actively ask:
* Does this satisfy the user's underlying goal and earlier conversation preferences, or only the letter of a narrow assertion?
* Would a user seeing this for the first time know what is being proposed, what trade-off they face, what is saved vs. pending, and how to recover from a partial failure—without asking clarifying questions or decoding raw markup/jargon?
* Did trying it reveal a flaw in an assumption from `design.md`?

## 4. Classify Every Discovery Strictly

Never silently drift from agreed requirements or edit locked tests to make improvements easier:

| What you observed | Required action |
| :--- | :--- |
| **Implementation defect** (behavior breaks an agreed outcome or invariant) | Fix the production code, re-verify `.test_lock.json` (`verify --expected-digest`), re-run full unit tests/linters, and repeat the practical check on both the triggering case and a fresh neighboring input. |
| **Usability / clarity gap within delegated scope** (technically works, but awkward, cluttered, confusing, or violates an earlier user preference) | Improve the implementation within the existing contract. Re-verify `.test_lock.json` and full unit tests, then repeat the practical check (including fresh screenshots/output). If a locked test blocks a genuine improvement (e.g., over-rigid presentation assertion), do **NOT** edit the test yourself—route the test update strictly through **Step 4.5** (Red repair -> full delta Test Audit -> re-lock). |
| **Invalidated design assumption or material product trade-off** (trying it exposes a contradiction with the user's goal or a contract choice the user must make) | **Halt before changing contract behavior.** Follow **§Mid-Build Design Amendment**: present the exact observed evidence, 2–3 concrete options with trade-offs, and the smallest proposed `design.md` edit. Wait for explicit approval, run `sdd_egm_concordance_lint.py`, update affected tests via Step 4.5, then implement and re-try. |
| **Required environment unavailable** | Report honestly what could not be verified, provide the shortest actionable human trial, and keep that check pending. |

## 5. Convergence & Practical Verification Log

* **Stop cleanly:** Typically 1–3 focused improvement passes are enough. Stop once the user journey works smoothly on realistic inputs, fixes hold on an unseen/neighboring input, and `.test_lock.json` + unit tests + linters pass `100%`. Do not churn on cosmetic micro-tweaks.
* **Report objectively before Confirmation 2:** Include a concise **Practical Verification Log** with one row per material check (`What was tried | What was observed | What changed | Retry result`), backed strictly by actual executed commands/browser runs, plus any pending human trials. Never claim an unrun trial passed, and **never** pass this narrative or self-justification into the Step 5 Code Critic prompt (Anti-Contamination Rule).

## 6. Proportionality Guardrail (Keep Architecture Lean)

* Keep module and file structure proportional to the cut: do **not** split a small single-file CLI, helper, or local UI into a sprawling multi-file package unless `design.md` or real complexity requires it.
* Prefer one clean, direct confirmation path in interactive UIs (e.g., staging actions then a single `Confirm & save` bar) over stacked confirmation modals unless destructive safety demands a second prompt.
