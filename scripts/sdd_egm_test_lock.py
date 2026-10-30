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

"""Standalone CLI and library for the SDD-EGM test lock.

Records SHA-256 digests of test files together with the commit they were locked
against, verifies them, and on a mismatch restores the locked files from that
commit while saving the tampered and added files to a quarantine folder instead
of deleting them. The lock file lives in the workspace, so it detects edits
rather than preventing them; callers compare the printed LOCK_DIGEST to notice a
lock that was edited or re-sealed.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Union

QUARANTINE_DIR_NAME = ".test_lock_quarantine"

IGNORED_DIRS = (
    "__pycache__",
    ".pytest_cache",
    ".git",
    "node_modules",
    QUARANTINE_DIR_NAME,
)

SUPPORTED_SCHEMA_VERSIONS = ("1.0.0", "1.1.0")

GIT_COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}([0-9a-f]{24})?$")


def _find_repo_root(
    start_dir: Optional[Path] = None, repo_root: Optional[Path] = None
) -> Path:
  """Resolves the repository root directory without invoking git subprocesses.

  Args:
    start_dir: Optional starting directory or file path for upward traversal.
    repo_root: Optional explicit workspace root override path.

  Returns:
    Resolved Path pointing to the repository root directory.

  Preconditions:
    Filesystem read access to parent directories from start_dir or cwd.

  Side Effects:
    Reads directory entries on the local filesystem to detect .git or plugin.json.

  Thread-Safety Invariant:
    Stateless and thread-safe when process working directory is unmodified.
  """
  if repo_root is not None:
    return Path(repo_root).resolve()

  if start_dir is not None and Path(start_dir).is_absolute():
    base = Path(start_dir)
  else:
    base = Path.cwd()
  search_dir = (base if base.is_dir() else base.parent).resolve()
  for parent in [search_dir] + list(search_dir.parents):
    if "tests" in parent.parts:
      continue
    if (parent / ".git").exists() or (parent / "plugin.json").exists():
      return parent

  return Path.cwd().resolve()


def _purge_test_caches(test_root: Path) -> None:
  """Removes transient pytest and Python bytecode caches inside test_root.

  Args:
    test_root: Resolved test directory path to clean before hashing or verifying.

  Returns:
    None.

  Preconditions:
    test_root has passed _validate_test_dir_boundary.

  Side Effects:
    Deletes __pycache__ and .pytest_cache directories under test_root.

  Thread-Safety Invariant:
    Not safe for concurrent invocation on the same test_root tree.
  """
  if not test_root.exists() or not test_root.is_dir():
    return
  for root, dirs, _ in os.walk(test_root, followlinks=False):
    for cache_dir in ("__pycache__", ".pytest_cache"):
      if cache_dir in dirs:
        cache_path = Path(root) / cache_dir
        if not cache_path.is_symlink():
          shutil.rmtree(cache_path, ignore_errors=True)
        dirs.remove(cache_dir)


def _is_matching_test_file(
    path: Union[str, Path], lock_file: Optional[Path] = None
) -> bool:
  """Returns True if path is a regular non-cached file inside the locked tree.

  Args:
    path: Candidate file path to evaluate against lock inclusion criteria.
    lock_file: Optional path to the active lock manifest file to exclude.

  Returns:
    True if candidate is a regular file and not an excluded cache or lock file.

  Preconditions:
    path is a valid string or Path object.

  Side Effects:
    Queries filesystem metadata (exists, is_file, resolve) on candidate path.

  Thread-Safety Invariant:
    Pure predicate with respect to in-memory state; thread-safe.
  """
  candidate = Path(path)
  if candidate.is_symlink():
    return False
  if candidate.exists() and not candidate.is_file():
    return False

  if lock_file is not None:
    try:
      if candidate.resolve() == Path(lock_file).resolve():
        return False
    except OSError:
      pass

  if candidate.name.startswith(".test_lock"):
    return False

  if candidate.name.endswith((".pyc", ".pyo")):
    return False

  parts = candidate.parts
  for ignored in IGNORED_DIRS:
    if ignored in parts:
      return False

  return True


def _scan_and_hash_files(
    test_dir: Path,
    effective_root: Optional[Path] = None,
    lock_file: Optional[Path] = None,
) -> Dict[str, str]:
  """Scans matching test files under test_dir and returns map of posix relpath -> sha256.

  Args:
    test_dir: Directory or single file path containing test files to hash.
    effective_root: Optional repository root path for computing relative paths.
    lock_file: Optional lock manifest path to exclude from scanning.

  Returns:
    Dictionary mapping normalized POSIX relative file paths to hex SHA-256 digests.

  Preconditions:
    test_dir has been validated against boundary traversal rules by caller.

  Side Effects:
    Traverses test_dir without following symlinks and reads matching files.

  Thread-Safety Invariant:
    Mutates only local dictionary state; safe for concurrent invocation on
    unmodified directory trees.
  """
  test_dir = Path(test_dir)
  root_path = (
      Path(effective_root).resolve()
      if effective_root is not None
      else _find_repo_root(test_dir)
  )
  target_dir = (
      test_dir if test_dir.is_absolute() else (root_path / test_dir)
  )

  files_map: Dict[str, str] = {}
  if not target_dir.exists():
    return files_map

  _purge_test_caches(target_dir)

  matching_file_paths: List[Path] = []
  if target_dir.is_file():
    if not target_dir.is_symlink() and _is_matching_test_file(
        target_dir, lock_file
    ):
      matching_file_paths.append(target_dir)
  else:
    for root, dirs, files in os.walk(target_dir, followlinks=False):
      dirs[:] = [
          dir_name
          for dir_name in dirs
          if not (Path(root) / dir_name).is_symlink()
      ]
      for file_name in files:
        candidate_file_path = Path(root) / file_name
        if candidate_file_path.is_symlink():
          continue
        if _is_matching_test_file(candidate_file_path, lock_file):
          matching_file_paths.append(candidate_file_path)

  matching_file_paths.sort()

  for test_file_path in matching_file_paths:
    try:
      rel_path = (
          test_file_path.resolve()
          .relative_to(root_path.resolve())
          .as_posix()
      )
    except ValueError:
      try:
        rel_path = test_file_path.relative_to(root_path).as_posix()
      except ValueError:
        rel_path = test_file_path.as_posix()
    try:
      with test_file_path.open("rb") as file_handle:
        hasher = hashlib.sha256()
        while chunk := file_handle.read(65536):
          hasher.update(chunk)
        files_map[rel_path] = hasher.hexdigest()
    except OSError:
      continue

  return files_map


def _validate_test_dir_boundary(test_dir: Path, effective_root: Path) -> bool:
  """Enforces REQ-0002 containment & symlink guardrail before any git call.

  Args:
    test_dir: Candidate test directory path supplied by caller.
    effective_root: Repository root directory against which containment is checked.

  Returns:
    True if test_dir is non-symlinked and strictly contained within
    <effective_root>/tests; False otherwise.

  Preconditions:
    effective_root is a valid Path representing the repository workspace root.

  Side Effects:
    Prints INVALID_TEST_DIR_BOUNDARY diagnostic to stdout on failure.

  Thread-Safety Invariant:
    Stateless filesystem metadata inspection; thread-safe.
  """
  resolved_root = effective_root.resolve()
  allowed_tests_root = (resolved_root / "tests").resolve()
  candidate_dir = (
      test_dir if test_dir.is_absolute() else (resolved_root / test_dir)
  )
  if candidate_dir.is_symlink():
    print(
        f"INVALID_TEST_DIR_BOUNDARY: {test_dir} escapes or is not contained"
        f" within {allowed_tests_root} or is a symlink"
    )
    return False
  try:
    resolved_candidate = candidate_dir.resolve()
  except OSError:
    print(
        f"INVALID_TEST_DIR_BOUNDARY: {test_dir} escapes or is not contained"
        f" within {allowed_tests_root} or is a symlink"
    )
    return False

  if not resolved_candidate.is_relative_to(allowed_tests_root):
    print(
        f"INVALID_TEST_DIR_BOUNDARY: {test_dir} escapes or is not contained"
        f" within {allowed_tests_root} or is a symlink"
    )
    return False

  return True


def _lock_digest(lock_file: Path) -> str:
  """Returns the SHA-256 hex digest of the lock file's bytes.

  Args:
    lock_file: Path to the JSON lock manifest.

  Returns:
    Lowercase hex SHA-256 digest of the file contents.

  Preconditions:
    lock_file exists and is readable.

  Side Effects:
    Reads lock_file.

  Thread-Safety Invariant:
    Read-only; thread-safe.
  """
  return hashlib.sha256(Path(lock_file).read_bytes()).hexdigest()


def _git_head_commit(effective_root: Path) -> Optional[str]:
  """Returns the full commit SHA of HEAD, or None when it cannot be resolved.

  Args:
    effective_root: Repository root used as the git working directory.

  Returns:
    The HEAD commit SHA, or None if git fails, times out, or HEAD is unborn.

  Preconditions:
    effective_root is inside a git working tree.

  Side Effects:
    Runs `git rev-parse HEAD` with a 30s timeout.

  Thread-Safety Invariant:
    Read-only git query; thread-safe.
  """
  try:
    proc = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=effective_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
  except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
    return None
  commit = proc.stdout.strip()
  if proc.returncode != 0 or not GIT_COMMIT_PATTERN.match(commit):
    return None
  return commit


def _is_within(path: Path, directory: Path) -> bool:
  """Returns True if path resolves to directory itself or a location inside it.

  Args:
    path: Candidate path, which may not exist yet.
    directory: Directory that must contain the resolved path.

  Returns:
    True when the resolved path is inside directory; False otherwise.

  Preconditions:
    None.

  Side Effects:
    Resolves symlinks on the filesystem.

  Thread-Safety Invariant:
    Read-only; thread-safe.
  """
  try:
    return path.resolve().is_relative_to(directory.resolve())
  except OSError:
    return False


def _restore_from_lock(
    expected_files: Dict[str, str],
    modified: List[str],
    deleted: List[str],
    added: List[str],
    test_dir: Path,
    effective_root: Path,
    lock_file: Path,
    restore_commit: str,
) -> bool:
  """Restores locked test files from git and quarantines the tampered copies.

  Nothing is deleted before a copy of it has been saved.

  Args:
    expected_files: Locked mapping of repo-relative POSIX path -> SHA-256.
    modified: Locked paths whose current contents differ from the lock.
    deleted: Locked paths that no longer exist.
    added: Paths present now that were not locked.
    test_dir: Locked test directory; every write stays inside it.
    effective_root: Repository root used for git commands and relative paths.
    lock_file: Lock manifest path, excluded from the post-restore scan.
    restore_commit: Commit to restore from (HEAD for 1.0.0 manifests).

  Returns:
    True when the post-restore scan matches the lock exactly; False otherwise.

  Preconditions:
    test_dir has passed _validate_test_dir_boundary.

  Side Effects:
    Copies modified and added files to
    <effective_root>/.test_lock_quarantine/<UTC timestamp>/, overwrites
    modified and deleted files with their contents at restore_commit (read via
    `git show`, which leaves the index untouched), removes the added files and
    any directories they leave empty, and prints diagnostics to stdout.

  Thread-Safety Invariant:
    Not safe for concurrent invocation on the same working tree.
  """
  test_root = test_dir if test_dir.is_absolute() else effective_root / test_dir
  timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
  quarantine_dir = effective_root / QUARANTINE_DIR_NAME / timestamp
  unrestored: List[str] = []

  for rel_path in sorted(set(modified) | set(added)):
    source = effective_root / rel_path
    if not _is_within(source, test_root):
      unrestored.append(rel_path)
      continue
    try:
      target = quarantine_dir / rel_path
      target.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(source, target)
    except OSError as exc:
      print(f"QUARANTINE_FAILED: {rel_path} ({exc})")
      unrestored.append(rel_path)

  for rel_path in sorted(set(modified) | set(deleted)):
    if rel_path in unrestored:
      continue
    destination = effective_root / rel_path
    if not _is_within(destination, test_root):
      unrestored.append(rel_path)
      continue
    try:
      proc = subprocess.run(
          ["git", "show", f"{restore_commit}:{rel_path}"],
          cwd=effective_root,
          capture_output=True,
          timeout=30,
      )
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
      unrestored.append(rel_path)
      continue
    if (
        proc.returncode != 0
        or hashlib.sha256(proc.stdout).hexdigest() != expected_files[rel_path]
    ):
      unrestored.append(rel_path)
      continue
    try:
      destination.parent.mkdir(parents=True, exist_ok=True)
      destination.write_bytes(proc.stdout)
    except OSError:
      unrestored.append(rel_path)

  resolved_test_root = test_root.resolve()
  for rel_path in sorted(added):
    if rel_path in unrestored:
      continue
    added_file = effective_root / rel_path
    try:
      added_file.unlink()
    except OSError:
      unrestored.append(rel_path)
      continue
    parent = added_file.parent.resolve()
    while parent != resolved_test_root and parent.is_relative_to(
        resolved_test_root
    ):
      try:
        parent.rmdir()
      except OSError:
        break
      parent = parent.parent

  saved_note = (
      f"; tampered copies saved to {quarantine_dir}"
      if quarantine_dir.exists()
      else ""
  )
  current_files = _scan_and_hash_files(test_dir, effective_root, lock_file)
  if current_files == expected_files and not unrestored:
    print(
        f"TEST_LOCK_RESTORED: {len(set(modified) | set(deleted))} restored and"
        f" {len(added)} removed using {restore_commit[:12]}{saved_note}"
    )
    return True

  print(
      f"RESTORE_INCOMPLETE: {sorted(set(unrestored))}; compare {test_dir} with"
      f" {restore_commit[:12]} manually{saved_note}"
  )
  return False


def snapshot(
    test_dir: Path,
    lock_file: Path,
    repo_root: Optional[Path] = None,
    allow_empty: bool = False,
) -> int:
  """Verifies boundary & git cleanliness of test_dir and writes test lock manifest.

  Args:
    test_dir: Target test directory to snapshot (must reside within repo tests/).
    lock_file: Destination path for the JSON lock manifest.
    repo_root: Optional explicit workspace root path override.
    allow_empty: When False (default), fail if zero test files are found.

  Returns:
    0 when the snapshot manifest is written; 1 on boundary, git, empty-lock, or I/O error.

  Preconditions:
    test_dir must be contained within <effective_root>/tests and have a clean
    git working tree status.

  Side Effects:
    Invokes `git status --porcelain` and `git rev-parse HEAD` with 30s
    timeouts, writes the JSON manifest (including the locked commit) to
    lock_file, and prints status diagnostics plus a LOCK_DIGEST line to stdout.

  Thread-Safety Invariant:
    Not safe for concurrent writes to the same lock_file path.
  """
  test_dir = Path(test_dir)
  lock_file = Path(lock_file)
  effective_root = _find_repo_root(test_dir, repo_root)

  if not _validate_test_dir_boundary(test_dir, effective_root):
    return 1

  resolved_test_dir = (
      test_dir if test_dir.is_absolute() else (effective_root / test_dir)
  ).resolve()

  status_cmd = ["git", "status", "--porcelain", "--", str(resolved_test_dir)]
  try:
    git_status_proc = subprocess.run(
        status_cmd,
        cwd=effective_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
  except (
      subprocess.TimeoutExpired,
      OSError,
      subprocess.SubprocessError,
  ) as exc:
    print(f"GIT_BASELINE_UNCOMMITTED: {exc}")
    return 1

  if git_status_proc.returncode != 0 or (
      git_status_proc.stdout and git_status_proc.stdout.strip()
  ):
    print(
        "GIT_BASELINE_UNCOMMITTED:"
        f" {git_status_proc.stdout.strip() if git_status_proc.stdout else ''}"
    )
    return 1

  locked_commit = _git_head_commit(effective_root)
  if locked_commit is None:
    print("GIT_HEAD_UNAVAILABLE: commit the test baseline before snapshotting")
    return 1

  files_map = _scan_and_hash_files(resolved_test_dir, effective_root, lock_file)
  if not files_map and not allow_empty:
    print(
        f"EMPTY_TEST_LOCK: No test files found under {resolved_test_dir}"
        " (pass --allow-empty to permit an empty lock)"
    )
    return 1

  rel_test_dir = (
      resolved_test_dir.relative_to(effective_root.resolve()).as_posix()
  )

  manifest = {
      "schema_version": "1.1.0",
      "created_at": datetime.now(timezone.utc).isoformat(),
      "locked_commit": locked_commit,
      "test_directory": rel_test_dir,
      "file_count": len(files_map),
      "files": files_map,
  }

  try:
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    lock_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
  except OSError as err:
    print(f"LOCK_FILE_WRITE_ERROR: {lock_file} ({err})")
    return 1

  print(
      f"TEST_LOCK_SNAPSHOT_CREATED: {len(files_map)} files locked into"
      f" {lock_file}"
  )
  print(f"LOCK_DIGEST: {_lock_digest(lock_file)}")
  print(f"LOCK_COMMIT: {locked_commit}")
  return 0


def verify(
    test_dir: Path,
    lock_file: Path,
    repo_root: Optional[Path] = None,
) -> int:
  """Verifies test files against the SHA-256 lock manifest and restores on tampering.

  Args:
    test_dir: Target test directory to verify against the lock manifest.
    lock_file: Path to the existing JSON lock manifest.
    repo_root: Optional explicit workspace root path override.

  Returns:
    0 if all test files match the recorded SHA-256 digests; 1 on boundary,
    schema, or missing/corrupted manifest errors, and on any tampering
    (whether or not the restore succeeds).

  Preconditions:
    test_dir must reside within <effective_root>/tests and lock_file must exist
    with schema_version '1.0.0' or '1.1.0'.

  Side Effects:
    Reads lock_file and test files and prints a LOCK_DIGEST line. On tampering,
    restores locked files from the locked commit (HEAD for 1.0.0 manifests),
    saves the tampered and added files under .test_lock_quarantine/ before
    overwriting or removing them, and prints diagnostics to stdout.

  Thread-Safety Invariant:
    Not safe for concurrent invocation on the same working tree due to restore
    side effects.
  """
  test_dir = Path(test_dir)
  lock_file = Path(lock_file)
  effective_root = _find_repo_root(test_dir, repo_root)

  if not _validate_test_dir_boundary(test_dir, effective_root):
    return 1

  if not lock_file.exists():
    print(f"LOCK_FILE_NOT_FOUND: {lock_file}")
    return 1

  try:
    manifest = json.loads(lock_file.read_text(encoding="utf-8"))
  except Exception as error:
    print(f"LOCK_FILE_CORRUPTED: {lock_file} ({error})")
    return 1

  print(f"LOCK_DIGEST: {_lock_digest(lock_file)}")

  if not isinstance(manifest, dict):
    print(
        "LOCK_FILE_SCHEMA_ERROR: Manifest root must be a JSON object, got"
        f" {type(manifest).__name__}"
    )
    return 1

  required_keys = (
      "schema_version",
      "created_at",
      "test_directory",
      "file_count",
      "files",
  )
  for key in required_keys:
    if key not in manifest:
      print(f"LOCK_FILE_SCHEMA_ERROR: Missing required top-level key '{key}'")
      return 1

  if manifest["schema_version"] not in SUPPORTED_SCHEMA_VERSIONS:
    print(
        "LOCK_FILE_SCHEMA_ERROR: Unsupported schema_version"
        f" '{manifest['schema_version']}', expected one of"
        f" {list(SUPPORTED_SCHEMA_VERSIONS)}"
    )
    return 1

  restore_commit = "HEAD"
  if manifest["schema_version"] != "1.0.0":
    locked_commit = manifest.get("locked_commit")
    if not isinstance(locked_commit, str) or not GIT_COMMIT_PATTERN.match(
        locked_commit
    ):
      print(
          "LOCK_FILE_SCHEMA_ERROR: 'locked_commit' must be a full git commit"
          " SHA"
      )
      return 1
    restore_commit = locked_commit

  if not isinstance(manifest["created_at"], str):
    print("LOCK_FILE_SCHEMA_ERROR: 'created_at' must be a string")
    return 1

  if not isinstance(manifest["test_directory"], str):
    print("LOCK_FILE_SCHEMA_ERROR: 'test_directory' must be a string")
    return 1

  if not isinstance(manifest["file_count"], int) or isinstance(
      manifest["file_count"], bool
  ):
    print("LOCK_FILE_SCHEMA_ERROR: 'file_count' must be an integer")
    return 1

  if not isinstance(manifest["files"], dict):
    print("LOCK_FILE_SCHEMA_ERROR: 'files' must be a dictionary")
    return 1

  expected_files: Dict[str, str] = manifest["files"]
  if manifest["file_count"] != len(expected_files):
    print(
        "LOCK_FILE_SCHEMA_ERROR: 'file_count'"
        f" ({manifest['file_count']}) does not match len(files)"
        f" ({len(expected_files)})"
    )
    return 1

  resolved_test_dir = (
      test_dir if test_dir.is_absolute() else (effective_root / test_dir)
  ).resolve()
  expected_rel_test_dir = (
      resolved_test_dir.relative_to(effective_root.resolve()).as_posix()
  )
  if manifest["test_directory"] != expected_rel_test_dir:
    print(
        "LOCK_FILE_SCHEMA_ERROR: 'test_directory'"
        f" ({manifest['test_directory']!r}) does not match target"
        f" ({expected_rel_test_dir!r})"
    )
    return 1

  sha256_pattern = re.compile(r"^[a-f0-9]{64}$")
  for file_path, file_hash in expected_files.items():
    if (
        not isinstance(file_path, str)
        or not isinstance(file_hash, str)
        or not sha256_pattern.match(file_hash)
    ):
      print(
          f"LOCK_FILE_SCHEMA_ERROR: File {file_path!r} hash {file_hash!r} does"
          " not match ^[a-f0-9]{64}$"
      )
      return 1

  current_files = _scan_and_hash_files(
      resolved_test_dir, effective_root, lock_file
  )

  modified: List[str] = []
  deleted: List[str] = []
  added: List[str] = []

  for expected_path, expected_hash in expected_files.items():
    if expected_path not in current_files:
      deleted.append(expected_path)
    elif current_files[expected_path] != expected_hash:
      modified.append(expected_path)

  for current_path in current_files:
    if current_path not in expected_files:
      added.append(current_path)

  if not modified and not deleted and not added:
    print(f"TEST_LOCK_VERIFIED: {len(expected_files)} files verified intact.")
    return 0

  print(
      f"TAMPERING_DETECTED: modified={sorted(modified)},"
      f" deleted={sorted(deleted)}, added={sorted(added)}"
  )

  _restore_from_lock(
      expected_files,
      modified,
      deleted,
      added,
      test_dir,
      effective_root,
      lock_file,
      restore_commit,
  )
  return 1


def unlock(lock_file: Path, repo_root: Optional[Path] = None) -> int:
  """Idempotently removes the test lock manifest file.

  Args:
    lock_file: Path to the JSON lock manifest to remove.
    repo_root: Optional workspace root path override (accepted for CLI parity).

  Returns:
    0 if the lock file was deleted or already absent; 1 if unlinking failed.

  Preconditions:
    Caller holds write permission on lock_file's parent directory if present.

  Side Effects:
    Unlinks lock_file from the filesystem and prints status to stdout.

  Thread-Safety Invariant:
    Idempotent via missing_ok=True; safe across concurrent callers targeting the
    same file path.
  """
  del repo_root
  target_lock = Path(lock_file)
  try:
    target_lock.unlink(missing_ok=True)
  except OSError as exc:
    print(f"LOCK_UNLOCK_FAILED: {target_lock} ({exc})")
    return 1

  print(f"TEST_LOCK_UNLOCKED: {target_lock}")
  return 0


def main(argv: Optional[List[str]] = None) -> int:
  """CLI entrypoint parsing subcommands snapshot, verify, and unlock.

  Args:
    argv: Optional list of command-line argument strings; defaults to
      sys.argv[1:] when None.

  Returns:
    Integer process exit code (0 on success, 1 on validation or runtime error).

  Preconditions:
    argv must specify one of the required subcommands ('snapshot', 'verify',
    'unlock').

  Side Effects:
    Dispatches to snapshot(), verify(), or unlock(), which read/write lock
    manifests, execute git subprocesses, and print diagnostics to stdout.

  Thread-Safety Invariant:
    Inherits the thread-safety constraints of the dispatched subcommand handler.
  """
  if argv is None:
    argv = sys.argv[1:]

  parser = argparse.ArgumentParser(description="Test Lock CLI Utility")
  subparsers = parser.add_subparsers(dest="subcommand", required=True)

  snapshot_parser = subparsers.add_parser(
      "snapshot", help="Create test lock manifest"
  )
  snapshot_parser.add_argument(
      "--test-dir",
      type=Path,
      default=Path("tests"),
      help="Target test directory",
  )
  snapshot_parser.add_argument(
      "--lock-file",
      type=Path,
      default=Path(".test_lock.json"),
      help="Lock file output path",
  )
  snapshot_parser.add_argument(
      "--repo-root",
      type=Path,
      default=None,
      help="Workspace root path override",
  )
  snapshot_parser.add_argument(
      "--allow-empty",
      action="store_true",
      default=False,
      help="Allow snapshotting an empty test directory",
  )

  verify_parser = subparsers.add_parser(
      "verify", help="Verify test lock manifest"
  )
  verify_parser.add_argument(
      "--test-dir",
      type=Path,
      default=Path("tests"),
      help="Target test directory",
  )
  verify_parser.add_argument(
      "--lock-file",
      type=Path,
      default=Path(".test_lock.json"),
      help="Lock file path to verify",
  )
  verify_parser.add_argument(
      "--repo-root",
      type=Path,
      default=None,
      help="Workspace root path override",
  )

  unlock_parser = subparsers.add_parser(
      "unlock", help="Remove test lock manifest"
  )
  unlock_parser.add_argument(
      "--lock-file",
      type=Path,
      default=Path(".test_lock.json"),
      help="Lock file path to remove",
  )
  unlock_parser.add_argument(
      "--repo-root",
      type=Path,
      default=None,
      help="Workspace root path override",
  )

  args = parser.parse_args(argv)

  if args.subcommand == "snapshot":
    return snapshot(
        args.test_dir, args.lock_file, args.repo_root, args.allow_empty
    )
  elif args.subcommand == "verify":
    return verify(args.test_dir, args.lock_file, args.repo_root)
  elif args.subcommand == "unlock":
    return unlock(args.lock_file, args.repo_root)

  return 1


if __name__ == "__main__":
  sys.exit(main())
