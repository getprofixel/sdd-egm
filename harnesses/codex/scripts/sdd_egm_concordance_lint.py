#!/usr/bin/env python3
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

"""Offline pre-flight referential integrity and cross-cut slug concordance linter."""

import argparse
from pathlib import Path
import re
import sys
from typing import List, Optional, Set, Tuple, Union


def _find_repo_root(start_path: Path) -> Path:
  """Finds repository root by searching upward for .git marker, defaulting to cwd.

  Args:
    start_path: Path from which to start the upward directory traversal.

  Returns:
    Path to directory containing .git, or Path.cwd() if not encountered.

  Preconditions:
    start_path is a valid Path instance.

  Side Effects:
    Reads directory metadata along parent path hierarchy on local filesystem.

  Raises:
    OSError: If filesystem path resolution fails due to OS-level permission faults.

  Thread-Safety Invariant:
    Thread-safe read-only filesystem traversal with no shared mutable state.
  """
  current_path = start_path.resolve()
  if current_path.is_file():
    current_path = current_path.parent
  while current_path != current_path.parent:
    if (
        (current_path / ".jj").exists()
        or (current_path / ".git").exists()
        or (current_path / ".hg").exists()
        or (current_path / ".codex-plugin" / "plugin.json").exists()
    ):
      return current_path
    current_path = current_path.parent
  return Path.cwd()


def _is_pruned(link_path: str) -> bool:
  """Returns True if the link targets a VCS, node_modules, or .venv directory.

  Args:
    link_path: Raw markdown relative path string to inspect.

  Returns:
    True if any path component belongs to a pruned directory name, else False.

  Preconditions:
    link_path is a string representing a candidate link target.

  Side Effects:
    None.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe.
  """
  parts = Path(link_path).parts
  return any(
      part_name in {".git", ".hg", ".jj", "node_modules", ".venv"}
      for part_name in parts
  )


def _is_external_or_anchor(link_path: str) -> bool:
  """Returns True if link has external URI scheme or is a local anchor.

  Args:
    link_path: Raw markdown link target string.

  Returns:
    True if link_path starts with '#' or an external URI scheme, else False.

  Preconditions:
    link_path is a string.

  Side Effects:
    None.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe.
  """
  if link_path.startswith("#"):
    return True
  lower = link_path.lower()
  return (
      lower.startswith("http://")
      or lower.startswith("https://")
      or lower.startswith("mailto:")
  )


