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


_SYNTHESIZERS = ("architect", "review", "code_critic", "test_audit")
_REVIEWER = re.compile(r"\bsdd_egm_(?:gb|gr|code_auditor)_[a-z_]+\b")
_EXPECTED_INTERLEAVED_QUEUES = {
    "architect": [
        "sdd_egm_gb_subsystem_dag",
        "sdd_egm_gb_security",
        "sdd_egm_gb_algorithm",
        "sdd_egm_gb_agentic_safety",
        "sdd_egm_gb_yagni",
        "sdd_egm_gb_economics",
        "sdd_egm_gb_migration",
        "sdd_egm_gb_sre",
        "sdd_egm_gb_packaging",
        "sdd_egm_gb_infrastructure",
    ],
    "review": [
        "sdd_egm_gr_zoom_out",
        "sdd_egm_gr_comprehension",
        "sdd_egm_gr_boundary",
        "sdd_egm_gr_codebase_details",
        "sdd_egm_gr_hostile_critic",
        "sdd_egm_gr_operability",
        "sdd_egm_gr_implementation_readiness",
        "sdd_egm_gr_conciseness",
    ],
    "code_critic": [
        "sdd_egm_code_auditor_authenticity",
        "sdd_egm_code_auditor_runtime_resilience",
        "sdd_egm_code_auditor_general",
        "sdd_egm_code_auditor_prompt_governance",
        "sdd_egm_code_auditor_security",
        "sdd_egm_code_auditor_contract_readability",
        "sdd_egm_code_auditor_agentic_security",
    ],
    "test_audit": [
        "sdd_egm_code_auditor_test_rigor",
        "sdd_egm_code_auditor_test_maintainability",
        "sdd_egm_code_auditor_test_fidelity",
        "sdd_egm_code_auditor_eval_rigor",
    ],
}


def _host_path(host: str, path: str) -> str:
  """Resolves canonical `skills/sdd-egm-<short>/...` paths for `host`."""
  if host == "claude-code" and path.startswith("skills/sdd-egm-"):
    return "skills/" + path.removeprefix("skills/sdd-egm-")
  return path


def _read(host: str, path: str) -> str:
  return (harness_plugins.plugin_root(host) / _host_path(host, path)).read_text(
      encoding="utf-8"
  )


