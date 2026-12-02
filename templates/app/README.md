<!-- SPDX-FileCopyrightText: @YEAR@ Phosphor Works Team -->
<!-- SPDX-License-Identifier: @LICENSE@ -->

# @REPO@

@DESCRIPTION@

## Features

- The first feature of @REPO@, in one sentence.

## Install

Build and install @REPO@ from source:

```sh
cmake --workflow --preset release
cmake --install build-release
```

## Build

```sh
cmake --workflow --preset dev
```

This command configures into `build/`, builds and runs the tests. It needs CMake 3.25, Ninja, Qt 6.10 and the KDE
Extra CMake Modules. The first configure downloads the pinned phosphor-libs.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) tells how to propose a change, which licenses apply, and how to sign off your
commits.

## License

@LICENSE@. The license texts are in `LICENSES/`.