def validate_spec_eval_contracts(spec_text: str) -> List[str]:
  """Validates Test Tier: eval contract metadata and EVAL_PENDING anti-fabrication rules.

  Args:
    spec_text: Raw markdown text of a specification document (spec.md).

  Returns:
    List of human-readable validation error strings; empty list when valid.

  Preconditions:
    spec_text is a string containing markdown specification text.

  Side Effects:
    None. Performs pure in-memory regular expression parsing.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe across concurrent invocations.
  """
  validation_errors: List[str] = []
  allowed_grading_methods = {
      "Deterministic Tool-Call Check",
      "LLM-as-a-Judge",
      "Hybrid (Tool-Call Check + Judge)",
      "Hybrid",
  }

  raw_status_line = re.search(r"^\s*sdd_status:.*$", spec_text, re.MULTILINE)
  status_match = re.search(
      r"""^\s*sdd_status:\s*['"]?([A-Za-z0-9_-]+)['"]?\s*$""",
      spec_text,
      re.MULTILINE,
  )
  if raw_status_line and not status_match:
    validation_errors.append(
        "Invalid or unparseable 'sdd_status:' frontmatter value."
    )
  sdd_status = status_match.group(1).strip() if status_match else ""

  requirement_blocks = re.split(
      r"(?=^###\s+(?:Requirement:\s*|\[[ xX]\]\s*)?REQ-\d+)",
      spec_text,
      flags=re.MULTILINE,
  )

  for requirement_block in requirement_blocks:
    header_match = re.match(
        r"^###\s+(?:Requirement:\s*|\[([ xX])\]\s*)?(REQ-\d+)",
        requirement_block,
    )
    if not header_match:
      continue

    header_checkbox = (header_match.group(1) or "").strip().lower()
    requirement_id = header_match.group(2)

    tier_match = re.search(
        r"^\s*\*\s*\*\*Test Tier:\*\*\s*(\S+)",
        requirement_block,
        re.MULTILINE | re.IGNORECASE,
    )
    if not tier_match or tier_match.group(1).strip().strip("`").lower() != "eval":
      continue

    harness_match = re.search(
        r"^\s*\*\s*\*\*Eval Harness:\*\*\s*(.+)$",
        requirement_block,
        re.MULTILINE,
    )
    has_valid_harness_path = False
    if harness_match:
      harness_value = harness_match.group(1).strip()
      has_valid_harness_path = bool(
          re.search(r"(?:^|[\s`\[(])tests/eval/[^\s`\]\)]+", harness_value)
      )
    if not has_valid_harness_path:
      validation_errors.append(
          f"{requirement_id}: Missing or invalid '* **Eval Harness:**' metadata; "
          "Test Tier: eval requirements must declare a harness path under tests/eval/ (INV-1)."
      )

    grading_match = re.search(
        r"^\s*\*\s*\*\*Grading Method:\*\*\s*(.+)$",
        requirement_block,
        re.MULTILINE,
    )
    grading_value = (
        grading_match.group(1).strip().strip("`").strip()
        if grading_match
        else ""
    )
    if grading_value not in allowed_grading_methods:
      validation_errors.append(
          f"{requirement_id}: Missing or invalid '* **Grading Method:**' metadata; "
          "must be one of Deterministic Tool-Call Check, LLM-as-a-Judge, or Hybrid (Tool-Call Check + Judge) (INV-1)."
      )

    has_checked_scenario = bool(
        re.search(
            r"(?:^\s*[-*]\s*\[[xX]\]\s*\*\*Scenario(?:\s+Outline)?:|"
            r"^####\s+\[[xX]\]\s*Scenario(?:\s+Outline)?:)",
            requirement_block,
            re.MULTILINE,
        )
    )
    if sdd_status == "EVAL_PENDING" and (
        header_checkbox == "x" or has_checked_scenario
    ):
      validation_errors.append(
          f"{requirement_id}: Anti-fabrication violation (INV-4 / EVAL_PENDING): "
          "Test Tier: eval requirement cannot be marked [x] while sdd_status is EVAL_PENDING."
      )

  return validation_errors


_SCENARIO_HEADING_RE = re.compile(
    r"^####\s+(?:\[[ xX]\]\s*)?Scenario(?:\s+Outline)?:",
    re.MULTILINE,
)
_SCENARIO_OUTLINE_HEADING_RE = re.compile(
    r"^####\s+(?:\[[ xX]\]\s*)?Scenario\s+Outline:",
    re.MULTILINE,
)
_EXAMPLES_LABEL_RE = re.compile(
    r"^\s*(?:(?:#{5,6}\s+)(?:\*\*)?Examples(?::\*\*|\*\*\s*:?|:)?|"
    r"[-*]?\s*(?:\*\*)?Examples(?::\*\*|\*\*\s*:|:))\s*$",
    re.IGNORECASE,
)
_MARKDOWN_TABLE_ROW_RE = re.compile(r"^\s*\|.+\|\s*$")
_MARKDOWN_TABLE_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-+?:?\s*\|)+\s*$")


def _has_examples_table(outline_block: str) -> bool:
  """Checks if a Scenario Outline block contains a non-empty Examples table.

  Args:
    outline_block: Markdown slice starting at a '#### Scenario Outline:' line.

  Returns:
    True if an 'Examples:' label is followed by a Markdown header row,
    separator row, and at least one data row; otherwise False.

  Preconditions:
    outline_block is a string.

  Side Effects:
    None.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe.
  """
  lines = outline_block.splitlines()
  for idx, line in enumerate(lines):
    if not _EXAMPLES_LABEL_RE.match(line):
      continue
    cursor = idx + 1
    while cursor < len(lines) and not lines[cursor].strip():
      cursor += 1
    if cursor + 2 >= len(lines):
      continue
    header_row = lines[cursor]
    sep_row = lines[cursor + 1]
    data_row = lines[cursor + 2]
    if (
        _MARKDOWN_TABLE_ROW_RE.match(header_row)
        and not _MARKDOWN_TABLE_SEP_RE.match(header_row)
        and _MARKDOWN_TABLE_SEP_RE.match(sep_row)
        and _MARKDOWN_TABLE_ROW_RE.match(data_row)
        and not _MARKDOWN_TABLE_SEP_RE.match(data_row)
    ):
      return True
  return False


