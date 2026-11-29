---
id: shader-packs-check-does-not-compile-glsl
title: phosphor-shader-packs' check.py does not compile GLSL or check the schema
repos: [phosphor-shader-packs, phosphor-engine-libs, PlasmaZones]
domains: [shader, test]
added: 2026-11-24
---
<!-- SPDX-FileCopyrightText: 2026 Phosphor Works Team -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

`scripts/check.py` checks ids, files, includes, SPDX and curve names only. GLSL compilation is
`phosphor-pack-validate` from phosphor-engine-libs, and the metadata schema gate (`scripts/validate-json-schemas.py`)
runs only in PlasmaZones, against the commit it pins. Before a pull request that changes GLSL or metadata, run
`phosphor-pack-validate` over the changed packs, and the schema gate with `PHOSPHOR_SHADER_PACKS_DIR=<checkout>`.
