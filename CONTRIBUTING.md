<!--
 Copyright 2026 Google LLC

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at

     https://www.apache.org/licenses/LICENSE-2.0

 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# How to contribute

We'd love to accept your patches and contributions to this project.

## Before you begin

### Sign our Contributor License Agreement

Contributions to this project must be accompanied by a
[Contributor License Agreement](https://cla.developers.google.com/about) (CLA).
You (or your employer) retain the copyright to your contribution; this simply
gives us permission to use and redistribute your contributions as part of the
project.

If you or your current employer have already signed the Google CLA (even if it
was for a different project), you probably don't need to do it again.

Visit <https://cla.developers.google.com/> to see your current agreements or to
sign a new one.

All submissions to Google Open Source projects need to follow Google's
Contributor License Agreement (CLA), which covers any original work of
authorship included in the submission. This doesn't prohibit the use of coding
assistance tools, including tool-, AI-, or machine-generated code, as long as
these submissions abide by the CLA's requirements.

### Review our community guidelines

This project follows
[Google's Open Source Community Guidelines](https://opensource.google/conduct/).

## Contribution process

### One plugin per harness

This repository holds one plugin per harness under `harnesses/`: `antigravity/`,
`claude-code/`, and `codex/`. All three provide the same skills and agents, each
written in its harness's own terms. When a change applies across harnesses, make
it in every plugin folder in the same pull request, and run
`python3 -m unittest discover -s tests -t .` before you send it.

Keep shared workflow rules together across the three plugins. The
[parity tests](tests/test_harness_parity.py) compare named rules, reviewer
assignments, severity criteria and remediation messages. Keep host-specific
calls and permissions separate from shared rules. For an intentional difference,
document the host limitation and test the exception narrowly. Run the same
helper fixtures on all hosts.

### Code reviews

All submissions, including submissions by project members, require review. We
use GitHub pull requests for this purpose. Consult
[GitHub Help](https://help.github.com/articles/about-pull-requests/) for more
information on using pull requests.
