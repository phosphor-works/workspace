---
id: a-background-command-in-ash-reads-dev-null
title: In BusyBox ash, a background command reads /dev/null, also with <&0
repos: [all]
domains: [test, ci, nix]
added: 2026-12-04
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

In the Nix build sandbox, `/bin/sh` is BusyBox ash. Like dash, it gives a background command `/dev/null` as its
stdin before it applies the command's own redirections, so `cat <&0 >/dev/null &` reads `/dev/null` and ends at
once. Bash keeps the terminal there, so the same script works on a desktop. Afterglow's
`MuxClient.TransferCommandsThatTheWorkerDoesNotTakeHoldTheSession` drained the replies that way. On the aarch64 Nix
job the program sometimes ended before the last reply, the pane reset the transfer, and the OK status never came.
It never failed locally, and it cost a CI round and a session to find. In a test's `/bin/sh` script, read stdin in
the foreground (`exec cat >/dev/null`) and put the other work in the background.