_BUILD = "skills/sdd-egm-build"
_WORKERS = f"{_BUILD}/references/procedural.md"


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

  def test_architecture_scope_and_lens_checks_match(self) -> None:
    """Compare the shared review policy, not provider-specific tool rules."""
    first, *others = harness_plugins.HARNESSES
    agents = harness_plugins.plugin_root(first) / "agents"
    lenses = sorted(agents.glob("sdd_egm_gb_*.md"))
    self.assertEqual(len(lenses), 10)
    scopes = set()
    for lens in lenses:
      with self.subTest(lens=lens.stem):
        path = f"agents/{lens.name}"
        scopes.add(self._shared_rule(path, "Architecture scope"))
        self._shared_rule(path, "Cut design")
        checks = []
        for host in (first, *others):
          body = _read(host, path).split("## Audit Checks", 1)[1]
          checks.append(" ".join(body.split("## Settled Decisions")[0].split()))
          self.assertEqual(checks[-1], checks[0], f"{host}/{path}")
    self.assertEqual(len(scopes), 1)
    scope = scopes.pop()
    self.assertIn("A missing mechanism is not a finding", scope)
    self.assertIn("missing ownership", scope)
    self.assertIn("violated hard constraints", scope)

  def test_architecture_triage_preserves_real_risks_not_recipes(self) -> None:
    gate = self._shared_rule(
        "agents/sdd_egm_synthesizer_architect.md", "Architecture filter"
    )
    self.assertIn("not a finding or a cut deferral", gate)
    self.assertIn("preserve the underlying risk", gate)
    self.assertIn("Never downgrade a system hazard", gate)
    self._shared_rule(
        "skills/sdd-egm-architect-review/SKILL.md", "Architecture triage"
    )
    self._shared_rule(
        "agents/sdd_egm_remediator_architect.md", "Architecture edits"
    )

  def test_rollout_and_reuse_without_fixed_recipes(self) -> None:
    draft = "skills/sdd-egm-architect/SKILL.md"
    plan = self._shared_rule(draft, "Rollout plan")
    review = self._shared_rule(
        "agents/sdd_egm_gb_migration.md", "Rollout review"
    )
    for rule in (plan, review):
      self.assertIn("what ships first", rule)
      self.assertIn("success or stop signal", rule)
      self.assertIn("recovery path", rule)
    reuse = self._shared_rule(
        "agents/sdd_egm_gb_yagni.md", "Reuse assessment"
    )
    self.assertIn("Search the repository", reuse)
    self.assertIn("maintenance cost", reuse)
    for host in harness_plugins.HARNESSES:
      with self.subTest(host=host):
        template = _read(host, draft).split("## 3. Technical Architecture")[1]
        self.assertIn("**Rollout:**", template.split("## 4. Review")[0])
        agents = harness_plugins.plugin_root(host) / "agents"
        for lens in agents.glob("sdd_egm_gb_*.md"):
          text = lens.read_text(encoding="utf-8")
          self.assertNotRegex(
              text,
              r"N <= 10|D_max|90%|Mandatory Incremental Testing Plan"
              r"|Zero-Downtime Rollout & Instant Rollback",
              lens.name,
          )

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

  def test_capacity_check_and_doctor_are_wired_on_every_host(self) -> None:
    """Check all entry points, including standalones and build re-audits."""
    reference = "skills/sdd-egm-guide/references/review-capacity.md"
    self._shared_rule(reference, "Review preflight")
    self._shared_rule(reference, "Capacity handling")
    self._shared_rule(reference, "Results")
    for host in harness_plugins.HARNESSES:
      for name in (
          "guide", "review", "architect-review", "build", "test-audit",
          "code-audit",
      ):
        with self.subTest(host=host, skill=name):
          skill = _read(host, f"skills/sdd-egm-{name}/SKILL.md")
          self.assertIn(_host_path(host, reference), skill)
          if name == "guide":
            self.assertIn("before any missing-docroot exit", skill)
          else:
            self.assertIn("relay `ReviewDispatch`", skill)
    codex = _read("codex", reference)
    self.assertIn("max_concurrent_subagents", codex)
    self.assertIn("excluding the main session", codex)
    self.assertIn("reserve one slot for the synthesizer", codex)
    self.assertIn("max_concurrent_threads_per_session = 6", codex)
    self.assertNotIn("codex_settings__update", codex)
    claude = _read("claude-code", reference)
    self.assertIn("CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS", claude)
    self.assertIn("CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH", claude)

  def test_dispatch_results_distinguish_capacity_from_batching(self) -> None:
    """A two-wide rolling review is not evidence of grouped delivery."""
    for name in _SYNTHESIZERS:
      path = f"agents/sdd_egm_synthesizer_{name}.md"
      self._shared_rule(path, "Reviewer window")
      rule = self._shared_rule(path, "Dispatch reporting")
      for mode in ("rolling", "batch", "serial", "unknown"):
        self.assertIn(f"`{mode}`", rule)
      for host in harness_plugins.HARNESSES:
        with self.subTest(host=host, agent=name):
          text = _read(host, path)
          self.assertIn('review_dispatch: "<ReviewDispatch>"', text)
          if host == "claude-code":
            self.assertIn("request background execution", text)
            self.assertIn("`run_in_background: true`", text)
          if host in ("claude-code", "codex"):
            self.assertNotIn("Wave 1", text)
            self.assertNotIn("FIFO batches", text)
          if name in ("test_audit", "code_critic"):
            self.assertGreater(text.count('"ReportPath":'), 0)
            self.assertEqual(
                text.count('"ReviewDispatch":'), text.count('"ReportPath":')
            )

  def test_synthesizer_queues_are_interleaved_and_aligned(self) -> None:
    """Every swarm queues Heavy and Light lenses in the same interleaved order."""
    item_re = re.compile(
        r"^\s*\d+\.\s+`(sdd[-_]egm[-_](?:gb|gr|code[-_]auditor)[-_][a-z0-9_-]+)`",
        re.M,
    )
    for name, expected_queue in _EXPECTED_INTERLEAVED_QUEUES.items():
      path = f"agents/sdd_egm_synthesizer_{name}.md"
      for host in harness_plugins.HARNESSES:
        with self.subTest(host=host, synthesizer=name):
          body = _read(host, path).split("<role>", 1)[1]
          found = [m.replace("-", "_") for m in item_re.findall(body)]
          self.assertEqual(found, expected_queue)

  def test_build_history_keeps_prior_test_and_audit_revisions(self) -> None:
    """Every track keeps path-scoped checkpoints and base-relative diffs."""
    self._shared_rule(f"{_BUILD}/SKILL.md", "Local checkpoints")
    reference = f"{_BUILD}/references/checkpoints.md"
    first = _read(harness_plugins.HARNESSES[0], reference)
    for host in harness_plugins.HARNESSES:
      with self.subTest(host=host):
        policy = _read(host, reference)
        self.assertEqual(policy, first)
        skill = _read(host, f"{_BUILD}/SKILL.md")
        procedural = _read(host, _WORKERS)
        infra = _read(host, f"{_BUILD}/references/infra.md")
        self.assertIn("references/checkpoints.md", skill)
        self.assertIn("git --literal-pathspecs commit --only", policy)
        self.assertIn("No VCS", policy)
        self.assertIn("Keep the original Red commit intact", policy)
        self.assertIn("CutBase", procedural)
        self.assertIn("RepairBase", procedural)
        self.assertIn("Manifest checkpoint", infra)
        self.assertIn("Checkpoint final status", skill)
        self.assertNotRegex(
            "\n".join((skill, procedural, infra, policy)),
            r"amend_files\(|--amend\b|jj squash|hg amend|--no-verify",
        )

  def test_test_audit_recheck_and_major_boundaries_match(self) -> None:
    """0-Blocker fixes use Elephant double-check; Blockers use full synthesizer swarms."""
    def shared_normalized_rule(label: str) -> str:
      first, *others = harness_plugins.HARNESSES
      marker = f"**{label}**:"

      def extract(host: str) -> str:
        text = _read(host, _WORKERS)
        self.assertEqual(text.count(marker), 1, f"{host}/{_WORKERS}: {label}")
        line = " ".join(text.split(marker)[1].splitlines()[0].split())
        if host == "claude-code":
          line = re.sub(
              r"sdd-egm-synthesizer-[a-z-]+",
              lambda m: m.group(0).replace("-", "_"),
              line,
          )
        return line

      expected = extract(first)
      self.assertTrue(expected, label)
      for host in others:
        self.assertEqual(extract(host), expected, f"{host}/{_WORKERS}: {label}")
      return expected

    major_rule = shared_normalized_rule("Major-only approval")
    for phrase in (
        "`BlockerCount == 0`",
        "do not automatically enter a Step 3.5 re-audit loop",
        "double-check Red's diff yourself as the Elephant",
        "do **not** launch a standalone auditor or re-run the test-audit swarm",
        "sdd_egm_synthesizer_test_audit",
    ):
      self.assertIn(phrase, major_rule)

    blocker_test_rule = shared_normalized_rule(
        "Blocker or locked-test re-audit (full synthesizer swarm only)"
    )
    for phrase in (
        "`BlockerCount > 0`",
        "never dispatch a standalone test auditor outside the synthesizer",
        "re-run the full `sdd_egm_synthesizer_test_audit` swarm",
    ):
      self.assertIn(phrase, blocker_test_rule)

    code_recheck_rule = shared_normalized_rule(
        "No-Blocker Elephant double-check vs. full swarm (Iteration >= 2)"
    )
    for phrase in (
        "Never dispatch a standalone code auditor outside the synthesizer",
        "`BlockerCount == 0`",
        "double-check Green's diff yourself as the Elephant",
        "`BlockerCount > 0`",
        "re-run the full `sdd_egm_synthesizer_code_critic` swarm",
    ):
      self.assertIn(phrase, code_recheck_rule)

    for host in harness_plugins.HARNESSES:
      with self.subTest(host=host):
        skill = _read(host, f"{_BUILD}/SKILL.md")
        procedural = _read(host, _WORKERS)
        checkpoints = _read(host, f"{_BUILD}/references/checkpoints.md")
        capacity = _read(host, "skills/sdd-egm-guide/references/review-capacity.md")
        synth = _read(host, "agents/sdd_egm_synthesizer_test_audit.md")

        # Anti-gaming boundary: relax/rewrite runs Step 4.5 (full swarm);
        # strictly additive or strengthening updates use Elephant double-check.
        self.assertIn("Locked-test weakening or rewrite", skill)
        self.assertIn("Additive or strictly strengthening test updates", skill)
        self.assertIn("double-check Red's diff", skill)
        self.assertIn("(no re-audit)", skill)
        self.assertIn("double-check Green's diff yourself", skill)
        self.assertNotIn("Existing-test fixes (editing/relaxing", skill)
        self.assertNotIn("required re-audit and baseline hash update", skill)

        # No standalone direct auditor launches anywhere in build/capacity docs.
        combined = "\n".join((skill, procedural, checkpoints, capacity))
        norm_build = "\n".join((skill, procedural)).replace("-", "_")
        for forbidden in (
            "Narrow Single-Auditor",
            "Optional Narrow Single-Reviewer",
            "single-auditor",
            "single-reviewer recheck",
            "direct recheck",
            "alone per",
            "alone via",
            "alone to verify",
        ):
          self.assertNotIn(forbidden, combined)
        for role in (
            "sdd_egm_code_auditor_general",
            "sdd_egm_code_auditor_test_rigor",
            "sdd_egm_code_auditor_test_fidelity",
            "sdd_egm_code_auditor_test_maintainability",
        ):
          self.assertNotIn(role, norm_build)

        # Synthesizer never turns Major-only results into CHANGES_REQUESTED.
        self.assertIn(
            "never emit `CHANGES_REQUESTED` for Major-only or Nit-only", synth
        )
        self.assertIn(
            "never return `CHANGES_REQUESTED` when `BlockerCount == 0`", synth
        )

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
