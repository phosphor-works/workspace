---
id: nix-package-links-an-installed-phosphor-libs
title: The Nix package links an installed phosphor-libs, so a phosphor-libs target needs find_package
repos: [Afterglow, Lambent, PlasmaZones, phosphor-engine-libs, phosphor-shell-libs, phosphor-components]
domains: [build, ci]
added: 2026-12-03
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

The Nix packages of Afterglow, Lambent, PlasmaZones, phosphor-engine-libs, phosphor-shell-libs and
phosphor-components build the pinned phosphor-libs as a derivation of its own (`nix/phosphor-libs.nix`, in Lambent
`packaging/nix/phosphor-libs.nix`), which the shared CI caches, and link it with `-DPHOSPHOR_LIBS_INSTALLED=ON`. The
presets, the Arch CI and the workspace superbuild still add the tree. So a target that links a phosphor-libs target
such as `PhosphorPaths::PhosphorPaths` and relies on the tree to declare it builds everywhere but fails only the Nix
job, with "the target was not found". Add the package to the list that the root finds: `AFTERGLOW_PHOSPHOR_PACKAGES`,
`LAMBENT_PHOSPHOR_PACKAGES`, `PLASMAZONES_PHOSPHOR_PACKAGES` or `PHOSPHOR_SHELL_LIBS_PHOSPHOR_PACKAGES`. In
phosphor-engine-libs, find the package first (`if(NOT TARGET X::X) find_package(X CONFIG REQUIRED) endif()`). An
in-tree-only target, such as the `phosphorwayland-qpa` plugin, needs `if(TARGET ...)`.

Find the packages at the top of the tree. The targets of a package exist only in the directory that finds it and
below, and a static QML module passes its links on to the link of each program. A `find_package` in one library's
directory left the static plugin of a sibling library with Qt's warning "the non-existent target
'PhosphorAnimation::PhosphorAnimation' was encountered".

phosphor-libs 0.2.0 exports its STATIC QML modules: `PhosphorAnimation::PhosphorAnimationQml` and the plugin
`PhosphorAnimationQmlplugin` (the package config makes the Qt name an alias), and the same for `PhosphorIpc`,
`PhosphorSurfaceQuick` and `PhosphorControl`. Link them by the same names as in the tree. Do not switch the Nix
build to the SHARED variants.

phosphor-shell-libs (after 0.1.0) does the same for its 14 STATIC QML modules, and each surface library
(`PhosphorShellBar` and the others) has a package of its own. Lambent's Nix package builds it as a derivation of its own
too (`packaging/nix/phosphor-shell-libs.nix`) and links it with `-DPHOSPHOR_SHELL_LIBS_INSTALLED=ON`, which finds
`LAMBENT_SHELL_LIBS_PACKAGES`. The installed packages define only the namespaced module names. A bare
`PhosphorShellBarQml` links in the tree but not in the Nix job: write `PhosphorShellBar::PhosphorShellBarQml`. Only the
plugin keeps its bare Qt name.
