# Project Layout

To have its compiled PDFs routed to the right locations automatically, a LaTeX project should follow the directory conventions below or declare explicit route rules.

## Directory Conventions

The destination of a compiled PDF is determined by a naming convention. Under this convention:

- **Source directories** must end with `-tex` (e.g., `lectures-tex/`, `exercises-tex/`)
- **Output directories** end with `-pdfs` (e.g., `lectures-pdfs/`, `exercises-pdfs/`)
- **Build artifacts** are written to `.ktisma_build/` inside the source directory

A typical project looks like the following:

```text
my-project/
  ktisma.toml
  vendor/ktisma/
  lectures-tex/
    week1.tex
    week2.tex
  lectures-pdfs/          (created by ktisma)
    week1.pdf
    week2.pdf
  exercises-tex/
    algebra.tex
  exercises-pdfs/         (created by ktisma)
    algebra.pdf
```

The `-pdfs` directories are created automatically when the first output is routed.

## The Suffix Convention

When `lectures-tex/week1.tex` is built, the destination of its PDF is derived as follows:

1. The source directory is recognized by its suffix `-tex`.
2. The output directory is obtained by replacing the suffix `-tex` with `-pdfs`.
3. The PDF is placed in the output directory with the same basename: `lectures-pdfs/week1.pdf`.

Relative paths inside the source directory are preserved. For example, `lectures-tex/advanced/topic.tex` routes to `lectures-pdfs/advanced/topic.pdf`.

The suffixes are configurable:

```toml
[routing]
source_suffix = "-src"
output_suffix = "-out"
```

