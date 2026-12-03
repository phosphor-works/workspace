---
id: nix-package-links-an-installed-phosphor-libs
title: The Nix package links an installed phosphor-libs, so a phosphor-libs target needs find_package
repos: [Afterglow, phosphor-engine-libs]
domains: [build, ci]
added: 2026-12-03
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

The Nix packages of Afterglow and phosphor-engine-libs build the pinned phosphor-libs as a derivation of its own
(`nix/phosphor-libs.nix`), which the shared CI caches, and link it with `-DPHOSPHOR_LIBS_INSTALLED=ON`. The presets,
the Arch CI and the workspace superbuild still add the tree. So a target that links a phosphor-libs target such as
`PhosphorPaths::PhosphorPaths` and relies on the tree to declare it builds everywhere but fails only the Nix job,
with "the target was not found". In phosphor-engine-libs, find the package first
(`if(NOT TARGET X::X) find_package(X CONFIG REQUIRED) endif()`). In Afterglow, add the package to
`AFTERGLOW_PHOSPHOR_PACKAGES` in `cmake/AfterglowDependencies.cmake`. An in-tree-only target, such as the
`phosphorwayland-qpa` plugin, needs `if(TARGET ...)`.

phosphor-libs' QML modules are STATIC and in the tree only: no export set holds them. A repository that links one
(`PhosphorAnimationQmlplugin`, `PhosphorIpcQmlplugin` in Lambent, PlasmaZones, phosphor-shell-libs and
phosphor-components) cannot link an installed phosphor-libs until phosphor-libs exports them or the Nix build uses
the SHARED variants.
