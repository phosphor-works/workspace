---
id: no-checks-is-evidence-only-without-pr-ci
title: A pull request with no checks is untested, unless its repository has no pull request CI
repos: [all]
domains: [ci]
added: 2026-12-02
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

`tools/pr-wait --merge` counted a pull request as one with no checks after `--no-checks` seconds (600) and merged
it. The GitHub Actions queue started pull request CI 10 to 25 minutes late, so six pull requests merged before any
check ran: Afterglow#189, #193 and #194, PlasmaZones#1380, design-language#35 and packaging#33. workspace#120 fixed
it: `repo_has_pr_ci` asks whether a workflow runs on `pull_request`, and only a repository with none ends as
no-checks. The rule: an absence of checks is evidence only when the repository has no pull request CI. In a
repository with CI, a pull request with no checks is still waiting, so do not merge it.
