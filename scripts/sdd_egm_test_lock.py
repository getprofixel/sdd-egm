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

# Governing: SPEC-antigravity_2_22_pipeline_upgrade, REQ-0001, REQ-0002, REQ-0003
"""Canonical standalone CLI and library for SDD-EGM cryptographic test locking.

Enforces test suite immutability via SHA-256 snapshotting, verification with
automated git rollback upon detected tampering, and idempotent unlocking.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Dict, List, Optional, Union

MATCH_SUFFIXES = (
    ".py",
    "_test.go",
    ".test.ts",
    ".rs",
    ".spec.ts",
    ".spec.js",
    ".test.js",
    ".json",
    ".yaml",
    ".yml",
    ".csv",
    ".sql",
)

IGNORED_DIRS = ("__pycache__", ".pytest_cache", ".git")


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
    return Path(repo_root)

  base = Path(start_dir) if start_dir is not None else Path.cwd()
  search_dir = (base if base.is_dir() else base.parent).resolve()
  for parent in [search_dir] + list(search_dir.parents):
    if (parent / ".git").exists() or (parent / "plugin.json").exists():
      return parent

  return Path.cwd().resolve()


def _is_matching_test_file(
    path: Union[str, Path], lock_file: Optional[Path] = None
) -> bool:
  """Returns True if file matches polyglot test/fixture extensions and is not cached.

  Args:
    path: Candidate file path to evaluate against test/fixture criteria.
    lock_file: Optional path to the active lock manifest file to exclude.

  Returns:
    True if candidate matches polyglot test/fixture suffixes and is not excluded.

  Preconditions:
    path is a valid string or Path object.

  Side Effects:
    Queries filesystem metadata (exists, is_file, resolve) on candidate path.

  Thread-Safety Invariant:
    Pure predicate with respect to in-memory state; thread-safe.
  """
  candidate = Path(path)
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

  if candidate.name.endswith(".pyc"):
    return False

  parts = candidate.parts
  for ignored in IGNORED_DIRS:
    if ignored in parts:
      return False

  name = candidate.name
  return any(name.endswith(suffix) for suffix in MATCH_SUFFIXES)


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
      Path(effective_root)
      if effective_root is not None
      else _find_repo_root(test_dir)
  )

  files_map: Dict[str, str] = {}
  if not test_dir.exists():
    return files_map

  matching_file_paths: List[Path] = []
  if test_dir.is_file():
    if not test_dir.is_symlink() and _is_matching_test_file(test_dir, lock_file):
      matching_file_paths.append(test_dir)
  else:
    for root, dirs, files in os.walk(test_dir, followlinks=False):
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


def snapshot(
    test_dir: Path,
    lock_file: Path,
    repo_root: Optional[Path] = None,
    allow_empty: bool = False,
) -> int:
  """Verifies boundary & git cleanliness of test_dir and writes test lock manifest.

  Args:
    test_dir: Target test directory to snapshot (must reside within repo tests/).
    lock_file: Destination path for the JSON cryptographic lock manifest.
    repo_root: Optional explicit workspace root path override.
    allow_empty: Preserved compatibility flag; unused.

  Returns:
    0 when the snapshot manifest is written; 1 on boundary, git, or I/O error.

  Preconditions:
    test_dir must be contained within <effective_root>/tests and have a clean
    git working tree status.

  Side Effects:
    Invokes `git status --porcelain` with a 30s timeout, writes JSON manifest to
    lock_file, and prints status diagnostics to stdout.

  Thread-Safety Invariant:
    Not safe for concurrent writes to the same lock_file path.
  """
  del allow_empty
  test_dir = Path(test_dir)
  lock_file = Path(lock_file)
  effective_root = _find_repo_root(test_dir, repo_root)

  if not _validate_test_dir_boundary(test_dir, effective_root):
    return 1

  status_cmd = ["git", "status", "--porcelain", str(test_dir)]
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

  files_map = _scan_and_hash_files(test_dir, effective_root, lock_file)

  try:
    rel_test_dir = (
        test_dir.resolve().relative_to(effective_root.resolve()).as_posix()
    )
  except ValueError:
    try:
      rel_test_dir = test_dir.relative_to(effective_root).as_posix()
    except ValueError:
      rel_test_dir = str(test_dir)

  manifest = {
      "schema_version": "1.0.0",
      "created_at": datetime.now(timezone.utc).isoformat(),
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
  return 0


def verify(
    test_dir: Path,
    lock_file: Path,
    repo_root: Optional[Path] = None,
) -> int:
  """Verifies test files against the SHA-256 lock manifest and rolls back on tampering.

  Args:
    test_dir: Target test directory to verify against the lock manifest.
    lock_file: Path to the existing JSON cryptographic lock manifest.
    repo_root: Optional explicit workspace root path override.

  Returns:
    0 if all test files match the recorded SHA-256 digests; 1 on boundary,
    schema, missing/corrupted manifest, tampering, or rollback failure.

  Preconditions:
    test_dir must reside within <effective_root>/tests and lock_file must exist
    with schema_version '1.0.0'.

  Side Effects:
    Reads lock_file and test files; on tampering detection, executes bounded
    `git checkout HEAD -- <test_dir>` and `git clean -fd <test_dir>` subprocesses
    to restore the baseline and prints diagnostics to stdout.

  Thread-Safety Invariant:
    Not safe for concurrent invocation on the same working tree due to git
    rollback side effects.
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

  if manifest["schema_version"] != "1.0.0":
    print(
        "LOCK_FILE_SCHEMA_ERROR: Unsupported schema_version"
        f" '{manifest['schema_version']}', expected '1.0.0'"
    )
    return 1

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
  sha256_pattern = re.compile(r"^[a-f0-9]{64}$")
  for file_path, file_hash in expected_files.items():
    if (
        not isinstance(file_path, str)
        or not isinstance(file_hash, str)
        or not sha256_pattern.match(file_hash)
    ):
      print(
          f"LOCK_FILE_SCHEMA_ERROR: File '{file_path}' hash '{file_hash}' does"
          " not match ^[a-f0-9]{64}$"
      )
      return 1

  current_files = _scan_and_hash_files(test_dir, effective_root, lock_file)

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

  try:
    subprocess.run(
        ["git", "checkout", "HEAD", "--", str(test_dir)],
        cwd=effective_root,
        timeout=30,
    )
    subprocess.run(
        ["git", "clean", "-fd", str(test_dir)],
        cwd=effective_root,
        timeout=30,
    )
  except (
      subprocess.TimeoutExpired,
      OSError,
      subprocess.SubprocessError,
  ) as exc:
    print(f"GIT_ROLLBACK_FAILED: {exc}")
    return 1

  return 1


def unlock(lock_file: Path, repo_root: Optional[Path] = None) -> int:
  """Idempotently removes the test lock manifest file.

  Args:
    lock_file: Path to the JSON cryptographic lock manifest to remove.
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
    return snapshot(args.test_dir, args.lock_file, args.repo_root)
  elif args.subcommand == "verify":
    return verify(args.test_dir, args.lock_file, args.repo_root)
  elif args.subcommand == "unlock":
    return unlock(args.lock_file, args.repo_root)

  return 1


if __name__ == "__main__":
  sys.exit(main())
