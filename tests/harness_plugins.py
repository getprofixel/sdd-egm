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

"""Locates the plugin of each harness and loads its scripts for the tests."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types

REPO_ROOT = Path(__file__).resolve().parent.parent
HARNESSES_DIR = REPO_ROOT / "harnesses"

# Each harness folder under harnesses/, with the path of the plugin manifest
# inside that folder.
MANIFESTS = {
    "antigravity": "plugin.json",
    "claude-code": ".claude-plugin/plugin.json",
    "codex": ".codex-plugin/plugin.json",
}
HARNESSES = tuple(sorted(MANIFESTS))


def plugin_root(harness: str) -> Path:
  """Returns the plugin folder of `harness`."""
  return HARNESSES_DIR / harness


def skill_dir(harness: str, short_name: str) -> str:
  """Returns the directory and frontmatter name of a skill in `harness`.

  Claude Code prefixes every plugin skill with `/sdd-egm:`, so its skill
  folders use the short name (`build`, `review`, ...). Antigravity and Codex
  keep the `sdd-egm-` prefix (`sdd-egm-build`, `sdd-egm-review`, ...).
  """
  short = short_name.removeprefix("sdd-egm-")
  return short if harness == "claude-code" else f"sdd-egm-{short}"


def skill_relpath(harness: str, short_name: str, *parts: str) -> str:
  """Returns the POSIX path under `skills/` for `short_name` in `harness`."""
  return "/".join(("skills", skill_dir(harness, short_name), *parts))


def load_script(harness: str, name: str) -> types.ModuleType:
  """Loads `scripts/<name>.py` from the plugin of `harness` as a module.

  The scripts are loaded by path because every plugin ships a `scripts` folder
  of its own, so they cannot all be imported under one package name.

  Args:
    harness: A key of `MANIFESTS`.
    name: The script's file name without the `.py` suffix.

  Returns:
    The loaded module.

  Raises:
    ImportError: If the script cannot be loaded.
  """
  path = plugin_root(harness) / "scripts" / f"{name}.py"
  module_name = f"{harness.replace('-', '_')}_{name}"
  spec = importlib.util.spec_from_file_location(module_name, path)
  if spec is None or spec.loader is None:
    raise ImportError(f"Cannot load {path}")
  module = importlib.util.module_from_spec(spec)
  sys.modules[module_name] = module
  spec.loader.exec_module(module)
  return module
