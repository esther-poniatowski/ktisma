<a id="application"></a>

# Application

Application services: build, clean, build-log checks, doctor, inspect, batch, variants, configuration, and the service protocols.

<a id="module-ktisma.app.build"></a>

<a id="build"></a>

## Build

Use-case that builds one source: from its configuration to the PDF at its destination.

The sequence resolves the configuration, the engine and the route, checks the prerequisites, takes
the lock of the build directory, compiles, copies the PDF to its destination, and applies the
cleanup policy. A dry run stops before the prerequisites.

<a id="ktisma.app.build.BuildResult"></a>

### *class* ktisma.app.build.BuildResult(exit_code, engine=None, route=None, build_plan=None, backend_result=None, produced_paths=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of one build, with the decisions taken before it stopped.

A field left at `None` belongs to a step that the build did not reach. `produced_paths`
holds the PDF at its destination, and is empty when no copy took place.

<a id="ktisma.app.build.BuildResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.build.BuildResult.engine"></a>

#### engine *: [EngineDecision](domain.md#ktisma.domain.engine.EngineDecision) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.build.BuildResult.route"></a>

#### route *: [RouteDecision](domain.md#ktisma.domain.routing.RouteDecision) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.build.BuildResult.build_plan"></a>

#### build_plan *: [BuildDirPlan](domain.md#ktisma.domain.build_dir.BuildDirPlan) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.build.BuildResult.backend_result"></a>

#### backend_result *: [BackendResult](#ktisma.app.protocols.BackendResult) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.build.BuildResult.produced_paths"></a>

#### produced_paths *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]*

<a id="ktisma.app.build.BuildResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.build.execute_build"></a>

### ktisma.app.build.execute_build(ctx, request, services, route_resolvers=None, engine_rules=None)

Execute the build use-case.

<a id="ktisma.app.build.build_failure_diagnostics"></a>

### ktisma.app.build.build_failure_diagnostics(exc, \*, component, code, message)

Return the diagnostics of one build that raised `exc` within a series of builds.

The diagnostics that a Ktisma exception carries precede the one that names the failed build.

<a id="module-ktisma.app.clean"></a>

<a id="clean"></a>

## Clean

Use-case that removes the build directories of a source, or one build directory.

<a id="ktisma.app.clean.CleanResult"></a>

### *class* ktisma.app.clean.CleanResult(exit_code, removed_dirs=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of a cleaning, with the directories that were removed.

<a id="ktisma.app.clean.CleanResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.clean.CleanResult.removed_dirs"></a>

#### removed_dirs *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]*

<a id="ktisma.app.clean.CleanResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.clean.execute_clean"></a>

### ktisma.app.clean.execute_clean(target, workspace_root, config_loader, workspace_ops)

Clean build directories for a source file or a specific build directory.

If target is a .tex file, removes its build directory; `workspace_root` must then be the root
resolved for that source, as for `build`, so that the same configuration applies.
If target is a directory, removes it directly (if it looks like a ktisma build dir). Only
build directories are removed: they are derived and the next build recreates them. A folder
inside the state folder is never removed: the folder `.ktisma/` by name, and, when
`workspace_root` is given, the folder that its `state_dir` names.

<a id="module-ktisma.app.check_log"></a>

<a id="build-log-checks"></a>

## Build-log checks

Application use case for checking retained LaTeX build logs.

<a id="ktisma.app.check_log.BuildLogReport"></a>

### *class* ktisma.app.check_log.BuildLogReport(path, relative_path, evaluation)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Evaluation of one log with its path relative to the build directory.

<a id="ktisma.app.check_log.BuildLogReport.path"></a>

#### path *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.app.check_log.BuildLogReport.relative_path"></a>

#### relative_path *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.app.check_log.BuildLogReport.evaluation"></a>

#### evaluation *: [BuildLogEvaluation](domain.md#ktisma.domain.build_log.BuildLogEvaluation)*

<a id="ktisma.app.check_log.CheckLogResult"></a>

### *class* ktisma.app.check_log.CheckLogResult(exit_code, reports=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of checking every selected log.

<a id="ktisma.app.check_log.CheckLogResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.check_log.CheckLogResult.reports"></a>

