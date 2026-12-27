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

"""Cross-host contracts for SDD-EGM's prompts, not live agent behavior.

Compare the shared rules rather than whole files: tool calls, permissions,
model routing and installation instructions are intentionally host-specific.
"""

import json
import re
import unittest

from tests import harness_plugins


_BUILD = "skills/sdd-egm-build"
_WORKERS = f"{_BUILD}/references/procedural.md"
_SYNTHESIZERS = ("architect", "review", "code_critic", "test_audit")
_REVIEWER = re.compile(r"\bsdd_egm_(?:gb|gr|code_auditor)_[a-z_]+\b")


def _read(host: str, path: str) -> str:
  return (harness_plugins.plugin_root(host) / path).read_text(encoding="utf-8")


class HarnessParityTest(unittest.TestCase):

  def _shared_rule(self, path: str, label: str) -> str:
    """Each named policy has one definition per host; ignore whitespace."""
    first, *others = harness_plugins.HARNESSES

    def extract(host: str) -> str:
      marker = f"**{label}**:"
      text = _read(host, path)
      self.assertEqual(text.count(marker), 1, f"{host}/{path}: {label}")
      line = text.split(marker)[1].splitlines()[0]
      return " ".join(line.split())

    expected = extract(first)
    self.assertTrue(expected, label)
    for host in others:
      self.assertEqual(extract(host), expected, f"{host}/{path}: {label}")
    return expected

  def test_reviewer_pool_refills_without_a_batch_barrier(self) -> None:
    for name in _SYNTHESIZERS:
      path = f"agents/sdd_egm_synthesizer_{name}.md"
      with self.subTest(synthesizer=name):
        rule = self._shared_rule(path, "Rolling review")
        self.assertIn("up to four slots", rule)
        self.assertIn("immediately refill", rule)
        self.assertIn("cannot deliver individual completions", rule)
        self.assertIn("timeout never frees a slot", rule)
        self.assertIn("role and shard exactly once", rule)
        for host in harness_plugins.HARNESSES:
          self.assertNotIn("before launching the next batch", _read(host, path))

  def test_same_reviewer_coverage_per_swarm(self) -> None:
    assignments = {}
    for host in harness_plugins.HARNESSES:
      agents = harness_plugins.plugin_root(host) / "agents"
      reviewers = {
          p.stem for p in agents.glob("*.md") if _REVIEWER.fullmatch(p.stem)
      }
      assigned = []
      for name in _SYNTHESIZERS:
        path = f"agents/sdd_egm_synthesizer_{name}.md"
        # Exclude host-specific model routing lists above the role body.
        body = _read(host, path).split("<role>", 1)[1].replace("-", "_")
        roster = set(_REVIEWER.findall(body))
        with self.subTest(host=host, synthesizer=name):
          self.assertTrue(roster)
          self.assertEqual(roster, assignments.setdefault(name, roster))
        assigned.extend(roster)
      self.assertCountEqual(assigned, reviewers, host)

  def test_shared_review_severity_criteria(self) -> None:
    first, *others = harness_plugins.HARNESSES
    for agent in (harness_plugins.plugin_root(first) / "agents").glob("*.md"):
      if not _REVIEWER.fullmatch(agent.stem):
        continue
      path = f"agents/{agent.name}"
      expected = self._criteria(first, path)
      self.assertTrue(expected, path)
      for host in others:
        with self.subTest(host=host, reviewer=agent.stem):
          self.assertEqual(self._criteria(host, path), expected)

  def _criteria(self, host: str, path: str) -> list[str]:
    text = _read(host, path)
    if path.endswith("_eval_rigor.md"):
      # Eval rigor expresses its requirements in a policy matrix.
      return [line for line in text.splitlines() if line.startswith("|")]
    if host == "codex" and path.endswith("_agentic_security.md"):
      # Codex uses a restricted shell even for read-only inspection.
      text = text.replace(
          "granting mutating, orchestration, or unauthorized shell tools",
          "granting shell or unconstrained write tools",
      )
    return re.findall(r"^\* [🔴🟡🟢] \*\*.*$", text, re.MULTILINE)

  def test_unavailable_research_is_a_coverage_note(self) -> None:
    path = "agents/sdd_egm_gb_algorithm.md"
    rule = self._shared_rule(path, "Research coverage")
    self.assertIn("Coverage note:", rule)
    self.assertIn("first principles", rule)
    for host in harness_plugins.HARNESSES:
      self.assertNotIn("research unfulfilled", _read(host, path).lower())
    self._shared_rule(
        "agents/sdd_egm_synthesizer_architect.md", "Research coverage"
    )

  def test_walkthrough_questions_include_decision_context(self) -> None:
    for name in ("architect-review", "review", "build"):
      with self.subTest(skill=name):
        path = f"skills/sdd-egm-{name}/SKILL.md"
        question = self._shared_rule(path, "Self-contained question")
        for field in ("ID", "severity", "lens", "recommendation", "rationale"):
          self.assertIn(field, question)
        self.assertIn("Quote or paraphrase", question)
        if name == "build":
          self.assertIn("code and test changes", question)
        else:
          self.assertIn("exact proposed edit", question)
          self._shared_rule(path, "Initial triage")

  def test_worker_reuse_and_fresh_fallback(self) -> None:
    build = f"{_BUILD}/SKILL.md"
    rule = self._shared_rule(build, "Worker lifecycle")
    self.assertIn("reuse Red", rule)
    self.assertIn("Green for Step 4", rule)
    self.assertIn("Start fresh for Step 5", rule)
    self._shared_rule(build, "Single writer")
    self._shared_rule(_WORKERS, "Same-worker repair")
    fallback = self._shared_rule(_WORKERS, "Fresh fallback")
    self.assertIn("no write is pending", fallback)
    self.assertIn("Exact Error Trace", self._shared_rule(_WORKERS, "Handover"))
    tools = {
        "antigravity": ("send_message",),
        "claude-code": ("SendMessage",),
        "codex": ("send_input", "followup_task"),
    }
    for host in harness_plugins.HARNESSES:
      with self.subTest(host=host):
        protocol, steps = _read(host, _WORKERS).split("## Step 2:", 1)
        for tool in tools[host]:
          self.assertIn(f"`{tool}`", protocol)
        red, later = steps.split("## Step 4:", 1)
        green, repairs = later.split("## Step 5:", 1)
        self.assertIn("red_worker_id", red.split("## Step 3:")[1])
        self.assertIn("reuse `red_worker_id`", _read(host, build))
        offline, live = green.split("4. **Step 4b", 1)
        self.assertIn("green_worker_id", offline.split("3. **Step 4a")[1])
        self.assertIn("green_worker_id", live)
        self.assertNotIn("spawns a fresh", red + green)
        self.assertIn("one **fresh**", repairs)

  def test_remediation_request_and_reply_contracts(self) -> None:
    for role in ("architect", "design"):
      path = f"agents/sdd_egm_remediator_{role}.md"
      expected = None
      for host in harness_plugins.HARNESSES:
        blocks = re.findall(
            r"^ *```json\s*\n(.*?)\n *```", _read(host, path), re.M | re.S
        )
        with self.subTest(host=host, role=role):
          self.assertEqual(len(blocks), 2)
          schemas = [json.loads(block) for block in blocks]
          if expected is None:
            expected = schemas
          self.assertEqual(schemas, expected)


if __name__ == "__main__":
  unittest.main()