See [Routing: Suffix Convention](routing.md#suffix-convention) for the full resolution rules.

## Entrypoint Collapse

Documents are commonly organized as one subdirectory each, with a `main.tex` entry point:

```text
presentations-tex/
  research-overview/
    main.tex
    slides/
    figures/
  project-update/
    main.tex
    slides/
```

Without any special configuration, both outputs are named `main.pdf`, so colleagues who receive both files cannot tell them apart by name. To avoid this naming conflict, the output name can be derived from the parent directory instead, through the key `collapse_entrypoint_names`:

```toml
[routing]
collapse_entrypoint_names = true
```

With this key set to `true`:

| Source | Output |
| ------ | ------ |
| `presentations-tex/research-overview/main.tex` | `presentations-pdfs/research-overview.pdf` |
| `presentations-tex/project-update/main.tex` | `presentations-pdfs/project-update.pdf` |

An output name is collapsed when the source lies in a subdirectory of the `-tex` directory and its filename matches one of the configured entrypoint names (`main` and `index` by default). These names can be customized through the key `entrypoint_names`:

```toml
[routing]
collapse_entrypoint_names = true
entrypoint_names = ["main", "index", "document"]
```

The files named in this list are also built by the command `ktisma batch`, whatever they hold. See [Routing: Entrypoint Collapse](routing.md#entrypoint-collapse) for details.

## Projects Without the Suffix Convention

The suffix convention is not required. The outputs of source files kept outside `*-tex/` directories are routed by other methods, such as explicit route rules and the fallback.

### Explicit Route Rules

Define explicit mappings in the table `[routes]` of `ktisma.toml`:

```toml
[routes]
"drafts/*.tex" = "output/"
"thesis/main.tex" = "thesis/thesis.pdf"
```

Glob patterns are matched against the path of the source relative to the workspace root. Relative targets are resolved from the workspace root too, in an overlay as in the root file. See [Routing: Explicit Route Rules](routing.md#explicit-route-rules) for specificity scoring and pattern syntax.

### Fallback Routing

If no route rule or suffix convention matches, the PDF is placed beside the source file. Thus, a PDF compiled successfully cannot be lost for lack of a matching route.

## Where ktisma Looks for Configuration

The `ktisma.toml` files are loaded from the workspace root toward the source directory, and the files nearer to the source take higher precedence:

```text
my-project/
  ktisma.toml               (workspace-root file -- lowest precedence)
  lectures-tex/
    ktisma.toml             (overlay -- higher precedence for files in this subtree)
    advanced/
      ktisma.toml           (overlay -- highest precedence for files in this subtree)
      topic.tex
```

Project-wide defaults can thus be set at the root, and specific configuration values can be overridden for subdirectories (e.g., a different engine for one subtree).

### The Workspace-Root File in `config/`

A repository may keep the configuration files of its tools in the subfolder `config/` of its root. The workspace-root file of Ktisma may sit there too, since `config/` is one of the three [places](configuration.md#configuration-files-and-their-places) where the configuration file of a folder is looked up:

```text
my-project/
  config/
    ktisma.toml             (workspace-root file -- lowest precedence)
  lectures-tex/
    ktisma.toml             (overlay -- higher precedence for files in this subtree)
    week1.tex
```

Therefore, the folder `my-project/` is the workspace root, since `config/ktisma.toml` is one of its places. The paths written in the file stay relative to `my-project/`, so the file moves between the places of the root without an edit. Since every folder has the same places, an overlay may also sit in the `.config/` or in the `config/` of its folder. One folder must not hold a file at two places. Otherwise, any command that reads this folder stops with an error that names both files, as stated in [Configuration Files and Their Places](configuration.md#configuration-files-and-their-places). A file in `config/tools/` is read only when it is named by an option ([Configuration Files and Their Places](configuration.md#configuration-files-and-their-places)).

See [Configuration: Precedence](configuration.md#configuration-precedence) and [Merge Semantics](configuration.md#merge-semantics) for how layers combine.

### Workspace Configuration Below the Repository Root

A repository whose LaTeX sources all sit in one folder, such as `artifacts/`, may hold its workspace configuration in that folder, as `artifacts/ktisma.toml`. The root of the repository then keeps only the files navigated by its readers. Without a boundary folder, the workspace root is the outermost ancestor that holds a `ktisma.toml` at one of its places (see [Workspace Root Resolution](configuration.md#workspace-root-resolution)), so `artifacts/` becomes the workspace root of every source below it. Four consequences follow:

- `artifacts/ktisma.toml` is the workspace-root file, so it may declare `[[tex.dependencies]]`.
- Workspace-relative paths are relative to `artifacts/`. A pattern of `[routing].artifact_dirs` that named `artifacts/*` from the repository root becomes `*`, and selects the same folders.
- The state folder of `ktisma tex install`, `.ktisma/` by default, is created in `artifacts/`, since the key `state_dir` is relative to the workspace root. This folder is covered by an ignore rule written without a leading slash, `.ktisma/`.
- A command or an editor adapter that passes the repository root as `--root`, or sets it in `KTISMA_ROOT`, must pass `artifacts/` instead. Otherwise, the file becomes an overlay, and its TeX dependencies are rejected with the diagnostic `tex-dependencies-not-root`. When the key `root = true` is set in the file `artifacts/ktisma.toml`, and the repository root is given by the option `--root` or by the variable `KTISMA_ROOT`, the command stops with the diagnostic `crossed-boundary` instead. The check applies when the source of the command, or its current folder, lies in `artifacts/`.

The key `root = true` should be set in the file `artifacts/ktisma.toml` when the repository lies inside a larger workspace with its own `ktisma.toml`, such as a vault that includes the repository as a submodule. Without the key, the file of the larger workspace is the outermost, so it stays the workspace root, and `artifacts/ktisma.toml` becomes an overlay whose TeX dependencies are rejected. With the key, the folder `artifacts/` becomes a [boundary folder](configuration.md#workspace-root-resolution): it stays the workspace root of its sources both inside the larger workspace and in a clone of its own.

## The vendor/ Directory

ktisma itself lives in `vendor/ktisma/` as a git submodule (or symlink). The vendor directory must **not** be listed in `.gitignore`, since it is part of the repository.

To update ktisma to the latest version:

```bash
cd vendor/ktisma && git pull origin main && cd ../..
git add vendor/ktisma
git commit -m "Update ktisma submodule"
```
