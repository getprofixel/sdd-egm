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

"""Keeps architecture triage decisions in a log file next to the brief.

The architecture review records one row per triage decision. The rows live in
`architecture_triage_log.md`, next to `architecture_brief.md`, so that the
brief stays readable. Section 4 of the brief only links to the log.

Usage:
  sdd_egm_triage_log.py --brief PATH [--check]

Without --check the script:
  1. Creates the triage log if it does not exist.
  2. Moves decision rows that an older brief still holds in its Section 4
     table into the log, in order, skipping rows the log already has.
  3. Puts the one-line link to the log at the top of Section 4.
It changes nothing else, and running it again changes nothing.

Only what can be moved without loss is moved: a table whose rows each fit on
one line and have the six columns of the log. Any other text in Section 4
(notes, lists, tables of another shape) stays where it is, below the link. A
Section 4 whose heading does not name decisions or triage is left untouched.

With --check it writes nothing, prints what it would do, and exits 1 if
anything would change.

Exit codes: 0 when done or nothing to do, 1 when --check found pending
changes, 2 when the brief is missing or unreadable.
"""

import argparse
from pathlib import Path
import re
import sys
from typing import List, NamedTuple, Optional, Tuple

LOG_NAME = "architecture_triage_log.md"
# The brief template in skills/sdd-egm-architect/SKILL.md carries the same
# heading and line. Keep them identical, and free of slash-command names, so
# that every harness build of the plugin writes the same text.
SECTION_HEADING = "## 4. Review Decisions"
POINTER = (
    "Triage decisions from the architecture review are recorded in "
    f"[`{LOG_NAME}`]({LOG_NAME})."
)
TABLE_HEADER = (
    "| Finding ID | Severity | Summary Hazard | Reporting Lens | Disposition |"
    " Resolution / Invariant |"
)
TABLE_SEPARATOR = "| :--- | :--- | :--- | :--- | :--- | :--- |"
_LOG_INTRO = (
    "Decisions made during the architecture review of "
    "[`architecture_brief.md`](architecture_brief.md), one row per finding. "
    "Later reviews treat every row as settled. Rows are only ever added: a "
    "later decision that overturns an earlier one gets its own row."
)
_LOG_LINK = f"]({LOG_NAME})"

_SECTION_4_RE = re.compile(r"^##\s+4(?:\.|\s)")
_NUMBERED_SECTION_RE = re.compile(r"^##\s+[0-9]+(?:\.|\s)")
_DECISION_HEADING_RE = re.compile(r"decision|triage", re.IGNORECASE)
_SEPARATOR_ROW_RE = re.compile(r"^\|\s*:?-{3,}")
_BRIEF_TITLE_RE = re.compile(r"^#\s+Architecture Brief\s*:?\s*(.*)$")

# States of Section 4 reported by `split_brief`.
SECTION_MISSING = "missing"
SECTION_OTHER = "other"
SECTION_DECISIONS = "decisions"


class BriefSplit(NamedTuple):
  """Result of `split_brief`.

  Attributes:
    text: The brief with the link to the log in Section 4 and the movable
      decision rows removed. Equals the input unless `section` is
      `SECTION_DECISIONS`.
    rows: The decision rows removed from Section 4, in order.
    section: `SECTION_MISSING` when the brief has no Section 4,
      `SECTION_OTHER` when its heading does not name decisions or triage,
      else `SECTION_DECISIONS`.
    tables_left: How many Section 4 tables stay in the brief because their
      rows cannot be moved without loss.
  """

  text: str
  rows: List[str]
  section: str
  tables_left: int


def _is_table_line(line: str) -> bool:
  return line.lstrip().startswith("|")


def _is_separator_row(line: str) -> bool:
  return bool(_SEPARATOR_ROW_RE.match(line.strip()))


def _cells(row: str) -> List[str]:
  """Returns the cells of a one-line table row."""
  return [cell.strip() for cell in row.strip().strip("|").split("|")]


