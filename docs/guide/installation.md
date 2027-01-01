# Installation

## Prerequisites

- **Python 3.12+**.
- **The Python package Hodegos**, release 0.2 or a later release below 1. Hodegos locates the workspace root and the configuration files of Ktisma, as stated in its [specification](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md). Hodegos depends on the standard library only. A vendored copy of Ktisma runs with the interpreter `python3`, so Hodegos must be installed for that interpreter:

  ```sh
  python3 -m pip install "hodegos @ git+https://github.com/esther-poniatowski/hodegos.git@7f5d100a7c3730471a97274594784495e0deecd6"
  ```
- **A TeX distribution** (TeX Live, MacTeX, MiKTeX) with the engine in use (`pdflatex`, `lualatex`, or `xelatex`).
- **latexmk** on the `PATH`. It is included in most TeX distributions.

After installation, verify latexmk, the default engines and the Python version with the command [`ktisma doctor`](cli-reference.md#doctor).

## As a Git Submodule (Recommended)

```sh
git submodule add https://github.com/esther-poniatowski/ktisma.git vendor/ktisma
```

The folder `vendor/ktisma/` created by this command is tracked by the repository. To obtain its contents in an existing clone, collaborators must run the command `git submodule update --init`.

## As a Symlink

For a single local checkout shared across projects:

```sh
ln -s /path/to/ktisma vendor/ktisma
```

## Initial Configuration

Create a `ktisma.toml` file at the project root:

```toml
_schema = "ktisma:configuration@1"
```

This single line is a complete, valid configuration. The other settings take their built-in defaults:

- **Engine**: `pdflatex` (auto-detected from source when possible)
- **Routing**: `*-tex/` directories map to sibling `*-pdfs/` directories
- **Build directory**: `.ktisma_build/` inside the source directory
- **Cleanup**: build artifacts removed after successful PDF output
- **SyncTeX**: enabled (for PDF-to-source navigation in editors)

See the [Configuration Reference](configuration.md) for the full schema.

## Updating `.gitignore`

Add these patterns to the project `.gitignore`:

```gitignore
# ktisma build artifacts
.ktisma_build/

# Compiled PDFs in output directories (regeneratable)
**/*-pdfs/
```

Intermediate build files are excluded by the first pattern. The output directories created by ktisma are excluded by the second: they can be regenerated from the source and are typically not tracked.

## Verifying the Setup

Run the prerequisite checker to confirm the installation:

```sh
python3 vendor/ktisma/bin/ktisma doctor
```

Expected output, with the paths and versions of the local installation:

```text
  [ok] latexmk: latexmk found at /path/to/latexmk (Latexmk, ... Version 4.x)
  [ok] python: Python 3.12 meets minimum requirement (3.12+).
  [ok] toml: TOML parsing available via tomllib.
  [ok] lualatex: lualatex found at /path/to/lualatex (This is LuaHBTeX, ...)
  [ok] pdflatex: pdflatex found at /path/to/pdflatex (pdfTeX 3.x ...)
```

## Next Steps

- [Project Layout](project-layout.md) — `-tex`/`-pdfs` directory conventions and entrypoint collapse.
- [Migration](migration.md) — Replacing an existing `.latexmkrc` and helper scripts.
- [Recipes](recipes.md) — Concrete `ktisma.toml` examples for common scenarios.
- [Configuration Reference](configuration.md) — Full schema documentation.
