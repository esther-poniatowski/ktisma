# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Option `-c`, `--config`: names the workspace-root configuration file, relative to the current
  folder, in place of the places of the root. Every command that reads the configuration accepts
  the option. A named file that does not exist stops the command with exit code `2` and the
  diagnostic `missing-config`. Ktisma still reads the overlays between the root and the source
  directory.
- `ktisma tex resolve`: returns the absolute path of a declared entry point only after the selected
  snapshot and named provider pass their checks.
- `ktisma check-log`: checks recursively discovered LaTeX logs against a zero baseline and reports
  selected measurement channels. A log that is not valid UTF-8, such as a pdfTeX log splitting a
  multi-byte character at a line wrap, is read with each invalid byte sequence replaced by `�`.
- Placeholders in output paths: the output path of a `% !ktisma output` magic comment and the
  targets of `[routes]` expand `{stem}`, `{artifact}` and every key of the new `[placeholders]`
  table. `{artifact}` names the nearest ancestor directory matching `[routing].artifact_dirs`.
  An unresolved placeholder stops the build before compilation with an `unresolved-placeholder`
  error.
- Editor guide: viewing the build-directory PDF in LaTeX Workshop when the routed output is renamed.
- Configuration key `state_dir`: places the state folder, which holds the TeX snapshots, the pointer
  `tex-current` and the lock of `ktisma tex install`, as a path relative to the workspace root. The
  default stays `.ktisma`. Only the workspace-root file may set the key: an overlay or a
  command-line layer that sets it stops the command with exit code `2` and the diagnostic
  `state-dir-not-root`. A path that is absolute, holds `..`, or names the root itself stops the
  command with the diagnostic `invalid-state-dir`. The key is an optional addition to both
  `ktisma:configuration@1` and `ktisma:configuration@2`, so every valid file stays valid and is read
  as before. A change of the key neither reads nor deletes the former folder: move it to keep the
  installed snapshots, or run `ktisma tex install` again.

### Changed

The command line follows the shared command-line conventions of the workspace. Every renamed name
below loses its former name in this release, without an alias, a fallback or a warning.

- **Configuration file renamed.** Every configuration file is now named `ktisma.toml`, without the
  leading dot: the workspace-root file and every overlay. A file named `.ktisma.toml` is no longer
  read and no longer marks a workspace root, and Ktisma then runs on its built-in defaults without
  a warning. Consumers must rename each `.ktisma.toml` file to `ktisma.toml`, for instance with
  `git mv .ktisma.toml ktisma.toml`.
- **Format marker `_schema`.** Every configuration file declares its format as its first key:
  `_schema = "ktisma:configuration@1"` or `_schema = "ktisma:configuration@2"`. The key replaces
  `schema_version`, which is retired without an alias. The outermost file of a workspace must
  declare the key; the file of a nested folder may omit it. A missing or unsupported value stops the
  command with exit code `2` and a message that names the expected value, and a file that still
  carries `schema_version` receives the value to write. An outermost file that lacks the key was
  read as version 1 before this release. Consumers must rewrite each `schema_version = N` line as
  `_schema = "ktisma:configuration@N"`.
- The receipt of a TeX snapshot declares `_schema = "ktisma:tex-dependencies@1"`. A receipt in
  another format, including one that carries `schema_version`, counts as stale: `tex check` reports
  it, and `tex install` regenerates the snapshot.
- **Breaking:** [Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md) locates the workspace
  root and every `ktisma.toml`, the workspace-root file and each overlay alike. Each folder holds its
  file in `ktisma.toml`, in `.config/ktisma.toml`, or in `config/ktisma.toml`. When two places of
  one folder hold a file, an overlay folder included, the command stops with exit code `2` and the
  diagnostic `competing-places`. That diagnostic replaces `competing-config-files`.
- **Breaking:** Ktisma stops reading `config/tools/ktisma.toml`, and reads each `ktisma.toml` only
  at the places of its folder. The option `--config` names a workspace-root file kept in another
  folder. An overlay kept in another folder must move to one of the places of its own folder.
- **Breaking:** Ktisma requires the Python package Hodegos. Hodegos, like Ktisma, depends on the
  standard library only. A vendored copy run with `python3` needs Hodegos installed for that
  interpreter.
- Ktisma no longer expands a literal `~` in `KTISMA_ROOT`. Every resolved root now has its
  symbolic links resolved, the fallback to the current folder included.
