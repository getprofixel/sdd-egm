# `/sdd-egm-spec-apply` Reference: Declarative Track (`declarative_infra`)

## Step 1: Pre-Flight Toolchain Check
* Probe for an IaC CLI binary (`<iac_cli>`) via `command -v terraform` with fallback to `command -v tofu` (`OpenTofu`) during Step 1 pre-flight before evaluating or authoring manifests. If neither `terraform` nor `tofu` is installed (exit 127/126), halt immediately with `HOST_TOOLCHAIN_MISSING`.

## Step 2: Red Phase — Track B: Declarative Track (`declarative_infra`)
1. **Non-Destructive Red Baseline Evaluation**:
   * Extract target manifest file paths from `* **Target File:** [<path>]` metadata bullets in `spec.md`.
   * Extract checklist of required cloud resource blocks from specification scenarios.
   * Never delete, rename, or truncate existing files.
   * Evaluate disk state:
     - `VERIFIED_ABSENT`: Target manifest files do not exist on disk (greenfield True Red baseline).
     - `VERIFIED_UNSATISFIED_DELTA`: Target manifests exist but lack one or more required cloud resource blocks (brownfield True Red baseline).
     - `NOT_APPLICABLE (PRESERVED_EXISTING)`: Target manifests already contain all required cloud resource blocks as active, functional code.
2. **Emit Declarative Baseline Diagnostic**:
   * Output `RED_PHASE_DECLARATIVE_BASELINE: status=<STATUS>, manifests_found=<count>, missing_directives=<count>`.

## Step 4: Green Phase — Track B: Declarative Track (`declarative_infra`)
1. **Manifest Authoring**:
   * If `red_phase_status` is `NOT_APPLICABLE (PRESERVED_EXISTING)` and not in Option 2 remediation, manifest authoring is bypassed to protect custom configurations.
   * If entering from Step 6 Option 2 (`operational_status: REMEDIATION_PENDING`), bypass guard is explicitly overridden, allowing targeted adjustments.
   * If `red_phase_status` is `VERIFIED_UNSATISFIED_DELTA`, `sdd_egm_green_implementer` performs additive non-destructive delta merging preserving existing resource blocks.
   * Otherwise `sdd_egm_green_implementer` authors manifests (`main.tf`, `variables.tf`, `outputs.tf`).
2. **Tiered Static Validation (`<iac_cli>` = `terraform` or `tofu`)**:
   * Scope commands to `<manifest_dir>`.
   * On Iteration 1: if `<iac_cli>` (`terraform` or fallback `tofu`) fails to spawn (exit 127/126), halt immediately with `HOST_TOOLCHAIN_MISSING`.
   * Tier 1 (Mandatory): `<iac_cli> fmt -check`. If exit code 3 (unformatted files), immediately execute `<iac_cli> fmt` in-place, verify exit code 0, and proceed without repair loops.
   * Tier 2 (Optional): `tflint --offline`. If `tflint` missing, gracefully bypass Tier 2 without tripping `HOST_TOOLCHAIN_MISSING`.
   * Tier 3 (Conditional): `<iac_cli> validate` (run strictly if `.terraform/` exists). If uninitialized providers detected (`Validation requires initialized providers`), autonomously degrade to Tier 1 (`<iac_cli> fmt -check`) and report `Status: PROVIDER_DEFERRED` in chat without halting.
3. **Two-Factor Semantic Directive Containment**:
   * Verify static validation exit code 0.
   * Inspect manifest: physically verify all specification cloud resource blocks are present as active, functional code. Empty manifests or commented stubs fail with `SEMANTIC_DIRECTIVE_MISSING: <missing_resources>`.
4. **Confirmation Bypass**:
   * Confirmation 2 is bypassed for `declarative_infra`, flowing directly to Step 5.

## Step 5: Post-Green Hygiene — Track C: Declarative Track (`declarative_infra`)
1. **Critic Bypass & Inline 4-Point Manifest Hygiene Audit**:
   * Procedural code critics (`sdd_egm_synthesizer_code_critic`) and Confirmation 3 are bypassed on `declarative_infra` cuts.
   * Orchestrator conducts active inline 4-point manifest hygiene audit:
     - Point 1 (Zero Plaintext Secrets): Scan for hardcoded API keys, tokens, or credentials.
     - Point 2 (Least-Privilege IAM): Verify IAM roles avoid wildcard administrative grants (`roles/owner`, `*`).
     - Point 3 (Network Perimeters): Verify explicit network boundaries, VPC perimeters, or authorized CIDR blocks.
     - Point 4 (Deterministic Resource Tags): Verify standard environment metadata tags.
   * Report findings in chat as advisory results.
