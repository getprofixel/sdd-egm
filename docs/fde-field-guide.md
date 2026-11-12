# FDE & Customer Engineering Field Guide

Repeatable engagement workflows for **Forward Deployed Engineers (FDEs)**, **Customer Engineers (CEs)**, and **Solutions Architects** using SDD-EGM during customer discovery workshops, rapid PoCs, brownfield codebase assessments, and delivery handoffs.

* **Visual deck for customer briefings**: [**29-Slide Overview Deck (`sdd-egm-overview.pdf`)**](assets/sdd-egm-overview.pdf)
* **Command flags & outputs**: [**Command Cheatsheet**](cheatsheet.md) · **Error recovery**: [**Troubleshooting**](troubleshooting.md)

---

## 1. Mapping SDD-EGM Artifacts to Customer Engagement Deliverables

| SDD-EGM Artifact | Customer Engagement Equivalent | Why It Helps in the Field |
| :--- | :--- | :--- |
| `docs/openspec/concepts_brief.md` (`HARDENED`) | **Technical Scoping & Milestone Charter** | Captures problem statement, explicit out-of-scope boundaries (non-goals), `TBD` SLAs, security/data invariants (`CINV-n`), and an ordered delivery DAG (`Cut 1 → Cut 2 → ...`). |
| `docs/openspec/specs/<cut>/design.md` | **Component Solution Design** | Fixes interfaces, schemas, external SDK/model versions, and how every goal (`G-n`) and invariant (`INV-n`) will be verified before code is written. |
| `docs/openspec/specs/<cut>/spec.md` | **Executable UAT / Acceptance Criteria** | Numbered RFC 2119 requirements (`REQ-XXXX`) with `[x]` checkboxes ticked only after automated tests or static validators pass. |
| `goldfish_brainstorm_report.md` & `goldfish_review_report.md` | **Architecture Risk Register & Decision Log** | Documents security, SRE, migration, cost, and agent-safety trade-offs alongside explicit disposition rationale. |
| `sdd_egm_audit_report.md` (artifact folder) | **Zero-Footprint Codebase Due Diligence Report** | Audits an existing customer repo or PR without modifying or adding a single file inside the customer's workspace. |

---

## 2. Four Time-Boxed Field Playbooks

### Playbook A: 60-Minute Live Customer Architecture Scoping
**Goal**: Turn an unstructured customer discovery call into a signed-off, dependency-ordered scoping brief (`concepts_brief.md`).

1. **Set stakeholder expectations before screen-sharing**: Interactive SDD-EGM design and triage skills (`brainstorm`, `concept-review`, `draft-and-discuss`, `review`) enforce **Tone & Critical Rigor**—the assistant will challenge vague assumptions and lead with risks rather than praising ideas. Frame this upfront for customer stakeholders (*"We use an adversarial architecture assistant to surface edge cases and scope creep live"*).
2. **Run Socratic scoping (`25–30 min`)**:
   ```bash
   /sdd-egm-brainstorm "<customer use case, known data sources, and compliance constraints>"
   ```
   * Keep unknown customer SLAs, data volumes, and latency budgets explicitly as `TBD`—the skill will never fabricate numbers.
   * Lock explicit **Non-Goals** in Stage 1; later review passes treat Section 2 Non-Goals as settled scope boundaries rather than missing features.
   * Assign `in_memory_library` to domain/pipeline cuts, `packaged_service` only to the runtime entrypoint cut, and `declarative_infra` to cloud provisioning cuts.
3. **Run the 10-reviewer stress-test & batch triage (`20–25 min`)**:
   ```bash
   /sdd-egm-concept-review
   ```
   * Select **`Option 1: Upfront Batching`** during live workshops so you don't step through 20+ findings one turn at a time. Resolve `🔴 Blockers` in Table 1 with the customer, defer cut-level details via `[DEFERRED_TO_CUT: <slug>]`, and batch-confirm Tables 3 and 4.

---

### Playbook B: Same-Day PoC / Demo Fast-Track (`~45–90 min`)
**Goal**: Deliver a working, unit-tested prototype slice on day one without full multi-cut ceremony or waiting on customer cloud/API credentials.

1. **Skip `brainstorm`, `concept-review`, and `review`** when building a single well-understood PoC slice:
   ```bash
   /sdd-egm-draft-and-discuss "ingest customer support tickets and classify urgency"
   /sdd-egm-spec ticket_urgency_classifier
   /sdd-egm-spec-apply ticket_urgency_classifier
   ```
