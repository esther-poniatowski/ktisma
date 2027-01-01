# Usage

Ktisma builds LaTeX documents through a single CLI that handles engine detection, output routing, build directories, and cleanup. The workspace root and its configuration files can be located through three options, `--root`, `--config` and `--config-for`, accepted by every command except `check-log` ([Location Options](cli-reference.md#location-options)). Without the option `--root` or the environment variable `KTISMA_ROOT`, the workspace root is looked up among the ancestor folders of the source ([Workspace Root Resolution](configuration.md#workspace-root-resolution)).

Ktisma requires Python 3.12 or later.

Full command reference: [CLI Reference](cli-reference.md). Configuration options: [Configuration](configuration.md).

## Building a Document

Compile a LaTeX source file:

```sh
ktisma build slides-tex/week1.tex
```

On success, the path to the produced PDF is printed:

```text
/path/to/project/slides-pdfs/week1.pdf
```

## Inspecting Decisions Before Building

Preview the engine and the destination of a document without compiling:

```sh
# Which engine would be selected?
ktisma inspect engine slides-tex/week1.tex

# Where would the PDF be placed?
ktisma inspect route slides-tex/week1.tex
```

For machine-readable output, pass the option `--format json` to either subcommand.

## Cleaning Build Artifacts

Remove the build directories of a source file, or one build directory:

```sh
ktisma clean slides-tex/week1.tex
ktisma clean slides-tex/.ktisma_build/week1/
```

## Building Multiple Documents

Build all entrypoint `.tex` files in a directory tree with the command `ktisma batch`:

```sh
ktisma batch lectures-tex/
```

An entrypoint file declares a document class and holds `\begin{document}`, or bears a name listed in `routing.entrypoint_names` (`main` and `index` by default). The other `.tex` files that lie directly inside the folder are listed in a warning. See [`batch`](cli-reference.md#batch) for the complete rule.

## Building Variants

Compile all configured variants (e.g., review markup) of a source file. To build the default output in the same run, add the option `--include-default`:

```sh
ktisma variants slides-tex/week1.tex
```

The variants must be defined in the `[variants]` table of `ktisma.toml`. The LaTeX preamble content of each variant is injected via `latexmk -usepretex`. See [Build Lifecycle](build-lifecycle.md) for the full reference.

## Verifying Prerequisites

Confirm that latexmk and the default engines are installed:

```sh
ktisma doctor
```

Expected output, with the paths and versions of the local installation:

```text
  [ok] latexmk: latexmk found at /path/to/latexmk (Latexmk, ... Version 4.x)
  [ok] python: Python 3.12 meets minimum requirement (3.12+).
  [ok] toml: TOML parsing available via tomllib.
  [ok] lualatex: lualatex found at /path/to/lualatex (This is LuaHBTeX, ...)
  [ok] pdflatex: pdflatex found at /path/to/pdflatex (pdfTeX 3.x ...)
```

## Initializing a Workspace

Generate a wrapper script (`scripts/ktisma`) and a VS Code LaTeX Workshop configuration snippet:

```sh
ktisma init
```

The wrapper script sets `KTISMA_ROOT` automatically and delegates to the vendored ktisma entry point. Without the option `--force`, the command stops with exit code `2` when `scripts/ktisma` already exists.

Pass `--root` to target a specific directory:

```sh
ktisma init --root /path/to/workspace
```

## Setting Up VS Code Integration

A ready-to-use LaTeX Workshop configuration is printed by the command `ktisma init`. For manual setup, add the following to `.code-workspace` or `.vscode/settings.json`:

```jsonc
"latex-workshop.latex.tools": [
  {
    "name": "ktisma",
    "command": "%WORKSPACE_FOLDER%/scripts/ktisma",
    "args": [
      "build",
      "%DOC_EXT%"
    ]
  }
],
"latex-workshop.latex.recipes": [
  {
    "name": "ktisma",
    "tools": ["ktisma"]
  }
],
"latex-workshop.latex.autoClean.run": "never"
```

The setting `latex-workshop.latex.autoClean.run` must be `"never"`, because cleanup is managed by the policies of ktisma. See [Editor Integration](editor-integration.md) for other editors and advanced configuration.

## Next Steps

- [Project Layout](project-layout.md) — `-tex`/`-pdfs` directory conventions.
- [Migration](migration.md) — Replacing an existing latexmk setup.
- [Recipes](recipes.md) — Concrete `ktisma.toml` examples.
- [Configuration Reference](configuration.md) — Full schema documentation.
