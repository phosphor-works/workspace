---
id: cap-builds-so-oomd-does-not-kill-the-session
title: Cap heavy builds and tests, or systemd-oomd kills the user's session
repos: [all]
domains: [build, test]
added: 2026-11-24
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

A session can run in the cgroup of the user's terminal. When builds and tests filled memory and swap, systemd-oomd
killed that whole unit four times, and every Afterglow window of the user closed. Afterglow now starts each pane in
a systemd scope of its own (`Terminal.paneScopes`), so systemd-oomd ends only the session's pane. That still ends
the session, and other terminals have no such scopes. Run heavy builds and tests in
`systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=0`, inside the shared lock
`flock ~/.cache/phosphor-works-tmp/build.lock`, so that only one build runs at a time. Some test files need about
2.5 GB each to compile, so memory limits the job count: `-j8` for a Debug build, and `-j6` for a `relwithdebinfo`
build or a whole Afterglow build with its tests.