def validate_spec_structure(spec_text: str) -> List[str]:
  """Validates deterministic structural invariants on a specification document (spec.md).

  Checks:
  1. Duplicate REQ-XXXX identifiers and sequential gapless numbering across
  requirements.
  2. Presence of '* **Target File:**' and valid '* **Test Tier:**' (unit | eval
  | probe | linter)
     on every REQ-XXXX block.
  3. Presence of at least one '#### Scenario:' block (or
     '#### Scenario Outline:' with a non-empty 'Examples:' Markdown table on
     'Test Tier: unit' requirements) with '* **GIVEN**', '* **WHEN**', and
     '* **THEN**' steps on every REQ-XXXX block.
  4. All Test Tier: eval contract and EVAL_PENDING anti-fabrication rules via
     validate_spec_eval_contracts(spec_text).

  Args:
    spec_text: Raw markdown text of a specification document (spec.md).

  Returns:
    List of human-readable validation error strings; empty list when valid.

  Preconditions:
    spec_text is a string containing markdown specification text.

  Side Effects:
    None. Performs pure in-memory regular expression parsing.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe across concurrent
    invocations.
  """
  validation_errors: List[str] = []
  allowed_tiers = {"unit", "eval", "probe", "linter"}
  canonical_req_header = re.compile(
      r"^###\s+(?:Requirement:\s*|\[[ xX]\]\s*)?REQ-\d+\b"
  )

  for heading_match in re.finditer(
      r"^(#{2,6}\s+.*\bREQ-\d+.*)$", spec_text, re.MULTILINE
  ):
    heading_line = heading_match.group(1).strip()
    if not canonical_req_header.match(heading_line):
      validation_errors.append(
          f"Malformed requirement heading '{heading_line}'; expected "
          "'### [ ] REQ-XXXX: <Title>' or '### Requirement: REQ-XXXX'."
      )

  requirement_blocks = re.split(
      r"(?=^###\s+(?:Requirement:\s*|\[[ xX]\]\s*)?REQ-\d+)",
      spec_text,
      flags=re.MULTILINE,
  )

  seen_req_numbers: List[Tuple[str, int]] = []
  for requirement_block in requirement_blocks:
    header_match = re.match(
        r"^###\s+(?:Requirement:\s*|\[([ xX])\]\s*)?(REQ-(\d+))",
        requirement_block,
    )
    if not header_match:
      continue

    requirement_id = header_match.group(2)
    req_num = int(header_match.group(3))
    seen_req_numbers.append((requirement_id, req_num))

    if not re.search(
        r"^\s*\*\s*\*\*Target File:\*\*\s*\S+",
        requirement_block,
        re.MULTILINE,
    ):
      validation_errors.append(
          f"{requirement_id}: Missing required '* **Target File:**' metadata bullet."
      )

    tier_val = ""
    tier_match = re.search(
        r"^\s*\*\s*\*\*Test Tier:\*\*\s*(\S+)",
        requirement_block,
        re.MULTILINE | re.IGNORECASE,
    )
    if not tier_match:
      validation_errors.append(
          f"{requirement_id}: Missing required '* **Test Tier:**' metadata bullet "
          "(expected unit, eval, probe, or linter)."
      )
    else:
      tier_val = tier_match.group(1).strip().strip("`").lower()
      if tier_val not in allowed_tiers:
        validation_errors.append(
            f"{requirement_id}: Invalid '* **Test Tier:**' value '{tier_val}'; "
            "must be one of unit, eval, probe, or linter."
        )

    scenario_parts = re.split(
        r"(?=^####\s+(?:\[[ xX]\]\s*)?Scenario(?:\s+Outline)?:)",
        requirement_block,
        flags=re.MULTILINE,
    )
    scenario_blocks = [
        part for part in scenario_parts if _SCENARIO_HEADING_RE.match(part)
    ]
    if not scenario_blocks:
      validation_errors.append(
          f"{requirement_id}: Missing required '#### Scenario:' block."
      )
    else:
      missing_steps: Set[str] = set()
      reported_outline_tier = False
      reported_outline_examples = False
      for scenario_block in scenario_blocks:
        for step_kw in ("GIVEN", "WHEN", "THEN"):
          if step_kw not in missing_steps and not re.search(
              rf"^\s*[-*]\s*\*\*{step_kw}\*\*",
              scenario_block,
              re.MULTILINE,
          ):
            missing_steps.add(step_kw)
            validation_errors.append(
                f"{requirement_id}: Scenario missing required "
                f"'* **{step_kw}**' step."
            )
        if _SCENARIO_OUTLINE_HEADING_RE.match(scenario_block):
          if (
              tier_val in allowed_tiers
              and tier_val != "unit"
              and not reported_outline_tier
          ):
            reported_outline_tier = True
            validation_errors.append(
                f"{requirement_id}: '#### Scenario Outline:' is only permitted "
                f"on 'Test Tier: unit' requirements (found '{tier_val}')."
            )
          if (
              not _has_examples_table(scenario_block)
              and not reported_outline_examples
          ):
            reported_outline_examples = True
            validation_errors.append(
                f"{requirement_id}: '#### Scenario Outline:' block must "
                "include an 'Examples:' Markdown table with at least one data "
                "row."
            )

  if not seen_req_numbers:
    validation_errors.append(
        "Specification contains zero recognized '### REQ-XXXX' requirement blocks."
    )

  seen_ids: Set[str] = set()
  for idx, (req_id, req_num) in enumerate(seen_req_numbers):
    if req_id in seen_ids:
      validation_errors.append(
          f"{req_id}: Duplicate requirement identifier '{req_id}'."
      )
    seen_ids.add(req_id)
    if idx > 0:
      prev_id, prev_num = seen_req_numbers[idx - 1]
      if req_num != prev_num + 1:
        expected_id = f"REQ-{prev_num + 1:04d}"
        validation_errors.append(
            f"{req_id}: Non-sequential requirement numbering after {prev_id} "
            f"(expected {expected_id}, found {req_id})."
        )

  for eval_err in validate_spec_eval_contracts(spec_text):
    if eval_err not in validation_errors:
      validation_errors.append(eval_err)

  return validation_errors


