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

Runs with `python3 -m unittest discover -s tests -t .` or with pytest.
"""

from pathlib import Path
import unittest

from scripts import sdd_egm_concordance_lint as lint

REPO_ROOT = Path(__file__).resolve().parent.parent

GOLDFISH = "sdd_egm_code_auditor_example"
SYNTHESIZER = "sdd_egm_synthesizer_example"


def _agent(tools_block: str) -> str:
  """Returns an agent file whose frontmatter holds `tools_block`."""
  return (
      "---\n"
      "# Copyright header comment.\n"
      "name: example\n"
      "model: inherit\n"
      f"{tools_block}"
      "hidden: true\n"
      "---\n"
      "\n"
      "# Body\n"
  )


class ValidateAgentFrontmatterTest(unittest.TestCase):

  def test_accepts_read_only_goldfish_block_list(self) -> None:
    text = _agent("tools:\n- grep_search\n- send_message\n- view_file\n")
    self.assertEqual(lint.validate_agent_frontmatter(text, GOLDFISH), [])

  def test_accepts_exact_synthesizer_perimeter(self) -> None:
    items = "".join(f"  - {t}\n" for t in sorted(lint.SYNTHESIZER_TOOLS))
    text = _agent(f"tools:\n{items}")
    self.assertEqual(lint.validate_agent_frontmatter(text, SYNTHESIZER), [])

  def test_rejects_forbidden_goldfish_tool(self) -> None:
    text = _agent("tools:\n- run_command\n- send_message\n")
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertEqual(len(errors), 1)
    self.assertIn("run_command", errors[0])

  def test_rejects_flow_list_that_would_hide_a_forbidden_tool(self) -> None:
    text = _agent("tools: [run_command, send_message]\n")
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(errors)
    self.assertIn("block list", errors[0])

  def test_rejects_quoted_item_that_would_hide_a_forbidden_tool(self) -> None:
    text = _agent('tools:\n- "run_command"\n- send_message\n')
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(errors)
    self.assertIn('"run_command"', errors[0])

  def test_rejects_quoted_extra_synthesizer_tool(self) -> None:
    items = "".join(f"  - {t}\n" for t in sorted(lint.SYNTHESIZER_TOOLS))
    text = _agent(f'tools:\n{items}  - "run_command"\n')
    errors = lint.validate_agent_frontmatter(text, SYNTHESIZER)
    self.assertTrue(errors)
    self.assertIn('"run_command"', errors[0])

  def test_rejects_commented_item(self) -> None:
    text = _agent("tools:\n- run_command # debug only\n")
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(any("run_command # debug only" in e for e in errors))

  def test_rejects_comment_on_tools_key(self) -> None:
    text = _agent("tools: # read-only\n- view_file\n")
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertTrue(any("block list" in e for e in errors))

  def test_rejects_missing_tools_key(self) -> None:
    for name in (GOLDFISH, SYNTHESIZER):
      with self.subTest(name=name):
        errors = lint.validate_agent_frontmatter(_agent(""), name)
        self.assertIn(f"{name}: Missing tools list.", errors)

  def test_rejects_repeated_tools_key(self) -> None:
    text = _agent("tools:\n- view_file\ntools:\n- send_message\n")
    errors = lint.validate_agent_frontmatter(text, GOLDFISH)
    self.assertIn(f"{GOLDFISH}: tools is declared 2 times.", errors)

  def test_other_agents_need_no_tools_key(self) -> None:
    errors = lint.validate_agent_frontmatter(_agent(""), "sdd_egm_spec_critic")
    self.assertEqual(errors, [])

  def test_every_shipped_agent_passes(self) -> None:
    agent_files = sorted((REPO_ROOT / "agents").glob("*.md"))
    self.assertTrue(agent_files)
    for agent_file in agent_files:
      with self.subTest(agent=agent_file.stem):
        text = agent_file.read_text(encoding="utf-8")
        self.assertEqual(
            lint.validate_agent_frontmatter(text, agent_file.stem), []
        )


if __name__ == "__main__":
  unittest.main()
