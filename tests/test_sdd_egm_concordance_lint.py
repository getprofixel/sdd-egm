# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for the agent tool checks in scripts/sdd_egm_concordance_lint.py.

Every plugin under harnesses/ ships its own copy of the linter, which checks
that plugin's tool names. The same tests run against each copy.

Runs with `python3 -m unittest discover -s tests -t .` or with pytest.
"""

from pathlib import Path
import tempfile
from typing import Sequence
import unittest

from tests import harness_plugins

GOLDFISH = "sdd_egm_code_auditor_example"
SYNTHESIZER = "sdd_egm_synthesizer_example"


def _agent(tools_block: str) -> str:
  """Returns an agent file whose frontmatter holds `tools_block`."""
  return (
      "---\n"
      "# Header comment.\n"
      "name: example\n"
      "model: inherit\n"
      f"{tools_block}"
      "description: Example agent.\n"
      "---\n"
      "\n"
      "# Body\n"
  )


def _block_list(tools: Sequence[str]) -> str:
  """Returns a `tools:` key holding `tools` as a YAML block list."""
  return "tools:\n" + "".join(f"- {tool}\n" for tool in tools)


class _ValidateAgentFrontmatterTests:
  """Tool checks of one plugin's linter. Subclasses name the harness."""

  HARNESS = ""
  # Tools a read-only Goldfish may declare, in the harness's own names.
  READ_ONLY_TOOLS: Sequence[str] = ()
  # A tool that a read-only Goldfish must not declare.
  FORBIDDEN_TOOL = ""

  @classmethod
  def setUpClass(cls) -> None:
    super().setUpClass()
    cls.lint = harness_plugins.load_script(
        cls.HARNESS, "sdd_egm_concordance_lint"
    )

  def test_accepts_read_only_goldfish_block_list(self) -> None:
    text = _agent(_block_list(self.READ_ONLY_TOOLS))
    self.assertEqual(self.lint.validate_agent_frontmatter(text, GOLDFISH), [])

  def test_accepts_exact_synthesizer_perimeter(self) -> None:
    items = "".join(f"  - {t}\n" for t in sorted(self.lint.SYNTHESIZER_TOOLS))
    text = _agent(f"tools:\n{items}")
    self.assertEqual(
        self.lint.validate_agent_frontmatter(text, SYNTHESIZER), []
    )

  def test_rejects_forbidden_goldfish_tool(self) -> None:
    text = _agent(_block_list([self.FORBIDDEN_TOOL, self.READ_ONLY_TOOLS[0]]))
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertEqual(len(errors), 1)
    self.assertIn(self.FORBIDDEN_TOOL, errors[0])

  def test_rejects_flow_list_that_would_hide_a_forbidden_tool(self) -> None:
    text = _agent(
        f"tools: [{self.FORBIDDEN_TOOL}, {self.READ_ONLY_TOOLS[0]}]\n"
    )
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(errors)
    self.assertIn("block list", errors[0])

  def test_rejects_quoted_item_that_would_hide_a_forbidden_tool(self) -> None:
    quoted = f'"{self.FORBIDDEN_TOOL}"'
    text = _agent(_block_list([quoted, self.READ_ONLY_TOOLS[0]]))
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(errors)
    self.assertIn(quoted, errors[0])

  def test_rejects_quoted_extra_synthesizer_tool(self) -> None:
    quoted = f'"{self.FORBIDDEN_TOOL}"'
    items = "".join(f"  - {t}\n" for t in sorted(self.lint.SYNTHESIZER_TOOLS))
    text = _agent(f"tools:\n{items}  - {quoted}\n")
    errors = self.lint.validate_agent_frontmatter(text, SYNTHESIZER)
    self.assertTrue(errors)
    self.assertIn(quoted, errors[0])

  def test_rejects_commented_item(self) -> None:
    commented = f"{self.FORBIDDEN_TOOL} # debug only"
    text = _agent(_block_list([commented]))
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(any(commented in e for e in errors))

  def test_rejects_comment_on_tools_key(self) -> None:
    text = _agent(f"tools: # read-only\n- {self.READ_ONLY_TOOLS[0]}\n")
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(any("block list" in e for e in errors))

  def test_rejects_missing_tools_key(self) -> None:
    for name in (GOLDFISH, SYNTHESIZER):
      with self.subTest(name=name):
        errors = self.lint.validate_agent_frontmatter(_agent(""), name)
        self.assertIn(f"{name}: Missing tools list.", errors)

  def test_rejects_repeated_tools_key(self) -> None:
    text = _agent(
        _block_list(self.READ_ONLY_TOOLS[:1])
        + _block_list(self.READ_ONLY_TOOLS[1:2])
    )
    errors = self.lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertIn(f"{GOLDFISH}: tools is declared 2 times.", errors)

  def test_other_agents_need_no_tools_key(self) -> None:
    errors = self.lint.validate_agent_frontmatter(
        _agent(""), "sdd_egm_spec_critic"
    )
    self.assertEqual(errors, [])

  def test_every_shipped_agent_passes(self) -> None:
    agents_dir = harness_plugins.plugin_root(self.HARNESS) / "agents"
    agent_files = sorted(agents_dir.glob("*.md"))
    self.assertTrue(agent_files)
    for agent_file in agent_files:
      with self.subTest(agent=agent_file.stem):
        text = agent_file.read_text(encoding="utf-8")
        self.assertEqual(
            self.lint.validate_agent_frontmatter(text, agent_file.stem), []
        )

  def test_spec_structure_accepts_unit_scenario_outline_with_examples(
      self,
  ) -> None:
    for examples_heading in ("Examples:", "* **Examples:**", "##### Examples:"):
      with self.subTest(examples_heading=examples_heading):
        spec = (
            "<!--\n"
            "sdd_cut_archetype: module\n"
            "sdd_spec_id: SPEC-slugify\n"
            "sdd_status: DRAFT\n"
            "-->\n\n"
            "# SPEC-slugify: Slugify\n\n"
            "### [ ] REQ-0001: Parameterized normalization\n"
            "* **Target File:** [slugify.py](file:///slugify.py)\n"
            "* **Test Tier:** unit\n"
            "* **CUJ:** CUJ-1\n\n"
            "#### Scenario Outline: Normalizes inputs\n"
            "* **GIVEN** the input string `<raw>`\n"
            "* **WHEN** `slugify(<raw>)` is called\n"
            "* **THEN** the call SHALL return `<expected>`\n\n"
            f"{examples_heading}\n\n"
            "| raw | expected |\n"
            "| :--- | :--- |\n"
            '| `"Hello World"` | `"hello-world"` |\n'
        )
        self.assertEqual(self.lint.validate_spec_structure(spec), [])

  def test_spec_structure_rejects_scenario_outline_without_examples_rows(
      self,
  ) -> None:
    missing_examples = (
        "### [ ] REQ-0001: Missing examples\n"
        "* **Target File:** [slugify.py](file:///slugify.py)\n"
        "* **Test Tier:** unit\n\n"
        "#### Scenario: Plain case\n"
        "* **GIVEN** an empty string\n"
        "* **WHEN** `slugify` is called\n"
        "* **THEN** it SHALL return `\"\"`\n\n"
        "#### Scenario Outline: Outline without table\n"
        "* **GIVEN** `<raw>`\n"
        "* **WHEN** `slugify` is called\n"
        "* **THEN** it SHALL return `<expected>`\n"
    )
    errors = self.lint.validate_spec_structure(missing_examples)
    self.assertTrue(any("Examples:" in err for err in errors), errors)

    empty_table = (
        missing_examples
        + "\nExamples:\n| raw | expected |\n| --- | --- |\n"
    )
    empty_errors = self.lint.validate_spec_structure(empty_table)
    self.assertTrue(
        any("at least one data row" in err for err in empty_errors),
        empty_errors,
    )

  def test_spec_structure_rejects_scenario_outline_on_non_unit_tiers(
      self,
  ) -> None:
    for tier in ("eval", "probe", "linter"):
      with self.subTest(tier=tier):
        extra = ""
        if tier == "eval":
          extra = (
              "* **Eval Harness:** [tests/eval/eval_s.py]"
              "(file:///tests/eval/eval_s.py)\n"
              "* **Grading Method:** Deterministic Tool-Call Check\n"
          )
        spec = (
            "### [ ] REQ-0001: Non-unit outline\n"
            "* **Target File:** [slugify.py](file:///slugify.py)\n"
            f"* **Test Tier:** {tier}\n"
            f"{extra}\n"
            "#### Scenario Outline: Disallowed outline\n"
            "* **GIVEN** `<raw>`\n"
            "* **WHEN** evaluated\n"
            "* **THEN** it SHALL return `<expected>`\n\n"
            "Examples:\n"
            "| raw | expected |\n"
            "| --- | --- |\n"
            "| a | b |\n"
        )
        errors = self.lint.validate_spec_structure(spec)
        self.assertTrue(
            any("only permitted on 'Test Tier: unit'" in err for err in errors),
            errors,
        )


