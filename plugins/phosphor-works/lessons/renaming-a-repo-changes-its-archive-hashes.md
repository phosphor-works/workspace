---
id: renaming-a-repo-changes-its-archive-hashes
title: Renaming a GitHub repository changes the SHA-256 of every archive of it
repos: [workspace, phosphor-shader-packs, phosphor-libs, PlasmaZones, Lambent, packaging]
domains: [build, packaging, ci]
added: 2026-11-29
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

GitHub names the top folder of an `archive/<commit>.tar.gz` after the repository. The rename of
phosphor-surface-packs to phosphor-shader-packs gave every old commit a new archive hash, so every pin of it failed
on a fresh download: CPM without a cache, each Nix check and the packaging recipes. The redirect of the old URL does
not help, because the hash is what fails. A commit of phosphor-libs that pins the old hash stays broken, so every
tree that builds it with its tests must move its phosphor-libs pin. Before a rename, list each pin of the repository
in every repository (`git grep <old hash>`), and plan the new pins and the phosphor-libs pin moves as one change set.