SYNTHESIZER_TOOLS: Set[str] = {
    "apply_patch",
    "close_agent",
    "exec_command",
    "spawn_agent",
    "wait_agent",
}

FORBIDDEN_GOLDFISH_TOOLS: Set[str] = {
    "apply_patch",
    "close_agent",
    "followup_task",
    "interrupt_agent",
    "request_user_input",
    "send_input",
    "send_message",
    "spawn_agent",
    "wait",
    "wait_agent",
}


def validate_agent_frontmatter(agent_text: str, agent_name: str) -> List[str]:
  """Validates Synthesizer 5-tool perimeter and Goldfish read-only/non-spawning tool bounds.

  Args:
    agent_text: Raw markdown text of an agent definition file
      (agents/sdd_egm_*.md).
    agent_name: Stem name of the agent file (e.g.
      'sdd_egm_synthesizer_code_critic').

  Returns:
    List of human-readable validation error strings; empty list when valid.

  Preconditions:
    agent_text and agent_name are strings.

  Side Effects:
    None.

  Raises:
    None.

  Thread-Safety Invariant:
    Pure stateless function; completely thread-safe.
  """
  errors: List[str] = []
  fm_match = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", agent_text, re.DOTALL)
  if not fm_match:
    errors.append(f"{agent_name}: Missing YAML frontmatter block.")
    return errors

  # Accepts only a top-level `tools:` key followed by a block list of bare tool
  # names. Anything else (flow lists, quoted or commented items, a repeated
  # key) is reported rather than skipped, so an unparsed tool cannot slip past
  # the perimeter checks below.
  fm_body = fm_match.group(1)
  tools: Set[str] = set()
  tools_keys = 0
  in_tools = False
  for line in fm_body.splitlines():
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
      continue
    if re.match(r"^tools\s*:", line):
      tools_keys += 1
      in_tools = True
      if not re.match(r"^tools:\s*$", line):
        errors.append(
            f"{agent_name}: tools must be a block list of bare tool names; "
            f"cannot parse {stripped!r}."
        )
      continue
    if in_tools:
      if re.match(r"^[A-Za-z0-9_]+\s*:", line):
        in_tools = False
        continue
      item_match = re.match(r"^-\s+([A-Za-z0-9_]+)$", stripped)
      if item_match:
        tools.add(item_match.group(1))
      else:
        errors.append(
            f"{agent_name}: cannot parse tools entry {stripped!r}; use "
            "'- <tool_name>' with no quotes or comments."
        )

  is_synthesizer = agent_name.startswith("sdd_egm_synthesizer_")
  is_goldfish = agent_name.startswith(
      ("sdd_egm_gb_", "sdd_egm_gr_", "sdd_egm_code_auditor_")
  )
  if tools_keys > 1:
    errors.append(f"{agent_name}: tools is declared {tools_keys} times.")
  if (is_synthesizer or is_goldfish) and tools_keys == 0:
    errors.append(f"{agent_name}: Missing tools list.")

  if is_synthesizer:
    if tools != SYNTHESIZER_TOOLS:
      extra = sorted(tools - SYNTHESIZER_TOOLS)
      missing = sorted(SYNTHESIZER_TOOLS - tools)
      errors.append(
          f"{agent_name}: Synthesizer tool perimeter violation "
          f"(extra={extra}, missing={missing}); expected {sorted(SYNTHESIZER_TOOLS)}."
      )
  elif is_goldfish:
    forbidden = sorted(tools & FORBIDDEN_GOLDFISH_TOOLS)
    if forbidden:
      errors.append(
          f"{agent_name}: Goldfish read-only/non-spawning tool perimeter violation; "
          f"forbidden tools declared: {forbidden}."
      )

  return errors


