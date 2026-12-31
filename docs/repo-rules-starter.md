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

# Rules for Code and Tests: The Defaults and Your Repository's Rules File (`AGENTS.md`)

`/sdd-egm-build` gives every agent that writes or reviews code one set of rules for names, doc comments, tests, and file layout. SDD-EGM ships a default set, and your repository's own rules file changes it. This page explains how the build uses both and lists the defaults, ready to copy.

* **Build workflow**: [**Developer Workflows**](developer-workflows.md) · **What each goldfish checks**: [**Technical Reference (`reference.md`)**](reference.md) · **Errors**: **Troubleshooting** ([Antigravity](../harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](../harnesses/claude-code/docs/troubleshooting.md) · [Codex](../harnesses/codex/docs/troubleshooting.md))

> **Typing the commands:** This page writes each command as `/sdd-egm-<skill>`, such as `/sdd-egm-build`. Antigravity takes it as written. Claude Code uses `/sdd-egm:<skill>`, such as `/sdd-egm:build`. Codex invokes it with `$sdd-egm-build` (or run `/skills` to pick it from the skills menu).

---

## 1. How the Build Uses the Rules

* **The default rules**: SDD-EGM carries one set of default rules (Section 2). The build hands them to the test writer and the code writer with their task, and to the two goldfish that check style (Test Maintainability and Contract & Readability). No agent has style rules of its own.
* **Your rules file**: the build also looks for `AGENTS.md`, `CLAUDE.md`, or `GEMINI.md` at the repository root and in any folder between the root and the code being built (for example a subproject in a monorepo). It passes what it finds to the test writer, the Elephant implementing production code, the 5 test goldfish, and the 7 code goldfish.
* **What wins**: `design.md` wins over every rules file. Your rules file wins over the defaults wherever the two differ, whether it is stricter or looser. Where your file is silent, the defaults apply: to switch a default off, say so in your file (for example, "Private helpers need no doc comment").
* **Without a rules file**: the defaults apply as they are. Nothing is written into your repository.
* **Standalone audits**: `/sdd-egm-code-audit` and `/sdd-egm-test-audit` use the defaults and your rules file in the same way.

---

## 2. The Default Rules

To change these rules for your project, copy them into `AGENTS.md` at the root of your repository (or into `CLAUDE.md` or `GEMINI.md`, if that is the file your coding tool reads) and edit them:

```markdown
# Readable code and tests

These rules apply to every file in this repository, production code and tests
alike. They come on top of the language's standard style guide and the
formatter this repository uses.

## Names

- A name says what the value holds or what the function does, in this
  project's vocabulary.
- No placeholder names such as `data`, `res`, `tmp`, `val`, `obj` or `info`.
- No dropped vowels and no abbreviations (`cfg`, `msg`, `fm`, `dt`, `txn`),
  unless the design or an external interface uses that exact term.
- Single letters only as loop indexes.

## Doc comments

- Every module, class and function has a doc comment in the language's
  convention.
- For a public class or function, the doc comment says what it does and what a
  caller must know: inputs, result, and errors raised.
- For a private helper, one line that says what it does is enough.
- A doc comment that only repeats the name is not enough. Comments explain
  why; they never restate the code.

## Tests

- A test's name states the behavior and the expected outcome.
- Every test file has a module doc comment that says what it covers.
- Test classes, test methods, helpers and fixtures each get a one-line doc
  comment that says what they set up or check.
- Test data and local variables follow the naming rules above.
- One behavior per test. Split a test that checks several.
- Cover four or more similar cases with one table-driven test, not with
  copied test methods.
- Keep test helpers small: plain data and direct helpers before builder
  classes, and a shared helper module only when several test files need it.
- When the work follows a design document, a test class's doc comment names
  the goal or invariant it covers.

## Layout

- One job per file. When a file starts doing a second job, split it.
- Code used by more than one module lives in a shared module. Never copy a
  helper.
- Do not repeat a block of logic. Factor it into one function.
- Keep command-line entry points thin: parse arguments, call the library
  code, print the result.
- Keep functions short enough to read on one screen, and split the ones that
  are not.
```

---

## 3. What Else to Put in Your Rules File

Add rules that hold for every change in the repository:

| Topic | What to write down |
| :--- | :--- |
| **Folders** | Where source, tests, and shared helpers live. |
| **Test conventions** | The test runner, where fixtures go, what to fake and what to run for real. |
| **Libraries** | What is allowed, what is banned, and what to prefer. |
| **Commands** | How to build, test, lint, and format. |
| **Vocabulary** | The project's terms and the names to use for them in code. |

Leave out anything about a single feature (that belongs in `design.md`) and anything about how SDD-EGM itself runs. Every writer and goldfish reads the whole file, so keep it short.
