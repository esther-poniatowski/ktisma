<a id="adapters"></a>

# Adapters

External-facing adapters: CLI, bootstrap wiring, init scaffolding, logging, VS Code integration, and transitional `.latexmkrc` shim generation.

<a id="module-ktisma.adapters.cli"></a>

<a id="cli"></a>

## CLI

Command line of Ktisma: parses the arguments, calls the use-cases and prints their results.

Results are written to the standard output, and diagnostics to the standard error. With
`--format json`, the diagnostics belong to the JSON document instead.

<a id="ktisma.adapters.cli.main"></a>

### ktisma.adapters.cli.main(argv=None)

Main CLI entry point.

<a id="module-ktisma.adapters.bootstrap"></a>

<a id="bootstrap"></a>

## Bootstrap

Composition root: supplies the infrastructure to the use-cases.

Each function is the entry point of one command, for the command line and for a Python caller.

<a id="ktisma.adapters.bootstrap.LocationRequest"></a>

### *class* ktisma.adapters.bootstrap.LocationRequest(root=None, config=None, places=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Options of one command that locate its root and its configuration files.

`root` holds the value of `--root`, `config` the value of `--config`, and `places`
the values of `--config-for`, each a folder with the file that configures it. A field left
at its default leaves the choice to `KTISMA_ROOT` and to the search. Every path is absolute
or relative to the current folder. Hodegos rejects a request that gives both `config` and
`places`.

<a id="ktisma.adapters.bootstrap.LocationRequest.config"></a>

#### config *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.adapters.bootstrap.LocationRequest.places"></a>

#### places *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)], ...]* *= ()*

<a id="ktisma.adapters.bootstrap.LocationRequest.root"></a>

#### root *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="module-ktisma.adapters.init"></a>

<a id="init-scaffolding"></a>

## Init scaffolding

Creation of the files that integrate Ktisma into a workspace.

<a id="ktisma.adapters.init.execute_init"></a>

### ktisma.adapters.init.execute_init(workspace_root, force=False)

Initialize ktisma integration files in the workspace.

Creates a wrapper script at `scripts/ktisma` and prints the VS Code
LaTeX Workshop configuration snippet to stdout.

The wrapper is a scaffolded file that the researcher may edit, so an existing wrapper is
overwritten only with `force`; without it, the command stops with an error naming the file
and writes nothing.

<a id="module-ktisma.adapters.log"></a>

<a id="logging"></a>

## Logging

Rendering of the diagnostics for a terminal, and the logging of the command line.

<a id="ktisma.adapters.log.setup_logging"></a>

### ktisma.adapters.log.setup_logging(verbose=False)

Configure logging for the CLI adapter.

Per design principles: logging is optional developer instrumentation,
configured only in adapters.

<a id="ktisma.adapters.log.format_diagnostics"></a>

### ktisma.adapters.log.format_diagnostics(diagnostics, use_color=True)

Format diagnostics for human-readable stderr output.

<a id="module-ktisma.adapters.vscode"></a>

<a id="vs-code-integration"></a>

## VS Code integration

Configuration of the VS Code extension LaTeX Workshop, so that it builds with Ktisma.

<a id="ktisma.adapters.vscode.generate_latex_workshop_config"></a>

### ktisma.adapters.vscode.generate_latex_workshop_config(ktisma_path='%WORKSPACE_FOLDER%/vendor/ktisma/bin/ktisma', \*, use_wrapper_script=False, extra_settings=None)

Generate LaTeX Workshop configuration for VS Code.

Returns a dict suitable for merging into .vscode/settings.json.

* **Parameters:**
  * **ktisma_path** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path (or VS Code variable expression) to the ktisma executable.
  * **use_wrapper_script** ([*bool*](https://docs.python.org/3/builtins/functions.html#bool)) – If `True`, the tool entry calls *ktisma_path* directly as the
    command (wrapper-script pattern used by `ktisma init`).
    If `False` (default), it invokes `python3` with *ktisma_path*
    as the first argument.
  * **extra_settings** ([*dict*](https://docs.python.org/3/builtins/stdtypes.html#dict) *[*[*str*](https://docs.python.org/3/builtins/stdtypes.html#str) *,* [*object*](https://docs.python.org/3/builtins/functions.html#object) *]*  *|* *None*) – Additional VS Code settings to include in the returned dict
    (e.g. `{"latex-workshop.view.pdf.viewer": "tab"}`).

<a id="ktisma.adapters.vscode.format_latex_workshop_snippet"></a>

### ktisma.adapters.vscode.format_latex_workshop_snippet(ktisma_path='%WORKSPACE_FOLDER%/vendor/ktisma/bin/ktisma', \*, use_wrapper_script=False, extra_settings=None)

Format the LaTeX Workshop configuration as a JSONC snippet.

<a id="module-ktisma.adapters.latexmkrc"></a>

<a id="latexmkrc-shim"></a>

## latexmkrc shim

Generate minimal .latexmkrc shims for workspaces transitioning to ktisma.

Per roadmap: this adapter is optional, does not affect the core build path,
and does not read or parse existing .latexmkrc files.

<a id="ktisma.adapters.latexmkrc.generate_latexmkrc"></a>

### ktisma.adapters.latexmkrc.generate_latexmkrc(stem='main')

Generate a transitional .latexmkrc shim content.

<a id="ktisma.adapters.latexmkrc.write_latexmkrc"></a>

### ktisma.adapters.latexmkrc.write_latexmkrc(workspace_root, stem='main')

Write a transitional .latexmkrc to the workspace root.

Returns the path of the written file.