class AntigravityValidateAgentFrontmatterTest(
    _ValidateAgentFrontmatterTests, unittest.TestCase
):
  HARNESS = "antigravity"
  READ_ONLY_TOOLS = ("grep_search", "send_message", "view_file")
  FORBIDDEN_TOOL = "run_command"


class ClaudeCodeValidateAgentFrontmatterTest(
    _ValidateAgentFrontmatterTests, unittest.TestCase
):
  HARNESS = "claude-code"
  READ_ONLY_TOOLS = ("Glob", "Grep", "Read")
  FORBIDDEN_TOOL = "Bash"


class CodexValidateAgentFrontmatterTest(
    _ValidateAgentFrontmatterTests, unittest.TestCase
):
  HARNESS = "codex"
  READ_ONLY_TOOLS = ("exec_command", "web_search")
  FORBIDDEN_TOOL = "apply_patch"

  def test_lint_document_validates_abs_path_links_inside_docroot(self) -> None:
    with tempfile.TemporaryDirectory() as raw:
      ws = Path(raw).resolve()
      (ws / ".git").mkdir()
      (ws / "src").mkdir()
      target_py = ws / "src" / "widget.py"
      target_py.write_text("x = 1\n", encoding="utf-8")
      spaced_dir = ws / "My Project"
      spaced_dir.mkdir()
      spaced_doc = spaced_dir / "My Report.md"
      spaced_doc.write_text("# Report\n", encoding="utf-8")
      design = ws / "docs" / "openspec" / "specs" / "w" / "design.md"
      design.parent.mkdir(parents=True)

      design.write_text(
          f"See [widget.py]({target_py.as_posix()}),"
          f" [line]({target_py.as_posix()}:12),"
          f" [col]({target_py.as_posix()}:12:4), and"
          f" [My Report.md](<{spaced_doc.as_posix()}:3>).\n",
          encoding="utf-8",
      )
      self.assertEqual(self.lint.lint_document(design), 0)

      design.write_text(
          f"See [missing.py]({(ws / 'src' / 'missing.py').as_posix()}:12).\n",
          encoding="utf-8",
      )
      self.assertEqual(self.lint.lint_document(design), 1)

      design.write_text("See [outside](</etc/hosts:1>).\n", encoding="utf-8")
      self.assertEqual(self.lint.lint_document(design), 1)


if __name__ == "__main__":
  unittest.main()
