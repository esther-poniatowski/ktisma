# Ktisma

![Maintenance](https://img.shields.io/maintenance/yes/2026)
[![Last Commit](https://img.shields.io/github/last-commit/esther-poniatowski/ktisma)](https://github.com/esther-poniatowski/ktisma/commits/main)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.12-blue)](https://www.python.org/)
[![License: GPL](https://img.shields.io/badge/License-GPL-yellow.svg)](https://opensource.org/licenses/GPL-3.0)

Builds LaTeX documents consistently and portably across shared workspaces.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

## Overview

Ktisma replaces duplicated `.latexmkrc` files, helper scripts, and editor-specific shell glue with a single CLI and a layered build system.

### Motivation

LaTeX projects in shared workspaces (teaching, research groups) accumulate per-editor build recipes, inconsistent output paths, and ad-hoc cleanup scripts. Build failures are difficult to reproduce across machines because each contributor relies on different configuration fragments.

### Advantages

- **One front door** — build, inspect, clean, and verify prerequisites through a single CLI instead of scattered scripts.
- **Automatic engine detection** — the engine (`pdflatex`, `lualatex`, or `xelatex`) is inferred from the preamble and the magic comments of the source file.
- **Deterministic configuration** — settings are read from typed TOML files under explicit precedence and merge rules, instead of `.git`-driven guesswork.
- **Safe output handling** — a PDF compiled successfully cannot be lost for lack of a matching route; collisions are avoided by per-job build directories and lockfiles.
- **Thin editor adapters** — VS Code, Vim, and Emacs call the canonical CLI instead of bypassing it.

---

## Features

- [x] **Build**: Compile LaTeX documents with automatic engine detection and routing.
- [x] **Build-log checks**: Require reported PDF output and a zero baseline for errors, font substitutions, and bad boxes while reporting document measurement channels.
- [x] **Inspect**: Preview engine selection and output routing without compiling.
- [x] **Clean**: Remove the build directories of a source file, or one build directory.
- [x] **Doctor**: Verify prerequisites (latexmk, engines) in one command.
- [x] **Batch**: Build all entrypoint `.tex` files in a directory tree.
- [x] **Variants**: Build configured variants (e.g., review markup), with or without the default output.
- [x] **Layered configuration**: A workspace-root `ktisma.toml` and per-folder overlays with deterministic merge semantics, each found at the places searched by [Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md). The [schemas of the format](src/ktisma/schemas/), `ktisma:configuration@1` and `ktisma:configuration@2`, are published through the registry `specs/schema-registry.yml`, so that a consumer can materialize them with Kleisis and validate its files against them.
- [x] **Editor integration**: VS Code / LaTeX Workshop recipes, latexmkrc migration.

---

## Quick Start

Add ktisma to a project as a git submodule:

```sh
git submodule add https://github.com/esther-poniatowski/ktisma.git vendor/ktisma
```

For the interpreter `python3`, install the Python package Hodegos, which locates the configuration files of ktisma:

```sh
python3 -m pip install "hodegos @ git+https://github.com/esther-poniatowski/hodegos.git@00e15bda164c6e539b01ca6a33a12c61a2c00933"
```

Build a document:

```sh
python3 vendor/ktisma/bin/ktisma build slides-tex/week1.tex
```

---

## Documentation

| Guide | Content |
| ----- | ------- |
| [Installation](docs/guide/installation.md) | Prerequisites, submodule/symlink setup |
| [Project Layout](docs/guide/project-layout.md) | `-tex`/`-pdfs` directory conventions, entrypoint collapse |
| [Migration](docs/guide/migration.md) | Replacing an existing latexmk setup |
| [Recipes](docs/guide/recipes.md) | Concrete `ktisma.toml` examples |
| [CLI Reference](docs/guide/cli-reference.md) | Commands, flags, output modes, exit codes |
| [Configuration](docs/guide/configuration.md) | `ktisma.toml` schema, precedence, merge rules |
| [Architecture](docs/internals/architecture.md) | Layers, protocols, data flow |
| [Build Lifecycle](docs/guide/build-lifecycle.md) | Pipeline, watch mode, cleanup, locks, variants |
| [Engine Detection](docs/guide/engine-detection.md) | Detection steps, markers, ambiguity handling |
| [Routing](docs/guide/routing.md) | Resolution chain, suffix conventions, route rules |
| [Editor Integration](docs/guide/editor-integration.md) | VS Code, LaTeX Workshop, latexmkrc migration |
| [Design Principles](docs/internals/design-principles.md) | Coding standards and implementation patterns |

---

## Contributing

Open a pull request or issue against the plan documents first when changing the public contract. For implementation work, follow [docs/internals/design-principles.md](docs/internals/design-principles.md).

---

## License

This project is licensed under the terms of the [GNU General Public License v3.0](LICENSE).
