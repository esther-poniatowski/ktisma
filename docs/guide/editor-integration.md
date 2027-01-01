# Editor Integration

Ktisma is designed to be called directly from editor build recipes. The canonical CLI is the source of truth -- it is called by the generated editor configuration, which does not reimplement the build logic.

## VS Code with LaTeX Workshop

### Recommended Configuration

To build with ktisma from LaTeX Workshop, add the following to the workspace `.vscode/settings.json`:

```jsonc
{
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
}
```

Key points:

- The recipe calls ktisma directly rather than wrapping `latexmk` in `bash -c`.
- `autoClean` is set to `"never"` because cleanup is managed by ktisma through its own policies.
- The source must be given by the placeholder that expands to the resolved root document including its `.tex` extension. In LaTeX Workshop, that placeholder is typically `%DOC_EXT%`.
- By default, the workspace root is found through ktisma's config discovery. To pin it explicitly in the editor recipe instead, add `--root %WORKSPACE_FOLDER%`.

### Viewing a Renamed Output

The PDF viewer of LaTeX Workshop, and its SyncTeX navigation, look for `<stem>.pdf` and `<stem>.synctex.gz` under the root file's stem. When the published PDF is routed to another name or another directory, point the viewer at the build directory, where both files keep the stem, and keep that directory after a successful build:

```jsonc
{
  "latex-workshop.latex.outDir": "%DIR%/.ktisma_build/%DOCFILE%"
}
```

```toml
[build]
cleanup = "never"
```

The routed PDF remains the copy to distribute; the copy displayed by the editor, and synchronized with the source, is the one in the build directory.

### Generating the Configuration

The LaTeX Workshop configuration snippet can be generated programmatically:

```python
from ktisma.adapters.vscode import format_latex_workshop_snippet

print(format_latex_workshop_snippet())
```

Or with a custom ktisma path:

```python
print(format_latex_workshop_snippet("/absolute/path/to/ktisma/bin/ktisma"))
```

### Workspace Root from an Editor

When ktisma is invoked from an editor, the workspace root can be fixed with the option `--root`, or with the environment variable `KTISMA_ROOT`, which is exported by the wrapper of `ktisma init`. The option takes precedence over the variable, and the variable over the search for `ktisma.toml` at the places of each folder (see [Configuration: Workspace Root Resolution](configuration.md#workspace-root-resolution)). When a source lies in a boundary folder below the root exported by the wrapper, the build stops with the diagnostic `crossed-boundary`. To build such a source, the boundary folder must be given by the option `--root` in the editor recipe.

## Other Editors

Ktisma can be used from any editor that supports running external build commands. The integration pattern is the same for every editor:

1. Configure the editor to run `python3 /path/to/ktisma/bin/ktisma build <source.tex>
   [--root <root>]`.
2. If cleanup is managed by ktisma, disable that of the editor.
3. Optionally, to obtain machine-readable output for the editor, pass `--format json`.

### Vim/Neovim

Example `:make` integration:

```vim
set makeprg=python3\ vendor/ktisma/bin/ktisma\ build\ %\ --root\ .
```

### Emacs

Example `compile-command` integration:

```elisp
(setq compile-command "python3 vendor/ktisma/bin/ktisma build ")
```

## Transitional `.latexmkrc` Generation

For workspaces migrating from standalone `latexmk` configurations, minimal `.latexmkrc` shims can be generated:

```python
from ktisma.adapters.latexmkrc import write_latexmkrc

write_latexmkrc(workspace_root=Path("."), stem="main")
```

In the generated file, `latexmk` is configured to use the default build directory of ktisma for the source whose stem is given by the argument `stem`. An existing `.latexmkrc` at the workspace root is overwritten. The generated file should be removed after the migration, as stated in its header comment.

The adapter is optional and does not affect the core build path.

## Installation for Editor Use

### Git Submodule (Recommended)

```bash
git submodule add https://github.com/esther-poniatowski/ktisma.git vendor/ktisma
```

Then, in the editor configuration, reference `vendor/ktisma/bin/ktisma`.

### Symlink

```bash
ln -s /path/to/ktisma vendor/ktisma
```

### Direct Path

If ktisma is installed globally or in a known location, reference it directly:

```jsonc
"command": "python3",
"args": ["/path/to/ktisma/bin/ktisma", "build", "%DOC_EXT%"]
```

## Diagnostics in Editors

By default, diagnostics are written to stderr in human-readable format. With `--format json`, structured output is written to stdout instead. This output can be parsed by editors for integration with problem matchers or diagnostic panels.

Each diagnostic record of the JSON output holds the fields `level`, `code`, and `message`. The values of `level` (`info`, `warning`, `error`) correspond to the severities of editor diagnostics.
