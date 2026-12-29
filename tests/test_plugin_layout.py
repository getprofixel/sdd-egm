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

"""Tests for the repository layout: one plugin per harness, and shared docs.

Runs with `python3 -m unittest discover -s tests -t .` or with pytest.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Dict, Iterator, List, Tuple
import unittest

from tests import harness_plugins

REPO_ROOT = harness_plugins.REPO_ROOT
REPO_URL = "https://github.com/google/sdd-egm"

# How each harness writes the agent `sdd_egm_gb_yagni` in the `name` key of
# `agents/sdd_egm_gb_yagni.md`: with the file name's underscores, or with
# hyphens.
AGENT_NAME_SEPARATOR = {
    "antigravity": "_",
    "claude-code": "-",
    "codex": "_",
}

MARKETPLACES = {
    "claude-code": ".claude-plugin/marketplace.json",
    "codex": ".agents/plugins/marketplace.json",
}

_LINK = re.compile(r'\]\((?:<([^>\n]+)>|([^)\s]+))(?:\s+"[^"]*")?\)')
_NAME_KEY = re.compile(r"^name:\s*(\S+)\s*$", re.MULTILINE)


def _manifest(harness: str) -> Dict[str, object]:
  """Returns the parsed plugin manifest of `harness`."""
  path = (
      harness_plugins.plugin_root(harness) / harness_plugins.MANIFESTS[harness]
  )
  return json.loads(path.read_text(encoding="utf-8"))


def _plugin_files(harness: str) -> List[str]:
  """Returns the plugin's files as sorted relative paths, without the manifest."""
  root = harness_plugins.plugin_root(harness)
  manifest = harness_plugins.MANIFESTS[harness]
  files = []
  for path in root.rglob("*"):
    relative = path.relative_to(root).as_posix()
    if path.is_file() and "__pycache__" not in path.parts:
      if relative != manifest:
        files.append(relative)
  return sorted(files)


def _doc_files() -> List[Path]:
  """Returns the Markdown files that readers browse on GitHub."""
  files = [REPO_ROOT / "README.md", REPO_ROOT / "CONTRIBUTING.md"]
  files += sorted((REPO_ROOT / "docs").glob("*.md"))
  for harness in harness_plugins.HARNESSES:
    root = harness_plugins.plugin_root(harness)
    files.append(root / "README.md")
    files += sorted((root / "docs").glob("*.md"))
  return files


def _links(path: Path) -> Iterator[Tuple[int, str]]:
  """Yields the line number and target of each Markdown link in `path`."""
  lines = path.read_text(encoding="utf-8").splitlines()
  for number, line in enumerate(lines, start=1):
    for match in _LINK.finditer(line):
      yield number, (match.group(1) or match.group(2))


