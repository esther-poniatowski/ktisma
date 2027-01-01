# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Option `-c`, `--config`: names the workspace-root configuration file in place of the files at the ordinary places of the root ([Location Options](docs/guide/cli-reference.md#location-options)).
- Option `--config-for DIR FILE`: binds a configuration file kept outside the ordinary places of the folder `DIR` to that folder, as a named place ([Location Options](docs/guide/cli-reference.md#location-options)).
- `ktisma tex resolve`: returns the absolute path of a declared entry point only after the selected snapshot and named provider pass their checks.
- `ktisma check-log`: checks recursively discovered LaTeX logs against a zero baseline ([`check-log`](docs/guide/cli-reference.md#check-log)).
- Placeholders in output paths: the output path of a `% !ktisma output` magic comment and the targets of `[routes]` expand `{stem}`, `{artifact}` and every key of the new `[placeholders]` table ([Placeholders in Output Paths](docs/guide/routing.md#placeholders-in-output-paths)).
- Editor guide: the section [Viewing a Renamed Output](docs/guide/editor-integration.md#viewing-a-renamed-output) for LaTeX Workshop.
- Configuration key `root`: the setting `root = true` makes the folder of its file a boundary folder, the root of a workspace of its own. A root given above a boundary folder stops the command with the diagnostic `crossed-boundary` ([Workspace Root Resolution](docs/guide/configuration.md#workspace-root-resolution)). The key is an optional addition to both `ktisma:configuration@1` and `ktisma:configuration@2`. The value `false` has the effect of a missing key.
- `ktisma doctor` reports the workspace root, the rule that selected it, and the source of the workspace-root file ([`doctor`](docs/guide/cli-reference.md#doctor)).
- Configuration key `state_dir`: places the state folder relative to the workspace root, with the default `.ktisma` ([State Folder](docs/guide/configuration.md#state-folder)). The key is an optional addition to both `ktisma:configuration@1` and `ktisma:configuration@2`, so every valid file stays valid and is read as before. A change of the key neither reads nor deletes the former folder: move it to keep the installed snapshots, or run `ktisma tex install` again.

### Changed

The command line follows the shared command-line conventions of the workspace. Every renamed name below loses its former name in this release, without an alias, a fallback or a warning.

- **Configuration file renamed.** Every configuration file is now named `ktisma.toml`, without the leading dot: the workspace-root file and every overlay. A file named `.ktisma.toml` is no longer read and no longer marks a workspace root, and Ktisma then runs on its built-in defaults without a warning. Consumers must rename each `.ktisma.toml` file to `ktisma.toml`, for instance with `git mv .ktisma.toml ktisma.toml`.
- **Format marker `_schema`.** The first key `_schema` names the format of a configuration file and replaces `schema_version` without an alias ([Schema Versioning](docs/guide/configuration.md#schema-versioning)). Before this release, the reader took version 1 for a workspace-root file without the key. Consumers must rewrite each `schema_version = N` line as `_schema = "ktisma:configuration@N"`.
- The receipt of a TeX snapshot declares `_schema = "ktisma:tex-dependencies@1"`. A receipt in another format, including one that carries `schema_version`, counts as stale: `tex check` reports it, and `tex install` regenerates the snapshot.
- **Breaking:** [Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md) locates the workspace root and every `ktisma.toml`, the workspace-root file and each overlay alike ([Configuration Files and Their Places](docs/guide/configuration.md#configuration-files-and-their-places)). Two files at the places of one folder, an overlay folder included, stop the command with the diagnostic `competing-places`. That diagnostic replaces `competing-config-files`.
- **Breaking:** Ktisma stops reading `config/tools/ktisma.toml`, and reads each `ktisma.toml` only at the ordinary places of its folder. A file in `config/tools/` is read only when the option `--config` or the option `--config-for` names it ([Location Options](docs/guide/cli-reference.md#location-options)).
- **Breaking (Python API):** In the entry points of `ktisma.adapters.bootstrap`, one parameter `location`, a `LocationRequest`, replaces the parameters `workspace_root` and `config`. The module `ktisma.infra.location` holds the locator of a command and the constants `TOOL` and `CONFIG_FILENAME`, formerly in `ktisma.infra.config_loader`; `TomlConfigLoader` takes that locator. The functions `discover_configuration`, `resolve_workspace_root` and `describe_workspace_root` are removed.
- **Breaking:** Ktisma requires the Python package Hodegos, release 0.2 or a later release below 1 ([Prerequisites](docs/guide/installation.md#prerequisites)). Hodegos, like Ktisma, depends on the standard library only. A vendored copy run with `python3` needs Hodegos installed for that interpreter.
- Ktisma no longer expands a literal `~` in `KTISMA_ROOT`. The options `--root`, `--config` and `--config-for` expand a leading `~`. Every resolved root now has its symbolic links resolved, the fallback to the current folder included.
- The option `--workspace-root` is renamed `--root`, with the short form `-r`, on every command that takes it: `build`, `inspect engine`, `inspect route`, `clean`, `doctor`, `batch`, `variants`, `init`, `tex install`, `tex check`, `tex inspect` and `tex resolve`. `--workspace-root` is rejected as an unknown option, with exit code `2`.
- The environment variable `KTISMA_WORKSPACE_ROOT` is renamed `KTISMA_ROOT`. The former variable is ignored.
- The flag `--json` is replaced by `--format {text,json}`, with `text` as the default, on every command that took `--json`: `build`, `inspect engine`, `inspect route`, `doctor`, `batch`, `variants`, `tex install`, `tex check`, `tex inspect` and `tex resolve`. The output of `--format json` is identical to the former output of `--json`. `--json` is rejected as an unknown option, with exit code `2`.
- `-v` now prints the version, as `--version` does. `--verbose` keeps no short form.
- `--output` takes the short form `-o` on `build` and `inspect route`.
- A route target written in an overlay is now relative to the workspace root, as in the workspace-root file; it was relative to the folder of the overlay ([Route Target Resolution](docs/guide/routing.md#route-target-resolution)). A target written in the workspace-root file is unchanged.
- The workspace root no longer takes an adapter-provided root between `KTISMA_ROOT` and the search for a configuration file: the Python entry points of `ktisma.adapters.bootstrap` lose their `adapter_workspace_root` parameter. An adapter passes the root as the field `root` of its `LocationRequest`.
- Without `--root`, `clean` resolves the workspace root of a source as `build` does; it took the folder of the source, and so missed the configuration of the root, such as `[build].out_dir_name`. `clean` also refuses a folder inside the state folder ([`clean`](docs/guide/cli-reference.md#clean)).
- The Python protocol `TexSnapshotStore` and its implementation `FileTexSnapshotStore` take the state folder, `state_root`, in place of the workspace root in `create_stage`, `snapshot_path`, `read_active_digest`, `publish` and `select_existing`.
- Without `--root`, `doctor` validates the configuration of the workspace root found from the current folder; it validated no configuration file.
- `ktisma init` stops with exit code `2` and an error that names the existing wrapper script, unless `--force` is given; it skipped the wrapper silently. The wrapper sets `KTISMA_ROOT`. A wrapper written by an earlier release sets `KTISMA_WORKSPACE_ROOT`, which Ktisma now ignores: rerun `ktisma init --force`, or replace the variable in that script by hand.
- **Breaking:** `ktisma batch` no longer builds every `.tex` file that lies directly inside the folder, and selects its documents at any depth ([`batch`](docs/guide/cli-reference.md#batch)). A document whose class or body lies in an input file was built when it lay directly inside the folder, and is now left out: add its name to `routing.entrypoint_names`.
- **Breaking:** `ktisma batch` reads the names of entrypoint files from `routing.entrypoint_names`, in the configuration that applies to the folder of each file. The names `main` and `index` were fixed in the code. If a configuration sets other names, such as `["document"]`, then `batch` leaves out each `main.tex` that lacks a document class or `\begin{document}`. Add `main` to the array to build these files. In a subfolder, `batch` leaves them out without a message.
- `ktisma batch` ignores `\documentclass` and `\documentstyle` behind a comment sign. A fragment that mentions a class in a comment was built as a document.
- The diagnostic `selection-failed` of `ktisma batch` names each unreadable file and each folder with an invalid configuration. The command still builds the other files, and returns `COMPILATION_FAILURE`.
- `ktisma doctor` requires Python 3.12, the lowest version that the package supports. It accepted Python 3.9, with which Ktisma does not run.
- An error that stops a command before its result always prints its message. An unknown variant, an invalid variant name and an unreadable `ktisma.toml` stopped the command with exit code `2` and no message. With `--format json`, every such error now prints a document that holds `exit_code` and `diagnostics`; it printed none.
- The Python function `generate_latexmkrc` loses its parameter `workspace_root`, which had no effect on the result. `write_latexmkrc` is unchanged.
- A change of TeX environment reruns every step of latexmk ([`[[tex.dependencies]]`](docs/guide/configuration.md#texdependencies)). A new snapshot of `ktisma tex install` no longer requires `ktisma clean` before the following build. After the upgrade, the first build of each existing build directory reruns every step once.
- `ktisma batch` resolves the workspace root of each source from the folder of that source, so that a source in a boundary folder builds with the configuration of that folder.
- A `ktisma tex` command and the command `ktisma doctor` also check the files between the workspace root and the current folder, as a build of a source in that folder does. Each of these files must omit the table `[[tex.dependencies]]` and the key `state_dir` ([`[[tex.dependencies]]`](docs/guide/configuration.md#texdependencies), [State Folder](docs/guide/configuration.md#state-folder)).
- The command `ktisma tex install` on a workspace root that declares no `[[tex.dependencies]]` reports the diagnostic `no-tex-dependencies`, which names the root.

### Changed (samples)

- The tests and two docstrings replace the samples taken from consumers by neutral ones. The TeX dependency of the configuration tests is named `lab`, the artifact folders of the routing tests sit under `items/`, the user placeholder is named `owner`, and the source folders are named `notes-tex`. Each test keeps the path shape and the routing rule that it checks.