def lint_document(
    target_path: Union[str, Path],
    docroot: Optional[Union[str, Path]] = None,
    cut_slug: Optional[str] = None,
) -> int:
  """Lints target specification document for referential integrity and cut slug concordance.

  Validates:
  1. Physical filesystem existence for all relative markdown file links resolved
     against the repository docroot and the target document's parent directory.
  2. Planned document exemptions for 'Target Design:' entries (or the legacy
     'Target Spec:' label) declared under
     uncompleted cuts in Section 5 of architecture_brief.md (cuts not marked
     'Status: Completed').
     Cuts marked 'Status: Completed' are strictly not exempted and must exist on
     disk.
  3. Strict Section 4-to-Section 5 cut slug referential concordance on
  architecture_brief.md,
     verifying that every '[DEFERRED_TO_CUT: <slug>]' tag corresponds to a cut
     declared in Section 5.
  4. Bypasses cut slug concordance on component design.md documents.
  5. Enforces deterministic spec.md structural invariants (sequential REQ-XXXX
  numbering,
     Target File & Test Tier metadata, Gherkin GIVEN/WHEN/THEN steps, Test Tier:
     eval
     contract metadata, and EVAL_PENDING anti-fabrication rules) on
     specification documents.
  6. Rejects Section 5 '### Cut' headings on architecture_brief.md whose slug
  cannot be
     extracted (the slug must appear in backticks or parentheses), so a
     malformed cut
     declaration fails at lint time instead of silently dropping out of slug
     concordance.

  Args:
    target_path: Path string or Path object to target markdown document.
    docroot: Optional repository root path. If omitted, dynamically discovered
      by searching upward for '.git' from target_path, falling back to current
      working directory.
    cut_slug: Optional specific cut slug to validate against declared Section 5
      cuts.

  Returns:
    int: Exit code 0 on clean verification pass; exit code 1 if target file does
    not exist,
      cannot be read, or contains broken relative links, undeclared cut slugs,
      unparseable
      Section 5 cut headings, or spec structure/eval contract errors.

  Preconditions:
    target_path is a string or Path pointing to a target markdown file location.

  Side Effects:
    Reads target file from disk and writes diagnostic error lines to sys.stderr
    on failure.

  Raises:
    None. Handles file read errors internally and returns exit code 1.

  Thread-Safety Invariant:
    Thread-safe read-only filesystem validation across concurrent calls.
  """
  target = Path(target_path)
  if not target.is_absolute():
    target = (Path.cwd() / target).resolve()
  else:
    target = target.resolve()

  if not target.exists():
    sys.stderr.write(f"[CONCORDANCE_ERROR: {target_path}:1: Target file not found]\n")
    return 1

  docroot_path = Path(docroot).resolve() if docroot else _find_repo_root(target)

  try:
    content = target.read_text(encoding="utf-8")
  except Exception as read_error:
    sys.stderr.write(f"[CONCORDANCE_ERROR: {target}:1: Failed to read file: {read_error}]\n")
    return 1

  lines = content.splitlines()
  is_architecture_brief = target.name == "architecture_brief.md"
  is_spec_document = (
      target.name == "spec.md"
      or bool(
          re.search(
              r"^#{2,6}\s+.*\bREQ-\d+",
              content,
              re.MULTILINE,
          )
      )
  )

  if target.name.startswith("sdd_egm_") and target.suffix == ".md":
    agent_errors = validate_agent_frontmatter(content, target.stem)
    if agent_errors:
      for agent_err in agent_errors:
        sys.stderr.write(f"[CONCORDANCE_ERROR: {target}:1: {agent_err}]\n")
      return 1

  if is_spec_document and not is_architecture_brief:
    spec_errors = validate_spec_structure(content)
    if spec_errors:
      for contract_error in spec_errors:
        sys.stderr.write(
            f"[CONCORDANCE_ERROR: {target}:1: {contract_error}]\n"
        )
      return 1

  declared_cut_slugs: Set[str] = set()
  exempt_spec_paths: Set[str] = set()

  if is_architecture_brief:
    in_section_5 = False
    current_cut_slug: Optional[str] = None
    current_cut_status: Optional[str] = None
    current_target_spec: Optional[str] = None

    def commit_cut():
      nonlocal current_cut_slug, current_cut_status, current_target_spec
      if current_cut_slug:
        declared_cut_slugs.add(current_cut_slug)
        if current_cut_status and current_cut_status != "Completed" and current_target_spec:
          exempt_spec_paths.add(current_target_spec)
      current_cut_slug = None
      current_cut_status = None
      current_target_spec = None

    for line_number, line in enumerate(lines, start=1):
      if re.match(r"^##\s+5(?:\.|\s)", line):
        in_section_5 = True
        continue
      elif in_section_5 and re.match(r"^##\s+[0-9]+(?:\.|\s)", line):
        commit_cut()
        in_section_5 = False
        continue

      if in_section_5:
        cut_header_match = re.match(r"^###\s+Cut.*?(?:`([a-zA-Z0-9_-]+)`|\(([a-zA-Z0-9_-]+)\))", line)
        if cut_header_match:
          commit_cut()
          current_cut_slug = cut_header_match.group(1) or cut_header_match.group(2)
          continue
        if re.match(r"^###\s+Cut\b", line):
          sys.stderr.write(
              f"[CONCORDANCE_ERROR: {target}:{line_number}: Section 5 cut heading lacks a "
              "backticked or parenthesized slug (expected '### Cut: `<slug>`')]\n"
          )
          return 1

        status_match = re.search(r"^\s*\*\s+\*\*Status:\*\*\s*([A-Za-z0-9_-]+)", line)
        if status_match:
          current_cut_status = status_match.group(1).strip()
          continue

        spec_match = re.search(r"^\s*\*\s+\*\*Target (?:Design|Spec):\*\*\s*(?:`([^`]+)`|\[(?:[^\]]*)\]\(([^)]+)\)|(\S+))", line)
        if spec_match:
          raw_spec = spec_match.group(1) or spec_match.group(2) or spec_match.group(3)
          if raw_spec:
            current_target_spec = raw_spec.strip()

    commit_cut()

  if is_architecture_brief and cut_slug and cut_slug not in declared_cut_slugs:
    sys.stderr.write(
        f"[CONCORDANCE_ERROR: {target}: Specified cut slug '{cut_slug}' not declared in Section 5]\n"
    )
    return 1

  in_section_4 = False
  for line_number, line in enumerate(lines, start=1):
    if is_architecture_brief:
      if re.match(r"^##\s+4(?:\.|\s)", line):
        in_section_4 = True
      elif in_section_4 and re.match(r"^##\s+[0-9]+(?:\.|\s)", line):
        in_section_4 = False

      if in_section_4:
        defer_matches = re.findall(r"\[DEFERRED_TO_CUT:\s*([a-zA-Z0-9_-]+)\]", line)
        for slug in defer_matches:
          if slug not in declared_cut_slugs:
            sys.stderr.write(
                f"[CONCORDANCE_ERROR: {target}:{line_number}: Cut slug '{slug}' in Section 4 not declared in Section 5]\n"
            )
            return 1

    if is_spec_document and re.match(
        r"^\s*\*\s*\*\*(?:Target File|Eval Harness):\*\*", line, re.IGNORECASE
    ):
      continue

    md_links = re.findall(r"\[([^\]]*)\]\(([^)]+)\)", line)
    for _, raw_link in md_links:
      link = raw_link.strip()
      if link.startswith("<") and link.endswith(">"):
        link = link[1:-1].strip()
      if _is_external_or_anchor(link) or _is_pruned(link):
        continue

      clean_link = link.split("#")[0].split("?")[0].strip()
      if not clean_link:
        continue
      if not Path(clean_link).exists():
        clean_link = re.sub(r":\d+(?::\d+)?$", "", clean_link)

      if clean_link in exempt_spec_paths:
        continue

      if clean_link.startswith("/"):
        docroot_resolved = docroot_path.resolve()
        abs_target = Path(clean_link).resolve()
        if not abs_target.is_relative_to(docroot_resolved):
          sys.stderr.write(
              f"[CONCORDANCE_ERROR: {target}:{line_number}: Link '{link}' escapes docroot]\n"
          )
          return 1
        rel_posix = abs_target.relative_to(docroot_resolved).as_posix()
        if rel_posix not in exempt_spec_paths and not abs_target.exists():
          sys.stderr.write(
              f"[CONCORDANCE_ERROR: {target}:{line_number}: Broken or out-of-docroot relative link '{link}']\n"
          )
          return 1
        continue

      docroot_resolved = docroot_path.resolve()
      docroot_target = (docroot_path / clean_link).resolve()
      parent_target = (target.parent / clean_link).resolve()
      docroot_ok = (
          docroot_target.is_relative_to(docroot_resolved)
          and docroot_target.exists()
      )
      parent_ok = (
          parent_target.is_relative_to(docroot_resolved)
          and parent_target.exists()
      )
      if not (docroot_ok or parent_ok):
        sys.stderr.write(
            f"[CONCORDANCE_ERROR: {target}:{line_number}: Broken or out-of-docroot relative link '{link}']\n"
        )
        return 1

  return 0