class PluginLayoutTest(unittest.TestCase):

  def test_every_harness_folder_holds_a_plugin_manifest(self) -> None:
    folders = sorted(
        p.name for p in harness_plugins.HARNESSES_DIR.iterdir() if p.is_dir()
    )
    self.assertEqual(folders, list(harness_plugins.HARNESSES))
    for harness in harness_plugins.HARNESSES:
      with self.subTest(harness=harness):
        self.assertEqual(_manifest(harness)["name"], "sdd-egm")

  def test_manifests_agree_on_shared_fields(self) -> None:
    first, *others = [_manifest(h) for h in harness_plugins.HARNESSES]
    for key in ("name", "version", "author", "repository", "license"):
      for other in others:
        with self.subTest(key=key):
          self.assertEqual(other[key], first[key])

  def test_codex_manifest_declares_skills_executor_and_interface(self) -> None:
    manifest = _manifest("codex")
    self.assertEqual(manifest["skills"], "./skills/")
    self.assertIs(manifest["requires_local_executor"], True)
    interface = manifest["interface"]
    self.assertIsInstance(interface, dict)
    assert isinstance(interface, dict)
    self.assertEqual(interface["displayName"], "SDD-EGM")
    self.assertEqual(interface["developerName"], "Google LLC")
    prompts = interface["defaultPrompt"]
    self.assertIsInstance(prompts, list)
    assert isinstance(prompts, list)
    self.assertGreaterEqual(len(prompts), 1)
    self.assertLessEqual(len(prompts), 3)
    for prompt in prompts:
      self.assertIsInstance(prompt, str)
      self.assertGreater(len(prompt), 0)
      self.assertLessEqual(len(prompt), 128)
    skills_dir = (
        harness_plugins.plugin_root("codex") / str(manifest["skills"])
    ).resolve()
    self.assertEqual(
        skills_dir, (harness_plugins.plugin_root("codex") / "skills").resolve()
    )

  def test_manifests_reference_valid_plugin_icon(self) -> None:
    for harness in harness_plugins.HARNESSES:
      manifest = _manifest(harness)
      if harness == "codex":
        interface = manifest["interface"]
        self.assertIsInstance(interface, dict)
        assert isinstance(interface, dict)
        icon_paths = [interface["logo"], interface["composerIcon"]]
      elif harness == "claude-code":
        icon_paths = [manifest["icon"]]
      else:
        icon_paths = [manifest["logo"]]
      root = harness_plugins.plugin_root(harness).resolve()
      for rel_path in icon_paths:
        with self.subTest(harness=harness, icon=rel_path):
          self.assertIsInstance(rel_path, str)
          assert isinstance(rel_path, str)
          icon_file = (root / rel_path).resolve()
          self.assertIn(root, icon_file.parents)
          self.assertTrue(icon_file.is_file(), f"Missing icon: {icon_file}")
          self.assertTrue(
              icon_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
          )

  def test_plugins_ship_the_same_files(self) -> None:
    first, *others = harness_plugins.HARNESSES
    expected = _plugin_files(first)
    self.assertTrue(expected)
    skills = sorted(
        p.parent.name
        for p in (harness_plugins.plugin_root(first) / "skills").glob(
            "*/SKILL.md"
        )
    )
    codex_extra = [f"skills/{skill}/agents/openai.yaml" for skill in skills]
    claude_expected = sorted(
        re.sub(r"^skills/sdd-egm-", "skills/", rel) for rel in expected
    )
    for other in others:
      with self.subTest(harness=other):
        if other == "codex":
          want = sorted([*expected, *codex_extra])
        elif other == "claude-code":
          want = claude_expected
        else:
          want = expected
        self.assertEqual(_plugin_files(other), want)

  def test_skill_names_and_single_line_descriptions(self) -> None:
    expected_shorts = [
        "architect",
        "architect-review",
        "build",
        "code-audit",
        "draft-and-discuss",
        "guide",
        "review",
        "test-audit",
    ]
    descriptions_by_short: Dict[str, str] = {}
    for harness in harness_plugins.HARNESSES:
      skills_dir = harness_plugins.plugin_root(harness) / "skills"
      skill_files = sorted(skills_dir.glob("*/SKILL.md"))
      expected_dirs = [
          harness_plugins.skill_dir(harness, s) for s in expected_shorts
      ]
      self.assertEqual(
          [p.parent.name for p in skill_files], expected_dirs, harness
      )
      for short, skill_file in zip(expected_shorts, skill_files):
        with self.subTest(harness=harness, skill=skill_file.parent.name):
          fm = skill_file.read_text(encoding="utf-8").split("---\n", 2)[1]
          self.assertEqual(
              _NAME_KEY.findall(fm), [harness_plugins.skill_dir(harness, short)]
          )
          desc_lines = [
              line for line in fm.splitlines() if line.startswith("description:")
          ]
          self.assertEqual(len(desc_lines), 1)
          desc = desc_lines[0].split("description:", 1)[1].strip()
          self.assertTrue(desc)
          self.assertNotIn(desc, {">", ">-", "|", "|-"})
          self.assertLessEqual(len(desc), 90)
          self.assertNotIn("Goldfish", desc)
          self.assertNotIn("sdd-egm", desc)
          prev = descriptions_by_short.setdefault(short, desc)
          self.assertEqual(desc, prev)

    # No doubled /sdd-egm:sdd-egm-* command names anywhere in docs or plugins.
    for path in (
        list((REPO_ROOT / "harnesses").rglob("*.md"))
        + list((REPO_ROOT / "docs").glob("*.md"))
        + [REPO_ROOT / "README.md"]
    ):
      text = path.read_text(encoding="utf-8")
      self.assertNotIn(
          "/sdd-egm:sdd-egm-",
          text,
          f"Doubled Claude Code command in {path.relative_to(REPO_ROOT)}",
      )

  def test_skills_disable_implicit_model_invocation(self) -> None:
    for harness in harness_plugins.HARNESSES:
      skills_dir = harness_plugins.plugin_root(harness) / "skills"
      skill_files = sorted(skills_dir.glob("*/SKILL.md"))
      self.assertTrue(skill_files)
      for skill_file in skill_files:
        skill = skill_file.parent.name
        with self.subTest(harness=harness, skill=skill):
          frontmatter = skill_file.read_text(encoding="utf-8").split("---\n", 2)[
              1
          ]
          self.assertIn(
              "disable-model-invocation: true", frontmatter.splitlines()
          )
          if harness == "codex":
            openai_yaml = (skill_file.parent / "agents/openai.yaml").read_text(
                encoding="utf-8"
            )
            self.assertIn("allow_implicit_invocation: false", openai_yaml)

  def test_agent_names_follow_the_harness_convention(self) -> None:
    for harness in harness_plugins.HARNESSES:
      separator = AGENT_NAME_SEPARATOR[harness]
      agents_dir = harness_plugins.plugin_root(harness) / "agents"
      agent_files = sorted(agents_dir.glob("*.md"))
      self.assertTrue(agent_files)
      for agent_file in agent_files:
        with self.subTest(harness=harness, agent=agent_file.stem):
          text = agent_file.read_text(encoding="utf-8")
          frontmatter = text.split("---\n", 2)[1]
          names = _NAME_KEY.findall(frontmatter)
          self.assertEqual(names, [agent_file.stem.replace("_", separator)])

  def test_marketplaces_list_their_harness_plugins(self) -> None:
    for harness, rel_path in MARKETPLACES.items():
      with self.subTest(harness=harness):
        path = REPO_ROOT / rel_path
        marketplace = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(marketplace["name"], "sdd-egm")
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], _manifest(harness)["name"])
        self.assertTrue(entry["source"].startswith("./"))
        self.assertEqual(
            (REPO_ROOT / entry["source"]).resolve(),
            harness_plugins.plugin_root(harness).resolve(),
        )


