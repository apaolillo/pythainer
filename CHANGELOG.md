# Changelog

All notable changes to pythainer will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `apt_mirror` parameter on `get_user_builder()` and `get_min_user_builder()`
  (and reusable `switch_apt_mirror()` helper) to swap the default Ubuntu APT
  mirror before the first `apt-get update`, which is useful when
  `archive.ubuntu.com` is slow or under incident. A common choice is
  `mirror://mirrors.ubuntu.com/mirrors.txt` for automatic geographic
  mirror selection. `security.ubuntu.com` is left untouched.
- `heredoc_file()` helper in `pythainer.builders.utils`, which writes a text
  file into the image from a string or from a host file. The content is
  embedded in the Dockerfile as a here-document, so it needs no build
  context.

### Changed

- `realsense2_lib_install_from_src()` now installs librealsense v2.59.2 by
  default (was v2.55.1). v2.55.1 declares a CMake minimum of 3.1.0, which
  CMake 4 rejects; v2.59.2 builds with CMake 3.27.9 and with CMake 4.5.2.
- Default `cmake_version` of `get_user_builder()` and `get_user_gui_builder()`
  is now 4.5.2 (was 3.27.9). CMake 3.27.9 does not compile with the GCC 15
  of `ubuntu:26.04`, so both builders failed there with their default
  arguments. CMake 4 rejects projects that declare a minimum version below
  3.5: pass `cmake_version` explicitly to build such a project.
- Default `version` of `qemu_builder()` is now 11.2.0 (was 10.0.2). QEMU
  11.2.0 needs Python 3.12 or newer to configure, so the default builds on
  `ubuntu:24.04` and `ubuntu:26.04` but no longer on `ubuntu:22.04`: pass
  `version="10.0.2"` to build QEMU there.
- The LLVM example (`examples/llvm_container.py`) now targets LLVM 23.1.8
  (was 19.1.0) and bounds its compile jobs by the memory of the build
  machine (one job per 4 GB of RAM, two link jobs): one job per CPU can
  exhaust the RAM of a machine with many cores. Its image now comes with a
  small `add.mlir` file to try the tools on. The VTune example
  (`examples/intel_vtune.py`) exposes a `get_builder()` function, takes its
  runner from the builder and names its image `vtune` (was `pythainertest`).

### Fixed

- `scripts/install_venv.sh` now installs pythainer itself, in editable mode
  with its test dependencies. The venv it created could not import
  pythainer, so the unit tests and the `pythainer` command did not run
  there.
- `qemu_builder()` with its default arguments did not give a working QEMU on
  `ubuntu:22.04` nor on `ubuntu:26.04`. It now builds QEMU 10.0.2 on 22.04,
  24.04 and 26.04:
  - `libgdk-pixbuf2.0-dev`, a transitional package gone in 26.04
    (`E: Package 'libgdk-pixbuf2.0-dev' has no installation candidate`),
    became `libgdk-pixbuf-2.0-dev`, and `libncursesw5-dev` (a virtual package
    since 24.04) became `libncurses-dev`.
  - `qemu_dependencies()` now includes `libfdt-dev`: without it QEMU builds
    its bundled libfdt, which does not compile on 26.04
    (`-Werror=discarded-qualifiers`).
  - `qemu_dependencies()` now includes `python3-tomli`, which QEMU's
    configure needs with the Python 3.10 of 22.04.
  - `qemu_builder()` runs `ldconfig` after `make install`: on 22.04 the
    system emulators loaded the libslirp of the distribution instead of the
    newer one QEMU installs, and did not start.
- `vtune_builder()` failed on `ubuntu:24.04` and `ubuntu:26.04`, and now
  builds on 22.04, 24.04 and 26.04:
  - `libasound2` has no installation candidate since 24.04 (the library is
    packaged as `libasound2t64` there); the list now names `libasound2-dev`,
    which exists on the three releases and pulls the right runtime library.
  - `libgdk-pixbuf2.0-dev`, a transitional package gone in 26.04, became
    `libgdk-pixbuf-2.0-dev`.
  - `apt-key` no longer exists on 26.04; the Intel repository key is now
    stored in its own keyring and referenced with `signed-by`.
- `rtde_lib_install_from_src()` failed on `ubuntu:24.04`: the pybind11
  fetched by its default ur_rtde release, 1.5.8, needs Python's `distutils`,
  which Python 3.12 removed. CMake 4 also rejects that pybind11. The default
  is now upstream commit `c170932`, which fixes both; the latest release,
  1.6.0, does not.