#### reports *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[BuildLogReport](#ktisma.app.check_log.BuildLogReport)]*

<a id="ktisma.app.check_log.CheckLogResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.check_log.execute_check_log"></a>

### ktisma.app.check_log.execute_check_log(source_dir, build_dir_name, stem, channels, workspace_ops)

Find and evaluate build logs below one source directory.

* **Parameters:**
  * **source_dir** ([*Path*](https://docs.python.org/3/library/pathlib.html#pathlib.Path)) – Directory holding the configured build directory.
  * **build_dir_name** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – Build-directory path relative to `source_dir`.
  * **stem** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str) *|* *None*) – Optional document stem restricting the selected `.log` files.
  * **channels** ([*tuple*](https://docs.python.org/3/builtins/stdtypes.html#tuple) *[*[*str*](https://docs.python.org/3/builtins/stdtypes.html#str) *,*  *...* *]*) – Measurement channels retained in the report.
  * **workspace_ops** ([*WorkspaceOps*](#ktisma.app.protocols.WorkspaceOps)) – Filesystem operations supplied by the composition root.
* **Returns:**
  Selected reports, diagnostics, and the public exit status.
* **Return type:**
  [CheckLogResult](#ktisma.app.check_log.CheckLogResult)

<a id="module-ktisma.app.doctor"></a>

<a id="doctor"></a>

## Doctor

Use-case that checks the programs and the configuration that a build requires.

<a id="ktisma.app.doctor.DoctorResult"></a>

### *class* ktisma.app.doctor.DoctorResult(exit_code, checks=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of the checks, with one entry per program or capability examined.

<a id="ktisma.app.doctor.DoctorResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.doctor.DoctorResult.checks"></a>

#### checks *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[PrerequisiteCheck](#ktisma.app.protocols.PrerequisiteCheck)]*

<a id="ktisma.app.doctor.DoctorResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.doctor.execute_doctor"></a>

### ktisma.app.doctor.execute_doctor(workspace_root, config_loader, probe, root_origin=None, root_error=None)

Run prerequisite checks per roadmap doctor specification.

Verifies:
- latexmk is on PATH
- configured default engines are available
- Python meets minimum version requirement
- TOML parsing is available
- workspace root resolution works
- the configuration files of the resolved workspace root validate successfully

`root_error` carries the failure of the resolution of the root, such as `crossed-boundary`.
The failure is reported as a failed check of the configuration, and the other checks still
run, so the report stays complete.

<a id="module-ktisma.app.inspect"></a>

<a id="inspect"></a>

## Inspect

Use-cases that report the engine and the route of a source without compiling it.

<a id="ktisma.app.inspect.inspect_engine"></a>

### ktisma.app.inspect.inspect_engine(ctx, request, config_loader, source_reader, engine_rules=None)

Inspect engine selection without compiling.

Reuses the same config and decision path as build, stopping before compilation.

<a id="ktisma.app.inspect.inspect_route"></a>

### ktisma.app.inspect.inspect_route(ctx, request, config_loader, source_reader, route_resolvers=None)

Inspect routing without compiling.

Reuses the same config and decision path as build, stopping before compilation.

<a id="module-ktisma.app.batch"></a>

<a id="batch"></a>

## Batch

Use-case that builds the entrypoints of a directory tree.

<a id="ktisma.app.batch.BatchResult"></a>

### *class* ktisma.app.batch.BatchResult(exit_code, results=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of a batch, with one result per file whose build ran.

<a id="ktisma.app.batch.BatchResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.batch.BatchResult.results"></a>

#### results *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [BuildResult](#ktisma.app.build.BuildResult)]]*

<a id="ktisma.app.batch.BatchResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.batch.execute_batch"></a>

### ktisma.app.batch.execute_batch(source_dir, workspace_root, request, services, route_resolvers=None, engine_rules=None, root_of=None)

Build the entrypoint .tex files of a directory tree.

`root_of` returns the workspace root of the sources of a folder, so that a folder inside a
nested workspace, whose file sets `root = true`, builds against its own root. Without it,
every folder takes `workspace_root`.

An entrypoint declares a document class and opens the environment `document`, or bears one
of the names that `routing.entrypoint_names` holds in the configuration of its folder. A
diagnostic lists the other .tex files directly inside the directory.

Composes the same build use-case for each entrypoint.
batch –watch is unsupported in v1 and rejected explicitly.

<a id="module-ktisma.app.variants"></a>

<a id="variants"></a>

## Variants

Use-case that builds every variant that the configuration of a source declares.

<a id="ktisma.app.variants.VariantsResult"></a>

### *class* ktisma.app.variants.VariantsResult(exit_code, results=<factory>, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of the builds of all variants, with one result per variant that ran.

<a id="ktisma.app.variants.VariantsResult.exit_code"></a>

#### exit_code *: [ExitCode](domain.md#ktisma.domain.exit_codes.ExitCode)*

<a id="ktisma.app.variants.VariantsResult.results"></a>

#### results *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[VariantSpec](domain.md#ktisma.domain.context.VariantSpec), [BuildResult](#ktisma.app.build.BuildResult)]]*

<a id="ktisma.app.variants.VariantsResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.variants.validate_variant_name"></a>

### ktisma.app.variants.validate_variant_name(name)

Check if a variant name is valid for use in filenames.

<a id="ktisma.app.variants.execute_variants"></a>

### ktisma.app.variants.execute_variants(ctx, request, services, route_resolvers=None, engine_rules=None)

Build all configured variants for a source file.

Each variant uses its own build directory and produces a uniquely named output.

<a id="module-ktisma.app.configuration"></a>

<a id="configuration"></a>

## Configuration

Loading of the configuration that applies to one source, from its files to validated values.

<a id="ktisma.app.configuration.load_resolved_config"></a>

### ktisma.app.configuration.load_resolved_config(workspace_root, source_dir, config_loader, extra_layers=None)

Load, merge, and validate config layers for a source context.

<a id="ktisma.app.configuration.check_root_only_keys"></a>

### ktisma.app.configuration.check_root_only_keys(workspace_root, scope_dir, config_loader)

Reject a workspace-wide key in a file between the workspace root and `scope_dir`.

A command that names no source, such as `ktisma tex install`, reads the file of the root only.
The check reads the files between the root and the current folder as well, so that such a
command stops where a build of a source in that folder stops, instead of acting on the
dependencies of the root. The other keys of those files are neither merged nor validated.

Raises:
: ConfigError: A file below the root sets a key that only the file of the root sets.

<a id="module-ktisma.app.protocols"></a>

<a id="service-protocols"></a>

## Service protocols

Interfaces that the use-cases require, and the values that cross them.

The infrastructure implements the protocols, and the composition root supplies the
implementations, so that no use-case depends on a file system, a process or latexmk.

<a id="ktisma.app.protocols.ConfigLoader"></a>

### *class* ktisma.app.protocols.ConfigLoader(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Access to the configuration files that apply to a source.

<a id="ktisma.app.protocols.ConfigLoader.load_layers"></a>

#### load_layers(workspace_root, source_dir)

Load config layers from workspace root to source directory.

Returns layers ordered from lowest to highest precedence
(workspace config first, nearest overlays last).

<a id="ktisma.app.protocols.SourceReader"></a>

### *class* ktisma.app.protocols.SourceReader(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Access to the content of a source that the decisions depend on.

<a id="ktisma.app.protocols.SourceReader.read_source"></a>

#### read_source(source_file)

Read a source file and extract preamble text and magic comments.

<a id="ktisma.app.protocols.LockManager"></a>

### *class* ktisma.app.protocols.LockManager(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Exclusive access to a build directory, between processes.

<a id="ktisma.app.protocols.LockManager.acquire"></a>

#### acquire(lock_file, source_path, mode)

Acquire an exclusive build lock.

Raises LockContention if the lock cannot be acquired.

<a id="ktisma.app.protocols.LockManager.release"></a>

#### release(lock_file)

Release a previously acquired build lock.

<a id="ktisma.app.protocols.BackendResult"></a>

### *class* ktisma.app.protocols.BackendResult(success, exit_code, stdout='', stderr='', pdf_path=None, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of one run of the compilation backend.

`exit_code` is -1 when the backend did not start or exceeded its time limit. `pdf_path` is
`None` when no PDF was found.

<a id="ktisma.app.protocols.BackendResult.success"></a>

#### success *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.app.protocols.BackendResult.exit_code"></a>

#### exit_code *: [int](https://docs.python.org/3/builtins/functions.html#int)*

<a id="ktisma.app.protocols.BackendResult.stdout"></a>

#### stdout *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= ''*

<a id="ktisma.app.protocols.BackendResult.stderr"></a>

#### stderr *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= ''*

<a id="ktisma.app.protocols.BackendResult.pdf_path"></a>

#### pdf_path *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.protocols.BackendResult.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.protocols.WatchUpdate"></a>

### *class* ktisma.app.protocols.WatchUpdate(result, finished=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Event of a watch session: one compilation, or the end of the process when `finished`.

<a id="ktisma.app.protocols.WatchUpdate.result"></a>

#### result *: [BackendResult](#ktisma.app.protocols.BackendResult)*

<a id="ktisma.app.protocols.WatchUpdate.finished"></a>

#### finished *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.app.protocols.WatchSession"></a>

### *class* ktisma.app.protocols.WatchSession(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Compilation that runs until it is stopped, and reports each new PDF.

<a id="ktisma.app.protocols.WatchSession.poll"></a>

#### poll(timeout_seconds=0.5)

Wait briefly for a rebuild update or final process completion.

<a id="ktisma.app.protocols.WatchSession.terminate"></a>

#### terminate()

Terminate the active watch process and return its final status.

<a id="ktisma.app.protocols.BackendRunner"></a>

### *class* ktisma.app.protocols.BackendRunner(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Program that compiles a source, once or continuously.

<a id="ktisma.app.protocols.BackendRunner.compile"></a>

#### compile(source_file, build_dir, engine, synctex, extra_args=None, environment=None, force_full=False)

Run the compilation backend and return structured results.

With `force_full`, the backend reruns every step of the build, even when the inputs that
it recorded are unchanged.

<a id="ktisma.app.protocols.BackendRunner.start_watch"></a>

#### start_watch(source_file, build_dir, engine, synctex, extra_args=None, environment=None, force_full=False)

Launch the backend in continuous watch mode; `force_full` reruns the first build.

<a id="ktisma.app.protocols.TexRuntimeCheck"></a>

### *class* ktisma.app.protocols.TexRuntimeCheck(texmf_root=None, diagnostics=<factory>, digest=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Result of validating the selected managed TeX snapshot.

<a id="ktisma.app.protocols.TexRuntimeCheck.texmf_root"></a>

#### texmf_root *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.protocols.TexRuntimeCheck.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](domain.md#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.app.protocols.TexRuntimeCheck.digest"></a>

#### digest *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.protocols.TexRuntimeVerifier"></a>

### *class* ktisma.app.protocols.TexRuntimeVerifier(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Check of the managed TeX tree before a build uses it.

<a id="ktisma.app.protocols.TexRuntimeVerifier.verify"></a>

#### verify(workspace_root)

Validate the selected snapshot without fetching or installing packages.

<a id="ktisma.app.protocols.Materializer"></a>

### *class* ktisma.app.protocols.Materializer(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Transfer of a compiled PDF from the build directory to its destination.

<a id="ktisma.app.protocols.Materializer.materialize"></a>

#### materialize(source, destination)

Copy or move a build artifact to its final destination.

Creates parent directories as needed.

<a id="ktisma.app.protocols.WorkspaceOps"></a>

### *class* ktisma.app.protocols.WorkspaceOps(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

File operations that the use-cases require.

<a id="ktisma.app.protocols.WorkspaceOps.ensure_directory"></a>

#### ensure_directory(path)

Create a directory and any missing parents.

<a id="ktisma.app.protocols.WorkspaceOps.path_exists"></a>

#### path_exists(path)

Return whether a path exists.

<a id="ktisma.app.protocols.WorkspaceOps.is_directory"></a>

#### is_directory(path)

Return whether a path is a directory.

<a id="ktisma.app.protocols.WorkspaceOps.list_directory"></a>

#### list_directory(path)

List a directory’s entries.

<a id="ktisma.app.protocols.WorkspaceOps.read_text"></a>

#### read_text(path)

Read UTF-8 text from a file.

<a id="ktisma.app.protocols.WorkspaceOps.read_bytes"></a>

#### read_bytes(path)

Read the raw content of a file.

<a id="ktisma.app.protocols.WorkspaceOps.write_text"></a>

#### write_text(path, content)

Write UTF-8 text to a file, creating parents as needed.

<a id="ktisma.app.protocols.WorkspaceOps.remove_tree"></a>

#### remove_tree(path)

Recursively remove a directory tree.

<a id="ktisma.app.protocols.WorkspaceOps.glob_files"></a>

#### glob_files(path, pattern)

Return sorted files matching a glob pattern in a directory.

<a id="ktisma.app.protocols.PrerequisiteCheck"></a>

### *class* ktisma.app.protocols.PrerequisiteCheck(name, available, version=None, message='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Availability of one program or capability, with its version when known.

<a id="ktisma.app.protocols.PrerequisiteCheck.name"></a>

#### name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.app.protocols.PrerequisiteCheck.available"></a>

#### available *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.app.protocols.PrerequisiteCheck.version"></a>

#### version *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.protocols.PrerequisiteCheck.message"></a>

#### message *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= ''*

<a id="ktisma.app.protocols.PrerequisiteProbe"></a>

### *class* ktisma.app.protocols.PrerequisiteProbe(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Detection of the programs and capabilities that a build requires.

<a id="ktisma.app.protocols.PrerequisiteProbe.check_latexmk"></a>

#### check_latexmk()

Check if latexmk is available on PATH.

<a id="ktisma.app.protocols.PrerequisiteProbe.check_engine"></a>

#### check_engine(engine)

Check if a specific LaTeX engine is available.

<a id="ktisma.app.protocols.PrerequisiteProbe.check_python_version"></a>

#### check_python_version()

Check if the Python version meets minimum requirements.

<a id="ktisma.app.protocols.PrerequisiteProbe.check_toml_support"></a>

#### check_toml_support()

Check if TOML parsing is available.

<a id="ktisma.app.protocols.PostProcessor"></a>

### *class* ktisma.app.protocols.PostProcessor(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Step that the caller adds between the copy of the PDF and the cleanup.

<a id="ktisma.app.protocols.PostProcessor.process"></a>

#### process(materialized_pdf, ctx, variant=None)

Run post-materialization steps before cleanup.

<a id="ktisma.app.protocols.BuildServices"></a>

### *class* ktisma.app.protocols.BuildServices(config_loader, source_reader, lock_manager, backend_runner, materializer, prerequisite_probe, workspace_ops, post_processor=None, tex_runtime_verifier=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Bundle of protocol dependencies for build use-cases.

Constructed once at the composition root and threaded through
`execute_build`, `execute_batch`, and `execute_variants`
instead of passing each dependency as a separate argument.

<a id="ktisma.app.protocols.BuildServices.config_loader"></a>

#### config_loader *: [ConfigLoader](#ktisma.app.protocols.ConfigLoader)*

<a id="ktisma.app.protocols.BuildServices.source_reader"></a>

#### source_reader *: [SourceReader](#ktisma.app.protocols.SourceReader)*

<a id="ktisma.app.protocols.BuildServices.lock_manager"></a>

#### lock_manager *: [LockManager](#ktisma.app.protocols.LockManager)*

<a id="ktisma.app.protocols.BuildServices.backend_runner"></a>

#### backend_runner *: [BackendRunner](#ktisma.app.protocols.BackendRunner)*

<a id="ktisma.app.protocols.BuildServices.materializer"></a>

#### materializer *: [Materializer](#ktisma.app.protocols.Materializer)*

<a id="ktisma.app.protocols.BuildServices.prerequisite_probe"></a>

#### prerequisite_probe *: [PrerequisiteProbe](#ktisma.app.protocols.PrerequisiteProbe)*

<a id="ktisma.app.protocols.BuildServices.workspace_ops"></a>

#### workspace_ops *: [WorkspaceOps](#ktisma.app.protocols.WorkspaceOps)*

<a id="ktisma.app.protocols.BuildServices.post_processor"></a>

#### post_processor *: [PostProcessor](#ktisma.app.protocols.PostProcessor) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.app.protocols.BuildServices.tex_runtime_verifier"></a>

#### tex_runtime_verifier *: [TexRuntimeVerifier](#ktisma.app.protocols.TexRuntimeVerifier) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*