class DocLinkTest(unittest.TestCase):

  def test_relative_links_resolve(self) -> None:
    for doc in _doc_files():
      for number, target in _links(doc):
        if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
          continue
        with self.subTest(doc=doc.relative_to(REPO_ROOT).as_posix(), line=number):
          linked = (doc.parent / target.split("#", 1)[0]).resolve()
          self.assertTrue(linked.exists(), f"{target} does not exist")

  def test_plugin_docs_link_inside_their_own_plugin(self) -> None:
    """An installed plugin holds only its own folder."""
    for harness in harness_plugins.HARNESSES:
      root = harness_plugins.plugin_root(harness).resolve()
      docs = [root / "README.md"] + sorted((root / "docs").glob("*.md"))
      for doc in docs:
        for number, target in _links(doc):
          if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            continue
          with self.subTest(doc=doc.relative_to(REPO_ROOT).as_posix(), line=number):
            linked = (doc.parent / target.split("#", 1)[0]).resolve()
            self.assertIn(root, [linked, *linked.parents], f"{target} leaves {root.name}/")

  def test_links_into_this_repository_resolve(self) -> None:
    prefix = re.compile(re.escape(REPO_URL) + r"/(?:blob|tree)/([^/]+)/(.+)")
    checked = 0
    for doc in _doc_files():
      for number, target in _links(doc):
        match = prefix.fullmatch(target.split("#", 1)[0])
        if not match:
          continue
        checked += 1
        ref, rel_path = match.group(1), match.group(2)
        with self.subTest(doc=doc.relative_to(REPO_ROOT).as_posix(), line=number):
          self.assertFalse(
              ref == "main" and rel_path.startswith("harnesses/codex"),
              f"{target} points to harnesses/codex on main before merge",
          )
          self.assertTrue(
              (REPO_ROOT / rel_path).exists(),
              f"{target} does not exist",
          )
    self.assertGreater(checked, 0)


if __name__ == "__main__":
  unittest.main()
