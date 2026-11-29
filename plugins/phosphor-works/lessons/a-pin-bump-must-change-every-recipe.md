---
id: a-pin-bump-must-change-every-recipe
title: A branding or shader-packs pin bump must change every recipe too
repos: [PlasmaZones, Lambent, branding, phosphor-shader-packs, phosphor-libs, phosphor-engine-libs]
domains: [build, packaging]
added: 2026-11-24
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

A repository repeats each pin outside CMake. A bump of branding or phosphor-shader-packs changes
`cmake/<Project>Dependencies.cmake` and the packaging: PlasmaZones' `nix/package.nix`, and `arch/PKGBUILD`,
`arch/PKGBUILD.git` and `rpm/plasmazones.spec` (and `debian/copyright` for branding) in `plasmazones/` of the
packaging repository, on a branch with the same name, and Lambent's `packaging/nix/package.nix`. phosphor-libs and
phosphor-engine-libs pin phosphor-shader-packs for their tests, and their `nix/package.nix`, and those of the trees
that build phosphor-libs with its tests (phosphor-shell-libs, phosphor-components), carry that archive too.
PlasmaZones' dep-pins conventions rule names a recipe that misses the new pin.