- `gui_runner()` no longer passes an environment variable named after the
  host's `XAUTHORITY` path, which had no effect, and no longer prints the
  list of input devices.

## [0.0.7] - 2026-03-28

### Added

- Image squashing via multi-stage builds to eliminate layer bloat (`DockerBuilder.squash()`).
- Shallow clone option in `project_git_clone()` for faster builds and smaller images.
- Minimal user builder (`get_min_user_builder()`) for lightweight images.
- Container name used as hostname in runners.
- LiME (Linux Memory Extractor) example builder.
- CITATION.cff and JOSS badge in README.

### Changed

- QEMU example dependencies are now feature-aware, derived from `--enable`/`--disable` flags.
- Ubuntu user setup factored into reusable `configure_ubuntu_user` helper.
- Relaxed lower bounds on `black`, `click`, and `isort` dependencies; bumped dev tools.
- Shallow clone now uses `git clone --branch <ref>` to correctly fetch tags and branches.
- Release procedure updated to exclude virtual environments from Hatchling builds.

### Fixed

- Duplicate apt packages are now deduplicated before rendering into Dockerfile.
- Runner forces UID and GID for root user.
- CMake options merge crash when `extra_cmake_options` is `None`.
- Package cleanup removes the generated `.deb` file instead of the bare package name.

## [0.0.6] - 2026-01-08

### Added

- Docker build enhancements:
  - Proper `COPY` support via a staged build context (`builder.copy()`).
  - Support for `RUN --mount` clauses (BuildKit), including SSH agent forwarding.
- Pythainer examples:
  - QEMU example updated with `libslirp` dependency for reliable networking.
  - Minimal integration of Intel VTune within containers.
- Nix support, enabling reproducible builds and development environments.

### Changed

- User handling during Docker builds:
  - More robust deletion of users by UID instead of UID:GID.
  - Avoid passing UID/GID equal to 0 to Docker builds.
- Documentation:
  - Significant README improvements following JOSS review feedback.
  - Added JOSS paper sources under `doc/joss25/`.

## [0.0.5] - 2025-09-15

### Added

- CLI: new `pythainer` command with:
  - `run` to compose builders/runners and execute directly.
  - `scaffold` to generate a build+run Python script (formatted with black/isort).
- Builders:
  - New QEMU builder.
  - New Rust builder (with optional `nightly=True`).
  - NVIDIA Nsight install helper.
  - Package installer helpers: .deb, TensorRT, cuDNN.
  - Support for `unminimize` on Ubuntu 24.
  - Configurable local path for `git clone`.
- Composition:
  - In-place OR operator `|=` to compose partial builders.
- Runners:
  - Personal runner improvements (dotfiles, optional shell history preservation).
  - Ability to run shell commands before entering the interactive session.
- QEMU builder:
  - Customizable configure flags via `enables`/`disables`.
  - Default user-mode networking enabled (`--enable-slirp`).
- CI/CD:
  - New `tests.yml` workflow (Python matrix) and Docker-gated integration job.
  - Separate lint/check workflow (codefmt).
  - Added Ruff and mypy into checks; extras `[test]` and `[dev]` for local/CI parity.
- Tests:
  - Typed unit tests for deterministic Dockerfile rendering and CLI behavior.
  - Integration smoke test building a tiny Alpine image.
  - Additional LLVM container test.
- Docs:
  - README overhaul (motivation, installation, examples, runners, CLI, badges).
  - ROADMAP updated.
  - Moved runnable example scripts into `examples/` (LLVM/MLIR, QEMU).

### Changed

- Public API: expose Click command group as `cli` (keep `main` as entry-point alias).
- Builders/utils: more generic CMake handling and extra CMake options for example installers.
- Linting/formatting: address warnings and formatting issues across the codebase.

### Fixed

- macOS: detect Docker path reliably when `docker` is not in the default PATH.
- Builders: fix bug in `unminimize`.
- Examples: realSense build/container fixes.
- Dockerfile COPY: minor follow-up fixes after introducing COPY support.

## [0.0.4] - 2024-07-30

- Add example libs: librealsense and OpenCV

## [0.0.3] - 2024-06-15

- Option in docker builders to use or not the docker buildkit;
- Optional passing of UID/GID for the docker user;
- Method to get a concrete docker runner from docker builder;
- DockerfileDockerBuilder: new kind of docker builder that builds the image from a given dockerfile.

## [0.0.2] - 2024-04-25

Updated example in README.

## [0.0.1] - 2024-04-25

Initial release.
