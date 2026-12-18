<a id="infrastructure"></a>

# Infrastructure

Infrastructure adapters: config loading, latexmk invocation, file locks,
materialization, prerequisite probing, source reading, and workspace ops.

<a id="module-ktisma.infra.config_loader"></a>

<a id="config-loader"></a>

## Config loader

Configuration files of Ktisma, ktisma.toml, located through Hodegos and loaded as layers.

Hodegos resolves the root of a command and the places of ktisma.toml, as its specification states
([https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md)). The places of a
folder are ktisma.toml in the folder, the same file in its subfolder .config/, and the same
file in its subfolder config/. Two places of one folder holding a file is an error. A file kept
in another folder is named by the option –config. Ktisma stacks one file per folder: the file
of the root configures the whole workspace, and the file of each folder below it overlays the
configuration of that folder.

<a id="ktisma.infra.config_loader.TOOL"></a>

### ktisma.infra.config_loader.TOOL *= Tool(name='ktisma', extensions=('toml',), pyproject=False, stacked=True)*

the file ktisma.toml, the variable KTISMA_ROOT, and one
file stacked per folder, so that the search of the root takes the outermost folder holding one.

* **Type:**
  Convention of Ktisma for Hodegos

<a id="ktisma.infra.config_loader.CONFIG_FILENAME"></a>

### ktisma.infra.config_loader.CONFIG_FILENAME *= 'ktisma.toml'*

the file of the workspace root and each overlay.

* **Type:**
  Name of every configuration file of Ktisma

<a id="ktisma.infra.config_loader.discover_configuration"></a>

### ktisma.infra.config_loader.discover_configuration(root=None, config=None, start=None)

Return the root of a command and the configuration file of that root, located by Hodegos.

Args:
: root: Value of `--root`, absolute or relative to the current folder; `None` to take
  : the root from `KTISMA_ROOT` or from the search.
  <br/>
  config: Value of `--config`, absolute or relative to the current folder; `None` to
  : take the single place of the root holding `ktisma.toml`.
  <br/>
  start: Folder where the search of the root starts, such as the folder of a source; the
  : current folder by default. The start changes the search only: `root`, `config`
    and a relative `KTISMA_ROOT` resolve against the current folder, which also stays
    the root when the search finds no configuration.

Returns:
: The root and the configuration of the root, `None` when no place holds one: Ktisma then
  runs on its built-in defaults.

Raises:
: ConfigError: Hodegos rejects the request: the named file does not exist, or two places of
  : the root hold a file. The diagnostic carries the code of Hodegos.

<a id="ktisma.infra.config_loader.TomlConfigLoader"></a>

### *class* ktisma.infra.config_loader.TomlConfigLoader(config=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete ConfigLoader: loads the `ktisma.toml` files from disk.

Args:
: config: Configuration file of the workspace root named by `--config`, relative to the
  : current folder; `None` to read the single place of the root holding `ktisma.toml`.

<a id="ktisma.infra.config_loader.TomlConfigLoader.load_layers"></a>

#### load_layers(workspace_root, source_dir)

Load config layers from workspace root toward the source directory.

Returns layers ordered from lowest to highest precedence:

1. The configuration file of the workspace root, named by `--config` or found at one of
   the places of the root (lowest)
2. The overlay of each intermediate folder, found at one of the places of that folder
3. The overlay of the source directory (highest file-based precedence)

Every layer anchors its relative paths at the workspace root, whatever folder holds it.

<a id="ktisma.infra.config_loader.normalize_route_paths"></a>

### ktisma.infra.config_loader.normalize_route_paths(data)

Expand `~` and resolve symlinks on route target paths.

This function lives in the infrastructure layer because it performs
filesystem I/O (`expanduser`, `resolve`).  The application layer
calls it on the merged config dict after the domain merge completes.

<a id="module-ktisma.infra.latexmk"></a>

<a id="latexmk-runner"></a>

## Latexmk runner

Compilation of a source through latexmk, once or in watch mode.

<a id="ktisma.infra.latexmk.LatexmkRunner"></a>

### *class* ktisma.infra.latexmk.LatexmkRunner

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete BackendRunner: invokes latexmk for compilation.

<a id="ktisma.infra.latexmk.LatexmkRunner.compile"></a>

#### compile(source_file, build_dir, engine, synctex, extra_args=None, environment=None)

Run latexmk for a one-shot compilation.

<a id="ktisma.infra.latexmk.LatexmkRunner.start_watch"></a>

#### start_watch(source_file, build_dir, engine, synctex, extra_args=None, environment=None)

Launch latexmk in continuous watch mode (latexmk -pvc).

<a id="ktisma.infra.latexmk.LatexmkWatchSession"></a>

### *class* ktisma.infra.latexmk.LatexmkWatchSession(source_file, build_dir, args, environment=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Polling watch session over a live latexmk -pvc subprocess.

<a id="ktisma.infra.latexmk.LatexmkWatchSession.poll"></a>

#### poll(timeout_seconds=0.5)

Return the next event of the session, or `None` when the delay elapses without one.

An event is a newer PDF, the end of the process, or the failure to start it. The failure and
the end are each reported once.

<a id="ktisma.infra.latexmk.LatexmkWatchSession.terminate"></a>

#### terminate()

Stop the process if it still runs, and return its final state.

The process receives a termination signal, then is killed when it has not stopped after
10 seconds.

