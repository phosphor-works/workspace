---
id: a-skipped-gpu-test-counts-as-passed
title: A GPU test with no Wayland display skips, and ctest counts it as passed
repos: [Afterglow]
domains: [test, render]
added: 2026-12-03
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

The renderer tests (`Render.*` in `afterglow_render_tests`) skip with `GTEST_SKIP` when no Wayland display or no
Vulkan device can be made, for example with `WAYLAND_DISPLAY` unset or `QT_QPA_PLATFORM=offscreen`. ctest then
prints `100% tests passed` and marks the test `Skipped` only in its own line. A new render test checked that way
merged with a wrong expected color (black, where the pane shows the theme background `#1c1c1c`) and failed on main
for the next session. Run the GPU tests on a headless KWin that you start, with `WAYLAND_DISPLAY` set to its
socket, as `tools/headless_native.py` does. Never use the session's display: it is the user's desktop. Look for
`(Skipped)` in the ctest log before you call a GPU test green.