def _is_data_row(line: str) -> bool:
  """Returns True for a table row that is neither header nor separator."""
  if not _is_table_line(line) or _is_separator_row(line):
    return False
  return _cells(line)[0] != _cells(TABLE_HEADER)[0]


def _movable_rows(block: List[str]) -> Optional[List[str]]:
  """Returns the decision rows of a Section 4 table, or None if it must stay.

  Args:
    block: The lines of one table, including rows continued on lines that
      start with ':'.

  Returns:
    The data rows when every row is one line with as many cells as the log's
    table, else None. The header (the row above the separator) is not a data
    row.
  """
  width = len(_cells(TABLE_HEADER))
  if any(
      not _is_table_line(line) or len(_cells(line)) != width for line in block
  ):
    return None
  rows = []
  for index, line in enumerate(block):
    if _is_separator_row(line):
      continue
    if index + 1 < len(block) and _is_separator_row(block[index + 1]):
      continue
    rows.append(line.strip())
  return rows


def new_log_text(brief_text: str) -> str:
  """Returns the text of an empty triage log for the given brief."""
  title = "# Architecture Triage Log"
  for line in brief_text.splitlines():
    match = _BRIEF_TITLE_RE.match(line)
    if match:
      if match.group(1).strip():
        title = f"{title}: {match.group(1).strip()}"
      break
  return f"{title}\n\n{_LOG_INTRO}\n\n{TABLE_HEADER}\n{TABLE_SEPARATOR}\n"


def split_brief(brief_text: str) -> BriefSplit:
  """Points Section 4 of the brief to the log and takes its rows out.

  Args:
    brief_text: Full text of architecture_brief.md.

  Returns:
    A `BriefSplit`. In its `text`, Section 4 is headed `SECTION_HEADING` and
    starts with the `POINTER` line; whatever could not be moved follows it
    unchanged.
  """
  lines = brief_text.split("\n")
  start = next(
      (i for i, line in enumerate(lines) if _SECTION_4_RE.match(line)), None
  )
  if start is None:
    return BriefSplit(brief_text, [], SECTION_MISSING, 0)
  if not _DECISION_HEADING_RE.search(lines[start]):
    return BriefSplit(brief_text, [], SECTION_OTHER, 0)
  end = next(
      (
          i
          for i in range(start + 1, len(lines))
          if _NUMBERED_SECTION_RE.match(lines[i])
      ),
      len(lines),
  )
  body = lines[start + 1 : end]
  rows = []
  kept = []
  tables_left = 0
  index = 0
  while index < len(body):
    line = body[index]
    if not _is_table_line(line):
      # A line that links to the log is an earlier pointer, whatever its
      # wording.
      if _LOG_LINK not in line:
        kept.append(line)
      index += 1
      continue
    # A table: its rows, plus the ':' lines that continue a wrapped row.
    stop = index
    while stop < len(body) and body[stop].lstrip()[:1] in ("|", ":"):
      stop += 1
    block = body[index:stop]
    movable = _movable_rows(block)
    if movable is None:
      kept.extend(block)
      tables_left += 1
    else:
      rows.extend(movable)
    index = stop
  # Drop blank lines left at the top by the removed table.
  while kept and not kept[0].strip():
    kept.pop(0)
  new_body = ["", POINTER, ""] + kept
  new_lines = lines[:start] + [SECTION_HEADING] + new_body + lines[end:]
  return BriefSplit("\n".join(new_lines), rows, SECTION_DECISIONS, tables_left)


def merge_rows(log_text: str, rows: List[str]) -> Tuple[str, int]:
  """Appends the rows that the log does not have yet.

  Args:
    log_text: Current text of the triage log.
    rows: Decision rows to add, in order.

  Returns:
    (new_text, added): the log with the missing rows appended to its table
    (a table is added at the end if the log has none), and how many rows
    were added. Rows are matched by their Finding ID cell.
  """
  lines = log_text.split("\n")
  existing = {_cells(line)[0] for line in lines if _is_data_row(line)}
  missing = [row for row in rows if _cells(row)[0] not in existing]
  if not missing:
    return log_text, 0
  table_lines = [i for i, line in enumerate(lines) if _is_table_line(line)]
  if table_lines:
    last = table_lines[-1]
    lines[last + 1 : last + 1] = missing
  else:
    while lines and not lines[-1].strip():
      lines.pop()
    lines += ["", TABLE_HEADER, TABLE_SEPARATOR] + missing + [""]
  return "\n".join(lines), len(missing)