<a id="module-ktisma.infra.locks"></a>

<a id="file-locks"></a>

## File locks

Exclusive locks of the build directories, held as files.

<a id="ktisma.infra.locks.FileLockManager"></a>

### *class* ktisma.infra.locks.FileLockManager

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete LockManager: file-based exclusive build locks.

Lock semantics per roadmap:
- Lock file path: <build-dir>/.ktisma.lock
- Acquisition uses exclusive creation.
- Lock contents: hostname, PID, source path, mode, creation timestamp.
- Stale recovery: same host + PID no longer exists.
- If unrecoverable, raise LockContention with dedicated exit code.

<a id="ktisma.infra.locks.FileLockManager.acquire"></a>

#### acquire(lock_file, source_path, mode)

Acquire an exclusive build lock.

<a id="ktisma.infra.locks.FileLockManager.release"></a>

#### release(lock_file)

Release a previously acquired build lock.

<a id="module-ktisma.infra.materialize"></a>

<a id="materialization"></a>

## Materialization

Copy of a compiled PDF to its final destination.

<a id="ktisma.infra.materialize.FileMaterializer"></a>

### *class* ktisma.infra.materialize.FileMaterializer

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete Materializer: copies build artifacts to final destinations.

Per roadmap: creates parent directories as needed.
Uses copy2 to preserve metadata. A successful PDF must never be lost.

<a id="ktisma.infra.materialize.FileMaterializer.materialize"></a>

#### materialize(source, destination)

Copy a build artifact to its final destination.

<a id="module-ktisma.infra.prerequisites"></a>

<a id="prerequisites"></a>

## Prerequisites

Detection of the programs and of the Python version that a build requires.

<a id="ktisma.infra.prerequisites.MIN_PYTHON_VERSION"></a>

### ktisma.infra.prerequisites.MIN_PYTHON_VERSION *= (3, 12)*

the bound of requires-python in pyproject.toml.

* **Type:**
  Lowest version that runs Ktisma

<a id="ktisma.infra.prerequisites.SystemPrerequisiteProbe"></a>

### *class* ktisma.infra.prerequisites.SystemPrerequisiteProbe

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete PrerequisiteProbe: checks system prerequisites.

<a id="ktisma.infra.prerequisites.SystemPrerequisiteProbe.check_latexmk"></a>

#### check_latexmk()

Check if latexmk is available on PATH.

<a id="ktisma.infra.prerequisites.SystemPrerequisiteProbe.check_engine"></a>

#### check_engine(engine)

Check if a specific LaTeX engine is available.

<a id="ktisma.infra.prerequisites.SystemPrerequisiteProbe.check_python_version"></a>

#### check_python_version()

Check if the Python version meets minimum requirements.

<a id="ktisma.infra.prerequisites.SystemPrerequisiteProbe.check_toml_support"></a>

#### check_toml_support()

Check if TOML parsing is available.

<a id="module-ktisma.infra.source_reader"></a>

<a id="source-reader"></a>

## Source reader

Extraction of the preamble and of the magic comments from a source file.

<a id="ktisma.infra.source_reader.FileSourceReader"></a>

### *class* ktisma.infra.source_reader.FileSourceReader

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete SourceReader: reads .tex files from disk and extracts magic comments.

<a id="ktisma.infra.source_reader.FileSourceReader.read_source"></a>

#### read_source(source_file)

Read a source file and extract preamble text and magic comments.

Per roadmap, infrastructure extracts the preamble (up to begin{document})
so domain code receives only the preamble text.

<a id="module-ktisma.infra.workspace"></a>

<a id="workspace"></a>

## Workspace

Resolution of the workspace root, and the file operations that the use-cases require.

<a id="ktisma.infra.workspace.resolve_workspace_root"></a>

### ktisma.infra.workspace.resolve_workspace_root(cli_workspace_root=None, source_dir=None)

Resolve the workspace root through Hodegos, stopping at the first answer.

Resolution order:

1. `--root` (CLI option), relative to the current folder
2. `KTISMA_ROOT` environment variable, when set and not empty
3. Outermost folder, from the start folder upward, that holds `ktisma.toml` at one of the
   places of Hodegos; the search starts at `source_dir` when the command names a source,
   and at the current folder otherwise
4. Current folder

The start changes step 3 only: a relative `--root` and a relative `KTISMA_ROOT` resolve
against the current folder.

Raises:
: ConfigError: Two places of the root hold a configuration file.

<a id="ktisma.infra.workspace.FileWorkspaceOps"></a>

### *class* ktisma.infra.workspace.FileWorkspaceOps

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Filesystem implementation for build-dir creation and cleanup helpers.

<a id="ktisma.infra.workspace.FileWorkspaceOps.ensure_directory"></a>

#### ensure_directory(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.path_exists"></a>

#### path_exists(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.is_directory"></a>

#### is_directory(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.list_directory"></a>

#### list_directory(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.read_text"></a>

#### read_text(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.read_bytes"></a>

#### read_bytes(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.write_text"></a>

#### write_text(path, content)

Write UTF-8 text to a file, creating its parent folders.

<a id="ktisma.infra.workspace.FileWorkspaceOps.remove_tree"></a>

#### remove_tree(path)

<a id="ktisma.infra.workspace.FileWorkspaceOps.glob_files"></a>

#### glob_files(path, pattern)
