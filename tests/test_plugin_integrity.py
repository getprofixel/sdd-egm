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

"""Integrity checks across all harness plugins: manifests, agents, skills, docs.

Runs with `python3 -m unittest discover -s tests -t .` or with pytest.
"""

from __future__ import annotations

import re
import tomllib
from typing import Dict, FrozenSet, List, Tuple
import unittest

from tests import harness_plugins

_ALLOWED_TOOLS: Dict[str, FrozenSet[str]] = {
    "antigravity": frozenset({
        "find_by_name",
        "grep_search",
        "invoke_subagent",
        "list_dir",
        "manage_subagents",
        "read_url_content",
        "replace_file_content",
        "run_command",
        "search_web",
        "send_message",
        "view_file",
        "write_to_file",
    }),
    "claude-code": frozenset({
        "Agent",
        "Bash",
        "Edit",
        "Glob",
        "Grep",
        "Read",
        "WebFetch",
        "WebSearch",
        "Write",
    }),
    "codex": frozenset({
        "apply_patch",
        "close_agent",
        "exec_command",
        "spawn_agent",
        "wait_agent",
        "web_search",
    }),
}

_REMEDIATOR_TOOLS: Dict[str, FrozenSet[str]] = {
    "antigravity": frozenset({
        "find_by_name",
        "grep_search",
        "list_dir",
        "replace_file_content",
        "send_message",
        "view_file",
    }),
    "claude-code": frozenset({"Edit", "Glob", "Grep", "Read"}),
    "codex": frozenset({"apply_patch", "exec_command"}),
}

_WEB_TOOLS: Dict[str, FrozenSet[str]] = {
    "antigravity": frozenset({"search_web", "read_url_content"}),
    "claude-code": frozenset({"WebSearch", "WebFetch"}),
    "codex": frozenset({"web_search"}),
}

_ALLOWLIST_RE = re.compile(r"\b(?:python\.org|pypa\.io)\b")
_SKILL_BYTE_CAP = {
    "antigravity": 23500,
    "claude-code": 24576,
    "codex": 24576,
}

_BANNED_TOKEN_REGEXES: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("Rule 8 format", re.compile(r"Rule 8 format")),
    (
        "Stage 1 Abstraction Boundary",
        re.compile(r"Stage 1 Abstraction Boundary"),
    ),
    ("* **Eval Harness:**", re.compile(r"\*\s+\*\*Eval Harness:\*\*")),
    ("* **Grading Method:**", re.compile(r"\*\s+\*\*Grading Method:\*\*")),
    ("* **Test Tier:**", re.compile(r"\*\s+\*\*Test Tier:\*\*")),
    ("* **THEN**", re.compile(r"\*\s+\*\*THEN\*\*")),
    ("WorkspaceID", re.compile(r"\bWorkspaceID\b")),
    ("a acyclic", re.compile(r"\ba acyclic\b")),
    ("hermetic*", re.compile(r"\bhermetic\w*\b", re.IGNORECASE)),
    ("LaTeX $$", re.compile(r"\$\$")),
    ("sdd_status: EVAL_PENDING", re.compile(r"sdd_status:\s*EVAL_PENDING")),
    ("parenthetical INV leak", re.compile(r"\(`?INV-[0-9]+`?\)")),
    ("parenthetical (INV-3, RSK-040)", re.compile(r"\(INV-3,\s*RSK-040\)")),
    (
        "parenthetical Validation (RSK-014)",
        re.compile(r"Validation \(RSK-014\)"),
    ),
    (
        "removed build track ref",
        re.compile(r"\b(?:module|container-service)\.md\b"),
    ),
    (
        "internal Gemini Next model",
        re.compile(r"\bGemini (?:Pro|Flash) Next\b", re.IGNORECASE),
    ),
)


