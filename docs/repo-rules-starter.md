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

# Repository Rules File (`AGENTS.md`): Starter for Readable Code, Tests & Layout

`/sdd-egm-build` passes your repository's own rules file to every agent it starts, so the code and tests it writes follow your conventions from the first draft. This page explains how the build uses the file and gives you a starter to copy.

* **Build workflow**: [**Developer Workflows**](developer-workflows.md) · **What each goldfish checks**: [**Technical Reference (`reference.md`)**](reference.md) · **Errors**: **Troubleshooting** ([Antigravity](../harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](../harnesses/claude-code/docs/troubleshooting.md) · [Codex](../harnesses/codex/docs/troubleshooting.md))

> **Typing the commands:** This page writes each command in its short form, such as `/sdd-egm-build`. Antigravity takes it as written. Claude Code puts the plugin name in front: `/sdd-egm:sdd-egm-build`. Codex invokes it with `$sdd-egm-build` (or run `/skills` to pick it from the skills menu).

---

## 1. How the Build Uses It

* **What it looks for**: `AGENTS.md`, `CLAUDE.md`, or `GEMINI.md` at the repository root, and in any folder between the root and the code being built (for example a subproject in a monorepo).
* **Who reads it**: the test writer, the code writer, the 4 test goldfish, and the 7 code goldfish. The writers follow it; the goldfish hold the result to it.
* **What wins**: `design.md` wins over the rules file. The rules file wins over the goldfish's built-in checks for names and doc comments, whether it is stricter or looser.
* **Without one**: the build still runs. Two goldfish (Test Maintainability and Contract & Readability) apply built-in checks for names and doc comments, and what they flag goes back to the writer for a fix. The starter's layout rules have no such fallback, and nothing creates the file for you: copy the starter below.
* **Standalone audits**: `/sdd-egm-code-audit` and `/sdd-egm-test-audit` pass the file to the goldfish in the same way.

---

## 2. Starter File

Copy this into `AGENTS.md` at the root of your repository (or into `CLAUDE.md` or `GEMINI.md`, if that is the file your coding tool reads) and edit it to fit your project. It covers names, doc comments, tests, and file layout:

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

## Layout

- One job per file. When a file starts doing a second job, split it.
- Code used by more than one module lives in a shared module. Never copy a
  helper.
- Keep command-line entry points thin: parse arguments, call the library
  code, print the result.
- Keep functions short enough to read on one screen, and split the ones that
  are not.
```

---

## 3. What Else to Put in It

Add rules that hold for every change in the repository:

| Topic | What to write down |
| :--- | :--- |
| **Folders** | Where source, tests, and shared helpers live. |
| **Test conventions** | The test runner, where fixtures go, what to fake and what to run for real. |
| **Libraries** | What is allowed, what is banned, and what to prefer. |
| **Commands** | How to build, test, lint, and format. |
| **Vocabulary** | The project's terms and the names to use for them in code. |

Leave out anything about a single feature (that belongs in `design.md`) and anything about how SDD-EGM itself runs. Every writer and goldfish reads the whole file, so keep it short.