def sync(brief_path: Path, check: bool = False) -> Tuple[int, List[str]]:
  """Brings the brief and its triage log into the current layout.

  Args:
    brief_path: Path to architecture_brief.md.
    check: When True, write nothing and only report.

  Returns:
    (exit_code, messages): exit code as described in the module docstring and
    one message per change made (or pending, with `check`) and per part of
    Section 4 that was left as it is.

  Side Effects:
    Unless `check` is set, may create or update the triage log next to the
    brief and rewrite Section 4 of the brief.
  """
  try:
    brief_text = brief_path.read_text(encoding="utf-8")
  except (OSError, UnicodeDecodeError) as error:
    return 2, [f"Cannot read {brief_path}: {error}"]

  log_path = brief_path.parent / LOG_NAME
  messages = []
  split = split_brief(brief_text)

  if log_path.exists():
    try:
      log_text = log_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
      return 2, [f"Cannot read {log_path}: {error}"]
    log_created = False
  else:
    log_text = new_log_text(brief_text)
    log_created = True
    messages.append(f"Create {LOG_NAME}.")

  new_log, added = merge_rows(log_text, split.rows)
  if split.rows:
    messages.append(
        f"Move {len(split.rows)} decision row(s) from Section 4 of"
        f" {brief_path.name} into {LOG_NAME} ({added} new,"
        f" {len(split.rows) - added} already there)."
    )
  if split.text != brief_text:
    messages.append(f"Point Section 4 of {brief_path.name} to {LOG_NAME}.")

  changed = log_created or new_log != log_text or split.text != brief_text
  if changed and split.section == SECTION_MISSING:
    messages.append(
        f"{brief_path.name} has no Section 4; left unchanged. Add a"
        f" '{SECTION_HEADING}' section that links to {LOG_NAME}."
    )
  elif changed and split.section == SECTION_OTHER:
    messages.append(
        f"Section 4 of {brief_path.name} is not a decision log; left"
        f" unchanged. Link to {LOG_NAME} from the brief by hand."
    )
  if changed and split.tables_left:
    messages.append(
        f"Left {split.tables_left} table(s) in Section 4 of"
        f" {brief_path.name}: rows that span several lines, or that do not"
        " have the six columns of the log, cannot be moved without loss."
        f" Move them into {LOG_NAME} by hand if you want them there."
    )

  if check:
    return (1 if changed else 0), messages
  # Write the log first: if the second write fails, no decision row is lost.
  if log_created or new_log != log_text:
    log_path.write_text(new_log, encoding="utf-8")
  if split.text != brief_text:
    brief_path.write_text(split.text, encoding="utf-8")
  return 0, messages


def main(argv: Optional[List[str]] = None) -> int:
  """Parses the command line and runs `sync`."""
  parser = argparse.ArgumentParser(
      description=(
          "Creates the architecture triage log next to the brief and moves"
          " decision rows out of an older brief's Section 4."
      )
  )
  parser.add_argument(
      "--brief", required=True, help="Path to architecture_brief.md."
  )
  parser.add_argument(
      "--check",
      action="store_true",
      help="Write nothing; exit 1 if anything would change.",
  )
  args = parser.parse_args(argv)
  exit_code, messages = sync(Path(args.brief), check=args.check)
  for message in messages:
    print(message)
  if exit_code == 0 and not messages:
    print(f"{LOG_NAME} and Section 4 of the brief are up to date.")
  return exit_code


if __name__ == "__main__":
  sys.exit(main())