- The option `--workspace-root` is renamed `--root`, with the short form `-r`, on every command that
  takes it: `build`, `inspect engine`, `inspect route`, `clean`, `doctor`, `batch`, `variants`,
  `init`, `tex install`, `tex check`, `tex inspect` and `tex resolve`. `--workspace-root` is
  rejected as an unknown option, with exit code `2`.
- The environment variable `KTISMA_WORKSPACE_ROOT` is renamed `KTISMA_ROOT`. The former variable is
  ignored.
- The flag `--json` is replaced by `--format {text,json}`, with `text` as the default, on every
  command that took `--json`: `build`, `inspect engine`, `inspect route`, `doctor`, `batch`,
  `variants`, `tex install`, `tex check`, `tex inspect` and `tex resolve`. The output of
  `--format json` is identical to the former output of `--json`. `--json` is rejected as an unknown
  option, with exit code `2`.
- `-v` now prints the version, as `--version` does. `--verbose` keeps no short form.
- `--output` takes the short form `-o` on `build` and `inspect route`.
- A route target written in an overlay is now relative to the workspace root, as in the
  workspace-root file; it was relative to the folder of the overlay. A target written in the
  workspace-root file is unchanged.
- The workspace root no longer takes an adapter-provided root between `KTISMA_ROOT` and the
  search for a configuration file: the Python entry points of `ktisma.adapters.bootstrap` lose their
  `adapter_workspace_root` parameter, and an adapter passes the root as `workspace_root`.
- Without `--root`, `clean` resolves the workspace root of a source as `build` does; it took the
  folder of the source, and so missed the configuration of the root, such as `[build].out_dir_name`.
  `clean` refuses a folder of the state directory `.ktisma/`. Given a directory, `clean` resolves
  the workspace root from that directory and also refuses a folder inside the state folder named by
  `state_dir`.
- The Python protocol `TexSnapshotStore` and its implementation `FileTexSnapshotStore` take the
  state folder, `state_root`, in place of the workspace root in `create_stage`, `snapshot_path`,
  `read_active_digest`, `publish` and `select_existing`.
- Without `--root`, `doctor` validates the configuration of the workspace root found from the
  current folder; it validated no configuration file.
- `ktisma init` stops with exit code `2` and an error that names the existing wrapper script, unless
  `--force` is given; it skipped the wrapper silently. The wrapper sets `KTISMA_ROOT`. A wrapper
  written by an earlier release sets `KTISMA_WORKSPACE_ROOT`, which Ktisma now ignores: rerun
  `ktisma init --force`, or replace the variable in that script by hand.
- **Breaking:** `ktisma batch` no longer builds every `.tex` file that lies directly inside the
  folder. At any depth, it builds a file that declares a document class and holds
  `\begin{document}`, or whose name belongs to `routing.entrypoint_names`. A document whose class
  or body lies in an input file was built when it lay directly inside the folder, and is now left
  out: add its name to `routing.entrypoint_names`.
  The warning `files-left-out` lists each file left out directly inside the folder.
- **Breaking:** `ktisma batch` reads the names of entrypoint files from `routing.entrypoint_names`,
  in the configuration that applies to the folder of each file. The names `main` and `index` were
  fixed in the code. If a configuration sets other names, such as `["document"]`, then `batch` leaves
  out each `main.tex` that lacks a document class or `\begin{document}`. Add `main` to the array to
  build these files.
  In a subfolder, `batch` leaves them out without a message.
- `ktisma batch` ignores `\documentclass` and `\documentstyle` behind a comment sign. A fragment that
  mentions a class in a comment was built as a document.
- The diagnostic `selection-failed` of `ktisma batch` names each unreadable file and each folder
  with an invalid configuration. The command still builds the other files, and returns
  `COMPILATION_FAILURE`.
- `ktisma doctor` requires Python 3.12, the lowest version that the package supports. It accepted
  Python 3.9, with which Ktisma does not run.
- An error that stops a command before its result always prints its message. An unknown variant, an
  invalid variant name and an unreadable `ktisma.toml` stopped the command with exit code `2` and no
  message. With `--format json`, every such error now prints a document that holds `exit_code` and
  `diagnostics`; it printed none.
- The Python function `generate_latexmkrc` loses its parameter `workspace_root`, which had no effect
  on the result. `write_latexmkrc` is unchanged.

### Changed (samples)

- The tests and two docstrings replace the samples taken from consumers by neutral ones. The
  TeX dependency of the configuration tests is named `lab`, the artifact folders of the routing
  tests sit under `items/`, the user placeholder is named `owner`, and the source folders are named
  `notes-tex`. Each test keeps the path shape and the routing rule that it checks.
