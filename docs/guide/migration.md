# Migrating from latexmk

This guide walks through replacing a manual `.latexmkrc` + helper script setup with ktisma.

## What ktisma Replaces

| Before | After | Notes |
| ------ | ----- | ----- |
| `.latexmkrc` | `ktisma.toml` | Typed TOML config instead of Perl |
| Helper shell scripts (`latexmk-helper.sh`, `compile.sh`) | ktisma routing + materialization | PDF placement handled automatically |
| `$success_cmd` post-processing | Built-in cleanup and output routing | No shell glue needed |
| `.latexmk_build/` | `.ktisma_build/` | Per-job build directories with lockfiles |
| Manual `mkdir -p` + `latexmk` in editor config | Single `ktisma build` call | Ktisma called directly by the editor recipe |
| `compile-batch-to-pdfs.sh` | `ktisma batch` | Builds the entrypoint `.tex` files of a directory tree |
| `compile-dual-versions.sh` | `ktisma variants` / `ktisma build --variant` | Variant compilation via config |

## Step-by-Step Migration

### 1. Add ktisma to the Project

```bash
git submodule add https://github.com/esther-poniatowski/ktisma.git vendor/ktisma
```

For the prerequisites and the alternative installation methods, see [Installation](installation.md).

### 2. Create ktisma.toml

Start with a minimal config at the project root:

```toml
_schema = "ktisma:configuration@1"
```

Then map the old settings. Common translations:

**Engine selection** — if the `.latexmkrc` forced a specific engine:

```perl
# Old: .latexmkrc
$pdf_mode = 4;  # lualatex
```

```toml
# New: ktisma.toml
[engines]
default = "lualatex"
```

The engine of each source is also auto-detected from its preamble (e.g., `\RequireLuaTeX`, `fontspec`), so the explicit setting might be unnecessary. See [Engine Detection](engine-detection.md).

**SyncTeX** — if the `.latexmkrc` disabled it:

```perl
# Old: .latexmkrc
$pdflatex = 'pdflatex -interaction=nonstopmode -synctex=0 %O %S';
```

```toml
# New: ktisma.toml
[build]
synctex = false
```

SyncTeX is enabled by default (useful for PDF-to-source navigation in editors).

**Custom output directories** — if the old helper script moved PDFs to specific locations, this placement is likely covered by the default `-tex` to `-pdfs` suffix convention. If not, use explicit route rules:

```toml
[routes]
"lectures/*.tex" = "output/lectures/"
```

See [Configuration Reference](configuration.md) for the full schema.

### 3. Update the Editor

Replace the old latexmk tool and recipe in the VS Code workspace or settings file:

```jsonc
// Old
"latex-workshop.latex.tools": [
  {
    "name": "latexmk_custom",
    "command": "bash",
    "args": ["-c", "cd '%DIR%' && mkdir -p .latexmk_build && latexmk ..."]
  }
]

// New
"latex-workshop.latex.tools": [
  {
    "name": "ktisma",
    "command": "python3",
    "args": [
      "%WORKSPACE_FOLDER%/vendor/ktisma/bin/ktisma",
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

To pin the workspace root explicitly, add `--root %WORKSPACE_FOLDER%`; otherwise, omit this option.

See [Editor Integration](editor-integration.md) for other editors.

### 4. Update .gitignore

Replace the old build directory pattern with the new one:

```diff
- .latexmk_build/
+ .ktisma_build/
```

If not already present, also add:

```gitignore
**/*-pdfs/
```

### 5. Remove Old Build Infrastructure

Delete the files replaced by ktisma:

- `.latexmkrc`
- Helper scripts (e.g., `latexmk-helper.sh`, `compile-batch-to-pdfs.sh`, `compile-dual-versions.sh`)
- Any leftover `.latexmk_build/` directories

### 6. Verify

```bash
# Check prerequisites
python3 vendor/ktisma/bin/ktisma doctor

# Verify routing for a source file
python3 vendor/ktisma/bin/ktisma inspect route lectures-tex/week1.tex

# Build and confirm output
python3 vendor/ktisma/bin/ktisma build lectures-tex/week1.tex
```

## Transitional .latexmkrc Shim

To keep `latexmk` working during a gradual transition (e.g., CI pipelines that call `latexmk` directly), a minimal `.latexmkrc` shim can be generated:

```python
from ktisma.adapters.latexmkrc import write_latexmkrc
from pathlib import Path

write_latexmkrc(workspace_root=Path("."))
```

In the resulting `.latexmkrc`, the output directory is `.ktisma_build/main`, the default build directory of ktisma for a source named `main.tex`. For another source, pass its name without the extension as the argument `stem`. Remove this file once the project has fully migrated to calling ktisma directly. See [Editor Integration: Transitional .latexmkrc](editor-integration.md#transitional-latexmkrc-generation).

## Common Migration Scenarios

### Flat Project (Single .tex File)

No special routing is needed. The default config is sufficient:

```toml
_schema = "ktisma:configuration@1"
```

The PDF is placed beside the source file (fallback routing).

### Multi-Document Project with -tex/-pdfs Convention

If the project already uses the `-tex`/`-pdfs` directory naming, routing is handled automatically by the default suffix convention. For nested `main.tex` files, enable entrypoint collapse:

```toml
_schema = "ktisma:configuration@1"

[routing]
collapse_entrypoint_names = true
```

See [Project Layout: Entrypoint Collapse](project-layout.md#entrypoint-collapse).

### Project with Dual Outputs

If a shell script compiled documents twice — once normally and once with a TeX macro injected — replace it with the [variants](build-lifecycle.md#variants) feature:

```toml
_schema = "ktisma:configuration@1"

[routing]
default_filename_suffix = ""
variant_filename_suffix = "_{variant}"

[variants.review]
payload = "\\def\\ShowReviewMarkup{}"
filename_suffix = "_review"
```

To build both outputs, run:

```bash
# Default build
python3 vendor/ktisma/bin/ktisma build exercises-tex/algebra.tex
# -> exercises-pdfs/algebra.pdf

# Review variant
python3 vendor/ktisma/bin/ktisma build exercises-tex/algebra.tex --variant review
# -> exercises-pdfs/algebra_review.pdf

# Default output plus all configured variants
python3 vendor/ktisma/bin/ktisma variants exercises-tex/algebra.tex --include-default
```

### Batch Compilation

If a script compiled every entrypoint `.tex` file in a directory tree, use [`ktisma batch`](cli-reference.md#batch):

```bash
python3 vendor/ktisma/bin/ktisma batch exercises-tex/
```