2. **Choose `in_memory_library` for PoC core logic**: Picking `packaged_service` enforces `hadolint` installation, Dockerfile hardening, `SIGTERM` draining, and `/healthz` + `/readyz` separation. Keep core logic and agent workflows in `in_memory_library` cuts first; add a thin `packaged_service` wrapper cut only when containerizing.
3. **Use `EVAL_PENDING` when customer LLM API keys aren't provisioned yet**:
   * In Step 1 of `/sdd-egm-spec-apply`, choose **`Skip Live LLM Evaluations (EVAL_PENDING)`**.
   * SDD-EGM still executes the full Red → Test Audit → Lock → Green → Code Critic loop for deterministic logic and verifies that `tests/eval/` collects cleanly, marking `spec.md` as `sdd_status: EVAL_PENDING` (which **unblocks downstream cuts** in `/sdd-egm-guide`).
   * Keep `.test_lock.json` and `.test_lock.json.backup/` in place; once customer credentials are ready, re-run `/sdd-egm-spec-apply <cut>` to fast-path straight to `Step 4b` live evals and promote `spec.md` to `VERIFIED`.

---

### Playbook C: Zero-Footprint Customer Codebase or RFC Assessment
**Goal**: Assess an existing customer repository, pending branch diff, or Markdown RFC without polluting their repo.

* **Audit a customer repo or PR diff** (writes reports only to your Antigravity conversation artifact folder, never into the repo; works with `git`, `hg`, `jj`, or plain folders):
  ```bash
  # Targeted architectural or security question across code & tests
  /sdd-egm-audit src/ --focus "check tenant isolation, auth bypasses, and retry timeouts"

  # Customer prototype has no tests yet? Scope to --scope code to avoid the missing-tests blocker:
  /sdd-egm-audit src/ --scope code

  # Audit uncommitted branch changes (git, hg, or jj)
  /sdd-egm-audit --diff
  ```
  * *Large repo tip*: If a target directory has **>150 candidate files**, `/sdd-egm-audit` pauses and prints file counts per top-level folder so you can audit subsystem by subsystem (`src/api`, `src/worker`, etc.).
* **Stress-test an existing customer design doc or `/plan` output**:
  ```bash
  /sdd-egm-review docs/architecture/customer_rfc.md
  ```
  Runs the 8 design Goldfish reviewers directly on any Markdown file inside the workspace without requiring `docs/openspec/` setup.

---

### Playbook D: Customer Handoff & Repository Hygiene
Before handing a repository over to a customer engineering team:

1. **Run `/sdd-egm-guide doctor`** to verify there are no broken relative links, orphaned spec folders, or dependency cycles under `docs/openspec/`.
2. **Add transient SDD-EGM draft/lock entries to `.gitignore`** so scratch drafts and local lock backups are never committed:
   ```gitignore
   # SDD-EGM working drafts & local test-lock artifacts
   .concepts_brief_draft.md
   **/.design_draft.md
   .test_lock.json
   .test_lock.json.backup/
   .test_lock_quarantine/
   scratch/
   .tmp_probes/
   .env
   ```
3. **Keep permanent audit-trail artifacts tracked**: `docs/openspec/concepts_brief.md`, `docs/openspec/specs/<cut>/{design.md,spec.md,goldfish_review_report.md,test_audit_report.md,code_critic_report.md}` give the customer team traceable specifications, verified `[x]` requirement checkboxes, and documented security/architecture review dispositions.

---

## 3. Enterprise & Restricted Network Considerations

* **No autonomous cloud or container execution**: SDD-EGM skills and subagents never run `terraform apply`, `gcloud`, `aws`, `docker build`, or `podman build`. Infrastructure and container cuts validate offline via static linters (`hadolint`, `terraform fmt`/`validate`, `tofu fmt`/`validate`, `tflint --offline`) and print copy-pasteable runbooks for human execution.
* **Airgapped / restricted outbound web environments**:
  * Denied page fetches (`read_url_content`) degrade gracefully without raising blockers.
  * If outbound `search_web` itself is blocked in a restricted environment during `/sdd-egm-concept-review`, the **Algorithm** reviewer (`sdd_egm_gb_algorithm`) files a `🔴 Blocker` (`SOTA Literature Research Unfulfilled`) so the limitation is explicit rather than silent. During triage, mark that finding **`Reject`** with rationale *"Airgapped customer environment—external web search disabled"* to advance the brief to `HARDENED`.
* **API key hygiene for live evals**: SDD-EGM itself needs no `.env` file (it uses your Antigravity session models). If a target customer project uses `.env` for live `Test Tier: eval` runs, verify `git check-ignore .env` before creating it and remove `.env` (`rm -f .env`) once live eval verification finishes.
