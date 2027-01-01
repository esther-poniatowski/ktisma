# CLI Reference

Ktisma can be run through the console entry point `ktisma` (installed via `pip install`) or through two alternative invocation forms:

```bash
ktisma <command> [options]
python3 -m ktisma <command> [options]
python3 /path/to/ktisma/bin/ktisma <command> [options]
```

## Global Options

| Flag | Description |
| --- | --- |
| `-v`, `--version` | Print the version of ktisma and exit |
| `--verbose` | Enable debug-level logging to stderr; it has no short form |

## Location Options

The workspace root and its configuration files can be located through three options, which are accepted by every command except `check-log`. Each path is absolute or relative to the current folder, and a leading `~` names the home folder.

| Option | Description |
| --- | --- |
| `-r`, `--root PATH` | Set the workspace root folder; the option overrides `KTISMA_ROOT` |
| `-c`, `--config PATH` | Name the workspace-root configuration file, in place of the file found at the [places of the root](configuration.md#configuration-files-and-their-places) |
| `--config-for DIR FILE` | Give the folder `DIR` the [named place](configuration.md#configuration-files-and-their-places) `FILE`; repeat the option for several folders |

The options `--config` and `--config-for` must not be given together. The folder `DIR` is configured by the file `FILE`, which serves as the workspace-root file or as an overlay ([Configuration Files and Their Places](configuration.md#configuration-files-and-their-places)). The named places are also read during the search of the root ([Workspace Root Resolution](configuration.md#workspace-root-resolution)).

## Commands

### `build`

Compile a LaTeX document.

```bash
ktisma build <source.tex> [options]
```

| Option | Description |
| --- | --- |
| `source` | Path to the `.tex` source file (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--engine ENGINE` | Override engine selection (`pdflatex`, `lualatex`, `xelatex`, `latex`) |
| `-o`, `--output PATH` | Override the exact output PDF path, relative to the current folder |
| `--output-dir PATH` | Override output directory for the compiled PDF |
| `--watch` | Enable continuous watch mode (wraps `latexmk -pvc`) |
| `--dry-run` | Show the build plan without compiling |
| `--variant NAME` | Build a specific named variant |
| `--variant-payload PAYLOAD` | Explicit TeX preamble payload for a variant |
| `--cleanup POLICY` | Override cleanup policy (`never`, `on_success`, `on_output_success`, `always`) |
| `--format FORMAT` | Output format: `text` (default) or `json` |

Examples:

```bash
# Basic build
ktisma build slides-tex/main.tex

# Build with engine override
ktisma build paper.tex --engine lualatex

# Watch mode
ktisma build slides-tex/main.tex --watch

# Dry run to inspect the plan
ktisma build slides-tex/main.tex --dry-run --format json

# Build a specific variant
ktisma build exercises.tex --variant corrected

# Build to an exact PDF path
ktisma build exercises.tex --output review-pdfs/exercises_review.pdf
```

### `inspect engine`

Show which LaTeX engine would be selected for a source file without compiling.

```bash
ktisma inspect engine <source.tex> [options]
```

| Option | Description |
| --- | --- |
| `source` | Path to the `.tex` source file (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--engine ENGINE` | Override engine selection (shows what the override would be) |
| `--format FORMAT` | Output format: `text` (default) or `json` |

The engine name, the detection evidence, and the ambiguity status are shown in the human-readable output. The JSON output has this shape:

```json
{
  "engine": "lualatex",
  "evidence": ["fontspec package detected in preamble"],
  "ambiguous": true,
  "diagnostics": [{"level": "warning", "code": "ambiguous-engine", "message": "..."}]
}
```

### `inspect route`

Show where the compiled PDF would be routed without compiling.

```bash
ktisma inspect route <source.tex> [options]
```

| Option | Description |
| --- | --- |
| `source` | Path to the `.tex` source file (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `-o`, `--output PATH` | Override the exact output PDF path, relative to the current folder |
| `--output-dir PATH` | Override output directory |
| `--format FORMAT` | Output format: `text` (default) or `json` |

JSON output shape:

```json
{
  "source": "lectures-tex/week1.tex",
  "destination": "/path/to/project/lectures-pdfs/week1.pdf",
  "matched_rule": "lectures-tex/**",
  "fallback": false,
  "diagnostics": []
}
```

### `clean`

Remove build artifacts for a source file or a specific build directory.

```bash
ktisma clean <target> [options]
```

| Option | Description |
| --- | --- |
| `target` | Path to a `.tex` source file or a build directory (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |

For a `.tex` file, the corresponding build directory and any variant build directories are removed. The workspace root and the configuration are resolved as for the command `ktisma build`.

A directory is removed only if it is recognized as a ktisma build directory, by the file `.ktisma.lock` or by a `.ktisma*` parent other than the state folder `.ktisma/`. The workspace root is resolved from the target directory. Any target inside the state folder is refused, including a state folder set by the key `state_dir`.

No confirmation is asked, since only build directories are removed, and the next build recreates them.

```bash
# Clean build artifacts for a source file
ktisma clean slides-tex/main.tex

# Clean a specific build directory
ktisma clean slides-tex/.ktisma_build/main/
```

### `check-log`

Check retained LaTeX logs against a zero baseline after a build.

```bash
ktisma check-log [--build-dir NAME] [--channel TAGS] <source-dir> [stem]
```

| Argument or option | Description |
| --- | --- |
| `source-dir` | Directory holding the sources and build directory |
| `stem` | Optional document stem; without it, every retained log is checked |
| `--build-dir NAME` | Build directory relative to `source-dir` (default: `.ktisma_build`) |
| `--channel TAGS` | Comma-separated measurement channels to print; repeatable |

Logs are collected recursively below the build directory. Each selected log must report `Output written`. Under the zero baseline, it must also hold no fatal error, no LaTeX font warning, no TeX error line in either supported form, and no overfull or underfull horizontal or vertical box. Requested channel lines are reported without affecting the exit status.

A log need not be valid UTF-8: pdfTeX wraps log lines after a fixed number of bytes, which can split a multi-byte character, and it prints the glyphs of 8-bit font encodings as raw bytes. Each invalid byte sequence is read as the replacement character `�`. Every pattern of the baseline is ASCII, so the counts are those of the raw bytes, and a reported line shows `�` where its bytes were invalid.

```bash
ktisma check-log --channel banner,fit,layout posters/tex poster
```

The exit code is `1` when a log violates the baseline or when the build directory or selected logs are absent. A missing source directory is a usage error, for which the exit code is `2`.

### `doctor`

Verify that prerequisites are available.

```bash
ktisma doctor [options]
```

| Option | Description |
| --- | --- |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--format FORMAT` | Output format: `text` (default) or `json` |

Checks performed:

1. `latexmk` is on `PATH`
2. Configured default engines are available
3. Python meets the minimum version (3.12+) and supports TOML parsing
4. The workspace root resolves (from `--root`, `KTISMA_ROOT`, or the search from the current folder)
5. The configuration files of that workspace root validate successfully

The root, the rule that selected it, and the source of the workspace-root file are named in the diagnostic `workspace-root`. A root that does not resolve, such as a root given above a boundary folder, fails the configuration check: the status table is still printed, the diagnostic of the failure is reported, and the exit code is `2`.

In the human-readable output, latexmk, the engines, the Python version and the TOML support are each marked `[ok]` or `[MISSING]` in a status table. The results for the workspace root and its configuration files are reported as diagnostics.

### `batch`

Build the entrypoint `.tex` files of a directory tree.

```bash
ktisma batch <source-dir> [options]
```

| Option | Description |
| --- | --- |
| `source_dir` | Directory containing `.tex` entrypoints or nested entrypoint directories (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--engine ENGINE` | Override engine for all builds |
| `--watch` | **Rejected** in v1 (batch watch mode is not supported) |
| `--format FORMAT` | Output format: `text` (default) or `json` |

The folder `source_dir` is searched recursively. A `.tex` file is an entrypoint when it meets one of two conditions, at any depth:

- it declares a document class with `\documentclass` or `\documentstyle`, and then holds `\begin{document}`, both outside a comment;
- its name without the extension belongs to [`routing.entrypoint_names`](configuration.md#routing), in the configuration that applies to the folder of the file.

Every other file is left out. The files left out directly inside `source_dir` are listed in the warning `files-left-out`, whereas the files left out in subfolders are not listed in any message.

A document can load its class or its body from another file, for instance through `\input{preamble}`. The command `\input` is not followed, so such a document is left out. To build it, add its name to the key `routing.entrypoint_names`.

If a build fails, or if a file or the configuration of a folder cannot be read, the batch continues, and its aggregate exit code is `COMPILATION_FAILURE`.

### `variants`

Build all configured variants of a single source file.

```bash
ktisma variants <source.tex> [options]
```

| Option | Description |
| --- | --- |
| `source` | Path to the `.tex` source file (required) |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--engine ENGINE` | Override engine for all variants |
| `--include-default` | Build the non-variant output in addition to configured variants |
| `--format FORMAT` | Output format: `text` (default) or `json` |

The variants must be defined in the `[variants]` section of the resolved configuration. Each one is built in a separate build directory. By default, the outputs are named through the [filename suffix template](configuration.md#filename-suffix-templates) `[routing].variant_filename_suffix` (default: `_{variant}`), which can be overridden per variant. To add the non-variant build to the same run, pass the option `--include-default`. This option is suited for dual-output workflows such as `draft` + `review` or `student` + `annotated`.

### `init`

Generate a wrapper script and print VS Code LaTeX Workshop configuration.

```bash
ktisma init [options]
```

| Option | Description |
| --- | --- |
| `-r`/`--root`, `-c`/`--config`, `--config-for` | Locate the workspace root and its configuration files; see [Location Options](#location-options) |
| `--force` | Overwrite an existing wrapper script |

A shell wrapper, `scripts/ktisma`, is created in the workspace root. It sets the variable `KTISMA_ROOT` and delegates to the vendored ktisma entry point. The VS Code configuration snippet is printed to stdout, and no configuration file is written. The location options apply to the run of the command `ktisma init` alone, and they are not written into the wrapper.

The wrapper can hold edits made by hand, so an existing wrapper is overwritten only with the option `--force`. Without this option, the command stops with exit code `2` and an error that names the wrapper, and no file is written.

### `tex`

Manage the dependency closure declared by `[[tex.dependencies]]` in the workspace-root file.

```bash
ktisma tex install [location options] [--format FORMAT]
ktisma tex check [location options] [--format FORMAT]
ktisma tex inspect [location options] [--format FORMAT]
ktisma tex resolve DEPENDENCY:ENTRYPOINT [location options] [--format FORMAT]
```

| Command | Result |
| --- | --- |
| `tex install` | Fetches each exact commit, runs its registered builder, verifies the assembled tree, and selects the immutable snapshot |
| `tex check` | Verifies the selected snapshot, its receipt, every file digest, and every declared TeX entry point |
| `tex inspect` | Returns the same validated state with its record digest, snapshot path, receipt, and resolved entry points |
| `tex resolve` | Verifies the selected snapshot and prints the absolute path of one qualified entry point |

When the workspace root declares no `[[tex.dependencies]]`, the command `ktisma tex install` succeeds without installing anything, with the diagnostic `no-tex-dependencies`, which names the root.

Dependency state is changed only by the command `ktisma tex install`, which fetches sources and runs package builders. By contrast, the current snapshot is checked, but never changed, by the other `ktisma tex` commands and by document builds. A snapshot whose receipt declares another format in `_schema` (`ktisma:tex-dependencies@1` is the current format), including a receipt written with the former `schema_version` key, counts as stale: it is reported by the command `ktisma tex check` and regenerated by the command `ktisma tex install`. Accordingly, a build stops before LaTeX when the snapshot is absent or stale, or when a file digest or resolved path fails its check.

The plain output of the command `ktisma tex resolve` is the selected path alone. Therefore, the path can be consumed directly by another installed command. For machine-readable output with the logical identifier and the record digest, pass the option `--format json`.

## Exit Codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | Compilation failure (the backend reported an error) |
| `2` | Configuration or contract error |
| `3` | Prerequisite failure |
| `4` | Lock contention |
| `5` | Internal or unexpected runtime error |

A successful exit status is not changed by the safe routing fallback.

## Output Modes

**Human mode** (default): diagnostics are printed to stderr with color when connected to a terminal. Success messages and file paths go to stdout.

**JSON mode** (`--format json`): structured JSON is written to stdout. Diagnostics are not printed to stderr separately — they are included in the JSON output. Human formatting is never mixed into JSON output.

When an error stops a command before its result, such as an unknown variant, the JSON document holds only `exit_code` and `diagnostics`. An error that carries no diagnostic of its own gets one whose code names the exit status: `config-error`, `prerequisite-failure`, `lock-contention` or `internal-error`.

## Diagnostics

Structured diagnostics may be emitted by all commands, at three levels:

- **info**: informational notes (e.g., fallback routing was used)
- **warning**: non-fatal issues (e.g., ambiguous engine detection)
- **error**: failures that prevent the operation from completing

In human mode, diagnostics are formatted as:

```text
warning: [ambiguous-engine] Ambiguous markers suggest a modern engine; selecting 'lualatex'. Pin the engine via magic comment or config to suppress this warning.
  - fontspec package detected in preamble
```
