<a id="infrastructure"></a>

# Infrastructure

Infrastructure adapters: config loading, location of the root and its configuration files, latexmk invocation, file locks, materialization, prerequisite probing, source reading, and workspace ops.

<a id="module-ktisma.infra.config_loader"></a>

<a id="config-loader"></a>

## Config loader

Configuration files of Ktisma, read as layers from the stack that the locator returns.

The locator of location.py finds the file of the workspace root and the file of each folder
between the root and the source. This module parses each file and anchors its relative paths at
the workspace root.

<a id="ktisma.infra.config_loader.TomlConfigLoader"></a>

### *class* ktisma.infra.config_loader.TomlConfigLoader(locator)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Concrete ConfigLoader: reads the configuration files that the locator finds.

Args:
: locator: Locator of the command, which holds its location options.

<a id="ktisma.infra.config_loader.TomlConfigLoader.load_layers"></a>

#### load_layers(workspace_root, source_dir)

Load the configuration layers from the workspace root toward the source directory.

Returns layers ordered from lowest to highest precedence: the file of the workspace root,
then the file of each folder from the root down to `source_dir`. The layer of the root is
the file that configures the folder `workspace_root`; a root without a file yields no
such layer. Every layer anchors its relative paths at the workspace root, whatever folder
holds it.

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

#### compile(source_file, build_dir, engine, synctex, extra_args=None, environment=None, force_full=False)

Run latexmk for a one-shot compilation; `force_full` passes `-g`.

<a id="ktisma.infra.latexmk.LatexmkRunner.start_watch"></a>

#### start_watch(source_file, build_dir, engine, synctex, extra_args=None, environment=None, force_full=False)

Launch latexmk in continuous watch mode (latexmk -pvc); `force_full` passes `-g`.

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

<a id="module-ktisma.infra.location"></a>

<a id="location"></a>

## Location

Location of the workspace root and of its configuration files, answered by Hodegos for Ktisma.

Hodegos resolves the root of a command and the places of ktisma.toml, as its specification states
([https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md)). The ordinary places
of a folder are ktisma.toml in the folder, the same file in its subfolder .config/, and the same
file in its subfolder config/. Two places of one folder holding a file is an error. The option
–config names the file of the root, and the option –config-for binds a file to one folder.
Ktisma stacks one file per folder: the file of the root configures the whole workspace, and the
file of each folder below it overlays the configuration of that folder. A file that sets
root = true opens a workspace of its own: the search of the root stops at the folder that the
file configures, so a project nested in a larger workspace resolves to the same root as in a copy
of its own.

This module is the only one that asks Hodegos for a location. The loader reads the files that the
locator returns, and the composition root asks the locator for the root of each command.

<a id="ktisma.infra.location.ROOT_KEY"></a>

### ktisma.infra.location.ROOT_KEY *= 'root'*

Key of a configuration file whose value true makes the configured folder a workspace root.

<a id="ktisma.infra.location.opens_workspace"></a>

### ktisma.infra.location.opens_workspace(location, files)

Return whether a configuration file sets `root = true`, the boundary test of Ktisma.

Hodegos calls the test on each configuration file that its search meets, and stops the search
at the first file for which the test holds. The test reads the file through the port of
Hodegos, so that the search reads the same files as the discovery.

Raises:
: ConfigLoadError: The file cannot be read or does not parse as TOML.

<a id="ktisma.infra.location.TOOL"></a>

### ktisma.infra.location.TOOL *= Tool(name='ktisma', extensions=('toml',), pyproject=False, stacked=True, boundary=<function opens_workspace>)*

the file ktisma.toml, the variable KTISMA_ROOT, one file
stacked per folder, and the key root as the boundary of a workspace. The search of the root takes
the nearest folder whose file sets root = true, else the outermost folder holding a file.

* **Type:**
  Convention of Ktisma for Hodegos

<a id="ktisma.infra.location.CONFIG_FILENAME"></a>

### ktisma.infra.location.CONFIG_FILENAME *= 'ktisma.toml'*

Name of the configuration file at each of the three ordinary places of a folder.

<a id="ktisma.infra.location.LocationRequest"></a>

### *class* ktisma.infra.location.LocationRequest(root=None, config=None, places=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Options of one command that locate its root and its configuration files.

`root` holds the value of `--root`, `config` the value of `--config`, and `places`
the values of `--config-for`, each a folder with the file that configures it. A field left
at its default leaves the choice to `KTISMA_ROOT` and to the search. Every path is absolute
or relative to the current folder. Hodegos rejects a request that gives both `config` and
`places`.

<a id="ktisma.infra.location.LocationRequest.root"></a>

#### root *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.infra.location.LocationRequest.config"></a>

#### config *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.infra.location.LocationRequest.places"></a>

#### places *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)], ...]* *= ()*

<a id="ktisma.infra.location.WorkspaceLocator"></a>

### *class* ktisma.infra.location.WorkspaceLocator(request=LocationRequest(root=None, config=None, places=()), files=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Answer every question of one command about its root and its configuration files.

Args:
: request: Location options of the command.
  files: Port through which Hodegos reads every file; the local file system by default.

<a id="ktisma.infra.location.WorkspaceLocator.locate"></a>

#### locate(start=None, \*, root=None)

Return the root, its configuration and the stack from the root to `start`.

Args:
: start: Folder where the search of the root begins, such as the folder of a source;
  : the current folder by default. The start bounds the stack, whereas the options
    and a relative `KTISMA_ROOT` resolve against the current folder.
  <br/>
  root: Root already resolved for this command, which replaces the value of `--root`.
  : The loader passes it, so that the stack belongs to the root of the command.

Raises:
: ConfigError: Hodegos rejects the request: a named file does not exist, two places of
  : one folder hold a file, the request is invalid, or a given root lies above a
    folder whose file sets `root = true` (`crossed-boundary`). The diagnostic
    carries the code of Hodegos.

<a id="ktisma.infra.location.WorkspaceLocator.root_of"></a>

#### root_of(start=None)

Return the real path of the root that the search from `start` selects.

<a id="ktisma.infra.location.WorkspaceLocator.describe"></a>

#### describe(found)

Return the rule that selected the root of `found`, and the source of its file.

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

File operations that the use-cases require: build folders, cleanup and reads.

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