def main(argv: Optional[List[str]] = None) -> int:
  """Parses command-line arguments and executes concordance linting.

  Args:
    argv: Optional list of argument strings. Defaults to sys.argv[1:] when None.

  Returns:
    int: Exit code 0 on clean pass; exit code 1 on link failure, undeclared cut slug,
      eval contract violation, or missing target file.

  Preconditions:
    argv is None or a sequence of CLI argument strings including '--target <path>'.

  Side Effects:
    Reads target markdown files from disk and writes diagnostic error messages or
    CLI usage output to sys.stderr / sys.stdout.

  Raises:
    SystemExit: Raised by argparse.ArgumentParser.parse_args when required CLI
      arguments (such as '--target') are missing, invalid, or '--help' is passed.

  Thread-Safety Invariant:
    Thread-safe when invoked with an explicit argv list; relies on process-global
    sys.argv and sys.stderr streams when argv is None.
  """
  parser = argparse.ArgumentParser(
      description="Offline pre-flight referential integrity and cross-cut slug concordance linter."
  )
  parser.add_argument("--target", required=True, help="Target specification markdown file to lint.")
  parser.add_argument("--docroot", default=None, help="Root repository directory.")
  parser.add_argument("--cut-slug", default=None, help="Optional cut slug to verify against Section 5.")

  args = parser.parse_args(argv)
  return lint_document(args.target, args.docroot, args.cut_slug)


if __name__ == "__main__":
  sys.exit(main())