def _parse_agent_frontmatter(
    text: str,
) -> Tuple[Dict[str, str], List[str], str]:
  """Returns (scalar_fields, tools_list, body) from an agent markdown file."""
  match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.DOTALL)
  if not match:
    raise AssertionError("Missing YAML frontmatter delimiters")
  fm_raw, body = match.group(1), match.group(2)
  scalars: Dict[str, str] = {}
  tools: List[str] = []
  in_tools = False
  for line in fm_raw.splitlines():
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
      continue
    if re.match(r"^tools\s*:", line):
      in_tools = True
      continue
    if in_tools:
      if re.match(r"^[A-Za-z0-9_]+\s*:", line):
        in_tools = False
      else:
        item = re.match(r"^-\s+([A-Za-z0-9_]+)$", stripped)
        if item:
          tools.append(item.group(1))
          continue
    kv = re.match(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$", line)
    if kv:
      scalars[kv.group(1)] = kv.group(2).strip().strip("'\"")
  return scalars, tools, body


class _PluginIntegrityTests:
  """Structural hygiene assertions for one harness plugin."""

  HARNESS = ""

  @classmethod
  def setUpClass(cls) -> None:
    super().setUpClass()
    cls.plugin_root = harness_plugins.plugin_root(cls.HARNESS)
    cls.lint = harness_plugins.load_script(
        cls.HARNESS, "sdd_egm_concordance_lint"
    )

  def test_agent_frontmatter_tools_and_allowlist_hygiene(self) -> None:
    agent_files = sorted((self.plugin_root / "agents").glob("*.md"))
    self.assertGreater(len(agent_files), 0)
    allowed = _ALLOWED_TOOLS[self.HARNESS]
    remediator_tools = _REMEDIATOR_TOOLS[self.HARNESS]
    web_tools = _WEB_TOOLS[self.HARNESS]
    expected_sep = "-" if self.HARNESS == "claude-code" else "_"

    for path in agent_files:
      with self.subTest(agent=path.name):
        text = path.read_text(encoding="utf-8")
        self.assertEqual(
            self.lint.validate_agent_frontmatter(text, path.stem),
            [],
            f"Frontmatter perimeter failure in {path.name}",
        )
        scalars, tools, body = _parse_agent_frontmatter(text)
        expected_name = path.stem.replace("_", expected_sep)
        self.assertEqual(scalars.get("name"), expected_name, path.name)
        self.assertTrue(
            scalars.get("description"), f"Empty description in {path.name}"
        )
        if self.HARNESS == "claude-code":
          self.assertIn(
              scalars.get("model"),
              {"inherit", "sonnet"},
              f"Expected model: inherit or sonnet in {path.name}",
          )
        else:
          self.assertNotIn(
              "model",
              scalars,
              f"{self.HARNESS}/{path.name} sets frontmatter model:",
          )
        unknown = set(tools) - allowed
        self.assertEqual(
            unknown, set(), f"Unknown tools {unknown} in {path.name}"
        )

        if path.stem.startswith("sdd_egm_remediator_"):
          self.assertEqual(
              set(tools),
              remediator_tools,
              f"Unexpected tool set in {path.name}: {tools}",
          )

        has_web = bool(set(tools) & web_tools)
        has_allowlist = bool(_ALLOWLIST_RE.search(body))
        self.assertEqual(
            has_web,
            has_allowlist,
            f"{path.name}: web_tools={has_web} vs"
            f" allowlist_in_body={has_allowlist}",
        )

  def test_deleted_directories_and_files_removed(self) -> None:
    profiles_dir = self.plugin_root / "profiles"
    self.assertEqual(
        list(profiles_dir.rglob("*")) if profiles_dir.exists() else [],
        [],
        "Expected zero files under profiles/",
    )
    refs_dir = (
        self.plugin_root
        / harness_plugins.skill_relpath(self.HARNESS, "build", "references")
    )
    self.assertFalse((refs_dir / "module.md").exists())
    self.assertFalse((refs_dir / "container-service.md").exists())
    self.assertTrue((refs_dir / "procedural.md").is_file())

  def test_skill_byte_budget(self) -> None:
    skill_files = sorted((self.plugin_root / "skills").glob("*/SKILL.md"))
    self.assertGreater(len(skill_files), 0)
    cap = _SKILL_BYTE_CAP[self.HARNESS]
    for path in skill_files:
      raw_bytes = len(path.read_bytes())
      self.assertLessEqual(
          raw_bytes,
          cap,
          f"{path.parent.name}/SKILL.md size {raw_bytes} > {cap}",
      )

  def test_green_implementer_hides_test_lock_command(self) -> None:
    green_text = (
        self.plugin_root / "agents" / "sdd_egm_green_implementer.md"
    ).read_text(encoding="utf-8")
    self.assertNotIn("sdd_egm_test_lock", green_text)
    self.assertNotIn("--lock-file", green_text)

  def test_cross_references_exist(self) -> None:
    known_agents = {p.stem for p in (self.plugin_root / "agents").glob("*.md")}
    ref_re = re.compile(r"skills/[a-z0-9-]+/references/[a-zA-Z0-9_-]+\.md")
    script_re = re.compile(r"scripts/sdd_egm_[a-z0-9_]+\.py")
    agent_re = re.compile(
        r"\b(sdd_egm_(?:gb|gr|code_auditor|synthesizer|remediator|red_implementer|green_implementer)[a-z0-9_]*)\b"
    )

    for folder in ("skills", "agents", "docs"):
      for path in sorted((self.plugin_root / folder).rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for ref in ref_re.findall(text):
          self.assertTrue(
              (self.plugin_root / ref).is_file(),
              f"{path.relative_to(self.plugin_root)} references missing {ref}",
          )
        for script in script_re.findall(text):
          self.assertTrue(
              (self.plugin_root / script).is_file(),
              f"{path.relative_to(self.plugin_root)} references missing"
              f" {script}",
          )
        for agent_id in agent_re.findall(text):
          self.assertIn(
              agent_id,
              known_agents,
              f"{path.relative_to(self.plugin_root)} references unknown agent"
              f" {agent_id}",
          )
        if folder in ("skills", "docs"):
          self.assertNotIn(
              "profiles/",
              text,
              f"{path.relative_to(self.plugin_root)} references removed"
              " profiles/",
          )

  def test_no_banned_stale_tokens(self) -> None:
    for folder in ("skills", "agents", "docs"):
      for path in sorted((self.plugin_root / folder).rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(self.plugin_root)
        for label, rx in _BANNED_TOKEN_REGEXES:
          self.assertIsNone(
              rx.search(text),
              f"Stale token {label!r} found in {self.HARNESS}/{rel}",
          )

    for rel in (
        harness_plugins.skill_relpath(self.HARNESS, "review", "SKILL.md"),
        "agents/sdd_egm_remediator_design.md",
    ):
      self.assertNotIn(
          "DEFERRED_TO_CUT",
          (self.plugin_root / rel).read_text(encoding="utf-8"),
          f"Stale DEFERRED_TO_CUT found in {self.HARNESS}/{rel}",
      )


class RootDocsIntegrityTest(unittest.TestCase):
  """Ensures shared root docs do not reference removed profiles/ files."""

  def test_root_docs_do_not_reference_removed_profiles(self) -> None:
    for path in sorted((harness_plugins.REPO_ROOT / "docs").glob("*.md")):
      text = path.read_text(encoding="utf-8")
      self.assertNotIn(
          "profiles/",
          text,
          f"{path.relative_to(harness_plugins.REPO_ROOT)} references removed"
          " profiles/",
      )
      self.assertNotIn(
          "BaseGoldfishProfile",
          text,
          f"{path.relative_to(harness_plugins.REPO_ROOT)} references removed"
          " BaseGoldfishProfile",
      )


class AntigravityIntegrityTest(_PluginIntegrityTests, unittest.TestCase):
  HARNESS = "antigravity"

  def test_caller_model_selection_uses_external_gemini_pins(self) -> None:
    synthesizers = (
        "sdd_egm_synthesizer_architect.md",
        "sdd_egm_synthesizer_review.md",
        "sdd_egm_synthesizer_test_audit.md",
        "sdd_egm_synthesizer_code_critic.md",
    )
    for name in synthesizers:
      text = (self.plugin_root / "agents" / name).read_text(encoding="utf-8")
      with self.subTest(synthesizer=name):
        self.assertIn('Model: "Gemini Neon (XHigh)"', text)
        self.assertIn('Model: "Gemini Helium (High)"', text)
        self.assertIn('"inherit"', text)
        self.assertIn('"flash"', text)

    synth_skills = (
        "sdd-egm-architect-review",
        "sdd-egm-review",
        "sdd-egm-build",
        "sdd-egm-test-audit",
        "sdd-egm-code-audit",
    )
    for skill in synth_skills:
      text = (
          self.plugin_root / "skills" / skill / "SKILL.md"
      ).read_text(encoding="utf-8")
      with self.subTest(skill=skill):
        self.assertIn('Model: "Gemini Helium (XHigh)"', text)
        self.assertIn('"Gemini Neon (XHigh)"', text)
        self.assertIn('"inherit"', text)

    for skill in ("sdd-egm-architect-review", "sdd-egm-review"):
      text = (
          self.plugin_root / "skills" / skill / "SKILL.md"
      ).read_text(encoding="utf-8")
      with self.subTest(remediator_skill=skill):
        self.assertIn('"flash"', text)
        self.assertNotIn('Model: "flash"', text)

    build_text = (
        self.plugin_root / "skills" / "sdd-egm-build" / "SKILL.md"
    ).read_text(encoding="utf-8")
    self.assertIn('Model: "Gemini Neon (XHigh)"', build_text)


_DISPATCH_SKILLS = (
    "architect-review",
    "review",
    "build",
    "test-audit",
    "code-audit",
)

# Codex routes the two code-security lenses onto its lighter model tier
# (gpt-6.2-sol High) while Claude Code keeps them on the heavy tier.
_CODEX_LIGHTER_SECURITY_ROLES = frozenset({
    "sdd_egm_code_auditor_security",
    "sdd_egm_code_auditor_agentic_security",
})


def _dispatch_files(host: str):
  """Yields both direct skill callers and nested reviewer coordinators."""
  root = harness_plugins.plugin_root(host)
  for skill in _DISPATCH_SKILLS:
    yield root / harness_plugins.skill_relpath(host, skill, "SKILL.md")
  yield from (root / "agents").glob("sdd_egm_synthesizer_*.md")


class WalkthroughQueueTest(unittest.TestCase):
  """Check caller/worker contracts for both kinds of interactive review."""

  def test_pipelined_walkthroughs_share_one_writer_protocol(self) -> None:
    protocols = set()
    for host in ("antigravity", "claude-code", "codex"):
      plugin = harness_plugins.plugin_root(host)
      for skill in ("review", "architect-review"):
        with self.subTest(host=host, skill=skill):
          text = (
              plugin / harness_plugins.skill_relpath(host, skill, "SKILL.md")
          ).read_text(encoding="utf-8")
          self.assertNotIn("Sequential Walkthrough", text)
          self.assertNotIn("without buffering", text)
          self.assertNotIn("wait for its `TurnAcknowledgment`", text)
          start = text.index("**Pipelined Walkthrough (one writer")
          protocol = text[start:].split("\n\n", 1)[0]
          protocols.add(protocol)
          for phrase in (
              "N_in_flight <= 1",
              "in confirmation order",
              "neither paused nor blocked",
              "all queued records into one `MUTATE`",
              "next independent question",
              "background interaction is unavailable",
              "matching `batch_id`",
              "all finding IDs exactly once in order",
              "freeze questions and dispatch",
              "Never replay saved edits",
              "verify_only: true",
              "retry only the unapplied portion",
          ):
            self.assertIn(phrase, protocol)
          drain = text.index("Require an empty queue", start)
          self.assertIn('`action: "FINALIZE"`', text[drain:])
          self.assertIn("Await final `SUCCESS`", text[drain:])
          launch = text[text.index("### Stage 4:"):start]
          if host == "antigravity":
            self.assertIn("`send_message`", launch)
          else:
            self.assertIn("Launch a fresh", launch)
            self.assertIn("Match its final reply to this launch", text)
    self.assertEqual(len(protocols), 1)

  def test_remediators_validate_and_acknowledge_the_whole_batch(self) -> None:
    for host in ("antigravity", "claude-code", "codex"):
      agents = harness_plugins.plugin_root(host) / "agents"
      for role in ("design", "architect"):
        with self.subTest(host=host, role=role):
          path = agents / f"sdd_egm_remediator_{role}.md"
          text = path.read_text(encoding="utf-8")
          payload, reply = text.split("Turn Acknowledgment Response\n", 1)
          self.assertIn('"batch_id":', payload)
          self.assertIn('"batch_id":', reply)
          self.assertIn("zero writes for the entire batch", payload)
          self.assertIn("verify_only: true", payload)
          self.assertIn("Make no edits", payload)
          self.assertIn("independent conflicts in memory", payload)
          self.assertIn("queued walkthrough decisions", payload)
          self.assertIn("ordered list of all IDs exactly once", reply)
          self.assertIn("never a partial ACK", reply)
          self.assertNotIn("contains a single decision record", payload)


class ReviewDispatchTest(unittest.TestCase):
  """Checks the instructions at both hops, not a live host's behavior."""

  def test_synthesizer_routing_is_guarded_at_both_hops(self) -> None:
    """Every caller sends one route; heavy retries cannot drop the pair."""
    for host in ("claude-code", "codex"):
      plugin = harness_plugins.plugin_root(host)
      dispatches_by_effort: Dict[str, set[str]] = {"high": set(), "medium": set()}
      for name in _DISPATCH_SKILLS:
        expected_effort = "high" if name == "architect-review" else "medium"
        path = plugin / harness_plugins.skill_relpath(host, name, "SKILL.md")
        with self.subTest(host=host, skill=name):
          text = path.read_text(encoding="utf-8")
          (guard,) = re.findall(r"\*\*Synthesizers only\*\*: (.*)$", text, re.M)
          dispatches_by_effort[expected_effort].add(guard)
          self.assertIn("exact current main model ID and active effort", guard)
          self.assertIn("both levels", guard)
          self.assertIn("If uncertain, stale or unsupported, inherit", guard)
          self.assertIn("HeavyRoute: inherit", guard)
          self.assertIn("HeavyRoute: restore <id> <effort>", guard)
          self.assertIn("pre-launch incompatibility only", guard)
          self.assertIn("default route and no synthesizer overrides", guard)
          self.assertIn("only supported lighter-reviewer settings", guard)
          if host == "claude-code":
            self.assertIn("${CLAUDE_EFFORT}", guard)
            self.assertIn("`model: sonnet`, `effort: xhigh`", guard)
            self.assertIn(f"HeavyRoute: restore opus {expected_effort}", guard)
          else:
            self.assertIn("tools.codex_settings__list({})", guard)
            self.assertIn("both listed model/effort pairs", guard)
            self.assertNotIn("codex_settings__update", text)
            self.assertIn("`reasoning_effort: xhigh`", guard)
            self.assertIn(
                f"HeavyRoute: restore <id> {expected_effort}", guard
            )
      for effort_level, guards in dispatches_by_effort.items():
        self.assertEqual(len(guards), 1, f"{host}/{effort_level}")

      for path in (plugin / "agents").glob("sdd_egm_synthesizer_*.md"):
        with self.subTest(host=host, agent=path.name):
          rules = path.read_text(encoding="utf-8").split("<role>", 1)[0]
          self.assertIn("never reviewed content", rules)
          self.assertIn("every shard and retry", rules)
          self.assertIn("exactly one valid `HeavyRoute`", rules)
          self.assertIn("stop before dispatch", rules)
          self.assertIn("`HeavyRoute: inherit` means omit `model`", rules)
          self.assertIn("HeavyRoute: restore <id> <effort>", rules)
          effort = "effort" if host == "claude-code" else "reasoning_effort"
          self.assertIn(f"`model` and `{effort}` to that exact pair", rules)
          self.assertIn("keep both fields on every retry", rules)
          self.assertIn("Never fall back to inheritance", rules)
          self.assertIn("persistent failure", rules)

  def test_heavy_rosters_match_the_inherited_reviewers(self) -> None:
    """No missing, duplicated or misclassified roles in either harness."""
    agents = harness_plugins.plugin_root("claude-code") / "agents"
    expected_claude = []
    for path in agents.glob("sdd_egm_*.md"):
      if not re.match(r"sdd_egm_(?:gb|gr|code_auditor)_", path.stem):
        continue
      fields, _, _ = _parse_agent_frontmatter(path.read_text(encoding="utf-8"))
      if fields["model"] == "inherit":
        expected_claude.append(path.stem)
    self.assertEqual(len(expected_claude), 13)
    expected_by_host = {
        "claude-code": expected_claude,
        "codex": [
            r for r in expected_claude if r not in _CODEX_LIGHTER_SECURITY_ROLES
        ],
    }
    self.assertEqual(len(expected_by_host["codex"]), 11)
    for host in ("claude-code", "codex"):
      actual = []
      for path in (harness_plugins.plugin_root(host) / "agents").glob(
          "sdd_egm_synthesizer_*.md"
      ):
        with self.subTest(host=host, agent=path.name):
          rules, roster = path.read_text(encoding="utf-8").split("<role>", 1)
          (line,) = re.findall(r"^\*\*Heavy reviewers\*\*: (.*)$", rules, re.M)
          names = re.findall(r"`([^`]+)`", line)
          self.assertTrue(names)
          for name in names:
            self.assertIn(name, roster)
            actual.append(name.replace("-", "_"))
      self.assertCountEqual(actual, expected_by_host[host])


class ClaudeCodeIntegrityTest(_PluginIntegrityTests, unittest.TestCase):
  HARNESS = "claude-code"

  def test_fable_routing_leaves_the_main_model_unchanged(self) -> None:
    """Under Fable: Opus High for Architecture Review, Opus Medium elsewhere."""
    for path in _dispatch_files(self.HARNESS):
      is_arch = (
          path.parent.name == "architect-review"
          or path.name == "sdd_egm_synthesizer_architect.md"
      )
      expected_effort = "high" if is_arch else "medium"
      with self.subTest(caller=path.name, skill=path.parent.name):
        text = path.read_text(encoding="utf-8")
        header = text.split("---\n", 2)[1]
        self.assertNotRegex(header, r"(?m)^effort:")
        if path.name == "SKILL.md":
          self.assertNotRegex(header, r"(?m)^model:")
          (rule,) = re.findall(r"^\*\*Synthesizers only\*\*: (.*)$", text, re.M)
          self.assertIn("Never change the main session", rule)
          self.assertIn("confirmed Fable session", rule)
          self.assertIn(f"HeavyRoute: restore opus {expected_effort}", rule)
          self.assertIn("preserve its exact current ID and effort", rule)
          self.assertIn("never upgrade them to Opus", rule)
          self.assertNotIn("heavyroute: restore fable", rule.lower())
          self.assertNotIn("restore opus xhigh", rule)
        else:
          self.assertIn("model: inherit", header)
          rules = text.split("<role>", 1)[0]
          self.assertIn(f"HeavyRoute: restore opus {expected_effort}", rules)
          self.assertIn(f"`model: opus`, `effort: {expected_effort}`", rules)
          self.assertNotIn("restore opus xhigh", rules)
          self.assertIn("listed heavy reviewers only", rules)
          self.assertIn("Sonnet High role defaults", rules)

  def test_direct_workers_and_rechecks_share_fable_routing(self) -> None:
    """Under Fable: Opus High for implementers, Opus Medium for direct rechecks."""
    build = self.plugin_root / harness_plugins.skill_relpath(
        self.HARNESS, "build"
    )
    text = (build / "SKILL.md").read_text(encoding="utf-8")
    (rule,) = re.findall(r"^\*\*Direct heavy launches\*\*: (.*)$", text, re.M)
    self.assertCountEqual(
        re.findall(r"`sdd-egm-([a-z-]+)`", rule),
        [
            "red-implementer",
            "green-implementer",
            "code-auditor-general",
            "code-auditor-test-rigor",
            "code-auditor-test-fidelity",
        ],
    )
    self.assertIn("under confirmed Fable", rule)
    self.assertIn("`model: opus`, `effort: high`", rule)
    self.assertIn("`model: opus`, `effort: medium`", rule)
    self.assertNotIn("effort: xhigh", rule)
    self.assertIn("Otherwise omit both fields", rule)
    self.assertIn("ambiguous delivery or a started write", rule)
    for track in ("procedural", "infra"):
      reference = build / "references" / f"{track}.md"
      instructions = reference.read_text(encoding="utf-8")
      self.assertIn("**Direct heavy launches**", instructions)
      if track == "procedural":
        self.assertIn(
            "Do not pass model overrides to `SendMessage`", instructions
        )
        for auditor in (
            "sdd-egm-code-auditor-general",
            "sdd-egm-code-auditor-test-rigor",
            "sdd-egm-code-auditor-test-fidelity",
        ):
          self.assertIn(
              f"`{auditor}` alone per **Direct heavy launches**",
              instructions,
          )

  def test_sonnet_effort_by_role(self) -> None:
    """Only Sonnet reviewers and document remediators set native effort."""
    for path in (self.plugin_root / "agents").glob("*.md"):
      fields, _, _ = _parse_agent_frontmatter(path.read_text(encoding="utf-8"))
      with self.subTest(role=path.stem):
        if path.stem.startswith("sdd_egm_remediator_"):
          self.assertEqual(fields["model"], "sonnet")
          self.assertEqual(fields.get("effort"), "xhigh")
        elif fields["model"] == "sonnet":
          self.assertTrue(path.stem.startswith((
              "sdd_egm_gb_", "sdd_egm_gr_", "sdd_egm_code_auditor_"
          )))
          self.assertEqual(fields.get("effort"), "high")
        else:
          self.assertNotIn("effort", fields)

  def test_background_launch_is_not_a_final_reply(self) -> None:
    for path in _dispatch_files(self.HARNESS):
      with self.subTest(caller=path.relative_to(self.plugin_root)):
        text = path.read_text(encoding="utf-8")
        self.assertIn("subagent_type", text)
        self.assertIn("A launch acknowledgement is pending", text)
        self.assertIn("final reply", text)
        self.assertNotRegex(text, r"`Agent` calls? (?:returns?|have returned)")


class CodexIntegrityTest(_PluginIntegrityTests, unittest.TestCase):
  HARNESS = "codex"

  def test_model_routing_matches_claude_roles_at_the_correct_hop(self) -> None:
    claude = harness_plugins.plugin_root("claude-code") / "agents"
    expected_claude_sonnet = set()
    for path in claude.glob("*.md"):
      fields, _, _ = _parse_agent_frontmatter(path.read_text(encoding="utf-8"))
      if fields["model"] == "sonnet":
        expected_claude_sonnet.add(path.stem)
    self.assertEqual(len(expected_claude_sonnet), 18)
    expected = expected_claude_sonnet | _CODEX_LIGHTER_SECURITY_ROLES
    self.assertEqual(len(expected), 20)
    agents = self.plugin_root / "agents"
    lighter = []
    for path in agents.glob("sdd_egm_synthesizer_*.md"):
      text = path.read_text(encoding="utf-8")
      (tier,) = re.findall(r"^\*\*Lighter reviewers\*\*: (.*)$", text, re.M)
      roles = re.findall(r"`(sdd_egm_\w+)`", tier)
      self.assertTrue(roles, path.name)
      roster = text.split("<role>", 1)[1]
      for role in roles:
        self.assertIn(role, roster, path.name)
      lighter.extend(roles)
      self.assertIn("`LighterModel`", text)
      self.assertIn("`ReviewerEffort: high`", text)
      self.assertIn("`reasoning_effort: high`", text)
      self.assertNotIn("reasoning_effort: xhigh", text)
      self.assertIn("`HeavyRoute: inherit` means omit `model`", text)
      self.assertIn("Only for these lighter roles", text)
      self.assertNotIn("list_agent_models", text)
    self.assertEqual(len(lighter), 18)
    for skill in _DISPATCH_SKILLS:
      text = (
          self.plugin_root
          / harness_plugins.skill_relpath(self.HARNESS, skill, "SKILL.md")
      ).read_text(encoding="utf-8")
      (rule,) = re.findall(r"^\* \*\*Model tiers\*\*: (.*)$", text, re.M)
      self.assertIn("list_agent_models", rule)
      self.assertIn("LighterModel: <id>", rule)
      self.assertIn("explicit opt-in", rule)
      self.assertIn("inherit", rule)
      self.assertIn("`ReviewerEffort: high`", rule)
      self.assertIn("synthesizer preamble", rule)
      self.assertNotIn("reasoning_effort: high", text)
      remediators = re.findall(r"^\* \*\*Remediator\*\*: (.*)$", text, re.M)
      if skill in ("review", "architect-review"):
        (effort,) = remediators
        self.assertIn("`reasoning_effort: xhigh`", effort)
        self.assertIn("`high` if supported", effort)
        (role,) = re.findall(r"`(sdd_egm_remediator_\w+)`", effort)
        self.assertIn(role, text.replace(effort, ""))
        lighter.append(role)
      else:
        self.assertFalse(remediators)
      if skill == "build":
        (direct,) = re.findall(
            r"^\* \*\*Implementers & direct rechecks\*\*: (.*)$", text, re.M
        )
        self.assertIn("under confirmed Astra", direct)
        self.assertIn("`reasoning_effort: medium`", direct)
        self.assertIn("omit `model`", direct)
        self.assertIn("omit both `model` and `reasoning_effort`", direct)
        build_dir = self.plugin_root / harness_plugins.skill_relpath(
            self.HARNESS, "build"
        )
        for track in ("procedural", "infra"):
          instructions = (build_dir / "references" / f"{track}.md").read_text(
              encoding="utf-8"
          )
          self.assertIn("**Implementers & direct rechecks**", instructions)
          if track == "procedural":
            for auditor in (
                "sdd_egm_code_auditor_general",
                "sdd_egm_code_auditor_test_rigor",
                "sdd_egm_code_auditor_test_fidelity",
            ):
              self.assertIn(
                  f"`{auditor}` alone per **Implementers & direct rechecks**",
                  instructions,
              )
    self.assertCountEqual(lighter, expected)
    self.assertEqual(len({p.stem for p in agents.glob("*.md")} - expected), 17)

  def test_dispatch_preserves_isolation_and_matches_results(self) -> None:
    for path in _dispatch_files(self.HARNESS):
      with self.subTest(caller=path.relative_to(self.plugin_root)):
        text = path.read_text(encoding="utf-8")
        for field in (
            'fork_turns: "none"',
            "fork_context: false",
            "task_name",
            "wait_agent",
            "targets",
            "timeout_ms",
            "close_agent",
        ):
          self.assertIn(field, text)
        self.assertNotIn("<inter_agent_message>", text)
        self.assertIn("attempt", text)
        self.assertIn("progress message", text)

  def test_setup_example_uses_current_agent_settings(self) -> None:
    readme = (self.plugin_root / "README.md").read_text(encoding="utf-8")
    self.assertNotIn("Status (Experimental", readme)
    self.assertIn(
        "Codex plugins cannot configure subagent concurrency limits", readme
    )
    example = readme.split("```toml\n", 1)[1].split("```", 1)[0]
    settings = tomllib.loads(example)["agents"]
    self.assertGreaterEqual(settings["max_concurrent_threads_per_session"], 5)
    self.assertGreaterEqual(settings["max_depth"], 2)
    self.assertNotIn("max_threads", settings)
    self.assertNotIn("default_subagent_model", settings)


if __name__ == "__main__":
  unittest.main()
