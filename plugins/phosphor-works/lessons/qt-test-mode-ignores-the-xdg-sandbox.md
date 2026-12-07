---
id: qt-test-mode-ignores-the-xdg-sandbox
title: QStandardPaths test mode writes to $HOME/.qttest, which the ctest XDG sandbox does not isolate
repos: [all]
domains: [test, cmake]
added: 2026-12-07
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

`QStandardPaths::setTestModeEnabled(true)` puts every writable location under `QDir::homePath() + "/.qttest"` and
ignores `XDG_CONFIG_HOME` and `XDG_DATA_HOME`. `phosphor_apply_test_isolation` sets only the `XDG_*` variables, so
all test-mode tests of a parallel ctest run share the real `~/.qttest`. One test's `init()` then deletes the files
of another. In PlasmaZones, `test_adopt_previous_locations` removed `.qttest/share/phosphor-works` while
`test_scrollingtemplate_store` saved into it. The symptom is a save that returns a null id after a
`QSaveFile` "write failed" warning, in a `ctest -j12` run only. The test passes alone. Give each test its own
`HOME` in the build tree (PlasmaZones: `plasmazones_give_tests_own_home`). To reproduce, run the two tests together
with `ctest -R '^(a|b)$' -j2 --repeat until-fail:200`.
