<a id="domain"></a>

# Domain

Pure domain model: build context, build-log evaluation, configuration, engine selection, routing, and error vocabulary. No I/O.

<a id="module-ktisma.domain.build_dir"></a>

<a id="build-directories"></a>

## Build directories

Location of the files of one build, below the folder of its source.

<a id="ktisma.domain.build_dir.TEX_ENVIRONMENT_KEY"></a>

### ktisma.domain.build_dir.TEX_ENVIRONMENT_KEY *= 'tex_environment'*

Key of the build metadata that records the TeX environment of the last successful build.

<a id="ktisma.domain.build_dir.SYSTEM_TEX"></a>

### ktisma.domain.build_dir.SYSTEM_TEX *= 'system'*

the TeX installation alone.

* **Type:**
  TeX environment of a workspace that declares no TeX dependency

<a id="ktisma.domain.build_dir.tex_environment"></a>

### ktisma.domain.build_dir.tex_environment(snapshot_digest)

Return the identity of the TeX environment of a build.

The identity is the digest of the selected snapshot of the managed TeX dependencies, or
SYSTEM_TEX when the workspace declares none.

<a id="ktisma.domain.build_dir.latexmk_database"></a>

### ktisma.domain.build_dir.latexmk_database(plan)

Return the file in which latexmk records the inputs of the builds of a build directory.

<a id="ktisma.domain.build_dir.requires_full_run"></a>

### ktisma.domain.build_dir.requires_full_run(recorded, current, has_database)

Return whether a build reruns every step of latexmk.

latexmk records each input of a build by its path, and a new snapshot leaves the files of the
former one in place. Therefore, latexmk finds its recorded inputs unchanged after a change of
snapshot, and keeps the output of the former snapshot. A build directory that holds a database
of latexmk reruns every step when the TeX environment recorded by the last successful build
differs from the current one, and when no build recorded one. Without a database, latexmk runs
every step anyway.

<a id="ktisma.domain.build_dir.BuildDirPlan"></a>

### *class* ktisma.domain.build_dir.BuildDirPlan(build_dir, expected_pdf, lock_file, metadata_file, source_stem, variant=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Paths of one build directory: the compiled PDF, the lock and the metadata.

<a id="ktisma.domain.build_dir.BuildDirPlan.build_dir"></a>

#### build_dir *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.build_dir.BuildDirPlan.expected_pdf"></a>

#### expected_pdf *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.build_dir.BuildDirPlan.lock_file"></a>

#### lock_file *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.build_dir.BuildDirPlan.metadata_file"></a>

#### metadata_file *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.build_dir.BuildDirPlan.source_stem"></a>

#### source_stem *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.build_dir.BuildDirPlan.variant"></a>

#### variant *: [VariantSpec](#ktisma.domain.context.VariantSpec) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.build_dir.BuildDirPlan.to_dict"></a>

#### to_dict()

Return the JSON form of the plan, with the name of the variant when there is one.

<a id="ktisma.domain.build_dir.plan_build_dir"></a>

### ktisma.domain.build_dir.plan_build_dir(ctx, config, variant=None)

Plan the build directory and expected artifact paths.

Default pattern per roadmap:
- <source-dir>/.ktisma_build/<stem>/
- <source-dir>/.ktisma_build/<stem>-<variant>/ for variants

<a id="module-ktisma.domain.build_log"></a>

<a id="build-log-evaluation"></a>

## Build-log evaluation

Pure classification of LaTeX build logs against a zero baseline.

<a id="ktisma.domain.build_log.FindingCount"></a>

### *class* ktisma.domain.build_log.FindingCount(name, count)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Count one class of defect found in a LaTeX log.

<a id="ktisma.domain.build_log.FindingCount.name"></a>

#### name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.build_log.FindingCount.count"></a>

#### count *: [int](https://docs.python.org/3/builtins/functions.html#int)*

<a id="ktisma.domain.build_log.BuildLogEvaluation"></a>

### *class* ktisma.domain.build_log.BuildLogEvaluation(findings, output_line, channel_lines)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Results obtained by evaluating one LaTeX log.

<a id="ktisma.domain.build_log.BuildLogEvaluation.findings"></a>

#### findings *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[FindingCount](#ktisma.domain.build_log.FindingCount), ...]*

<a id="ktisma.domain.build_log.BuildLogEvaluation.output_line"></a>

#### output_line *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

<a id="ktisma.domain.build_log.BuildLogEvaluation.channel_lines"></a>

#### channel_lines *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]*

<a id="ktisma.domain.build_log.BuildLogEvaluation.passed"></a>

#### *property* passed *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return whether the log satisfies the zero baseline.

<a id="ktisma.domain.build_log.decode_build_log"></a>

### ktisma.domain.build_log.decode_build_log(data)

Decode the bytes of one LaTeX log, replacing each invalid UTF-8 sequence.

A LaTeX log is not guaranteed to be valid UTF-8. pdfTeX wraps a log line after a fixed number
of bytes, so it can split a multi-byte character across two lines, and it prints the glyphs of
an 8-bit font encoding as raw bytes in box displays. Every pattern classified here is ASCII,
and the decoder replaces only the maximal invalid subsequence with U+FFFD: every ASCII byte,
line breaks included, decodes to itself. Classification and line splitting therefore match
those of the raw bytes, and the valid UTF-8 text of a reported line stays readable. A Latin-1
fallback would be lossless but would garble the valid text of a failing line, and would turn
the byte 0x85 into U+0085, which `str.splitlines` treats as a line boundary.

* **Parameters:**
  **data** ([*bytes*](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – Raw content of one LaTeX log.
* **Returns:**
  Text of the log, with U+FFFD in place of each invalid UTF-8 sequence.
* **Return type:**
  [str](https://docs.python.org/3/builtins/stdtypes.html#str)

<a id="ktisma.domain.build_log.evaluate_build_log"></a>

### ktisma.domain.build_log.evaluate_build_log(text, channels=())

Evaluate one log and retain the requested measurement-channel lines.

* **Parameters:**
  * **text** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – Complete text of one LaTeX log.
  * **channels** ([*tuple*](https://docs.python.org/3/builtins/stdtypes.html#tuple) *[*[*str*](https://docs.python.org/3/builtins/stdtypes.html#str) *,*  *...* *]*) – Channel names whose lines begin with `[<channel>]`.
* **Returns:**
  Counts, the last output record, and the selected channel lines.
* **Return type:**
  [BuildLogEvaluation](#ktisma.domain.build_log.BuildLogEvaluation)

<a id="module-ktisma.domain.config"></a>

<a id="configuration"></a>

## Configuration

Configuration of Ktisma: its keys, their validation, and the merge of its layers.

A configuration is a stack of layers: the built-in defaults, the file of the workspace root,
the file of each folder down to the source, and the options of the command line.
merge_config_layers merges the layers, validate_config reports every invalid key or value, and
resolve_config converts the validated table into typed values.

<a id="ktisma.domain.config.CleanupPolicy"></a>

### *class* ktisma.domain.config.CleanupPolicy

Bases: [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Condition under which a build directory is removed after a build.

`on_success` requires the compilation to succeed, and `on_output_success` also requires the
PDF to reach its destination. No policy removes the directory of a failed compilation.

<a id="ktisma.domain.config.CleanupPolicy.NEVER"></a>

#### NEVER *= 'never'*

<a id="ktisma.domain.config.CleanupPolicy.ON_SUCCESS"></a>

#### ON_SUCCESS *= 'on_success'*

<a id="ktisma.domain.config.CleanupPolicy.ON_OUTPUT_SUCCESS"></a>

#### ON_OUTPUT_SUCCESS *= 'on_output_success'*

<a id="ktisma.domain.config.CleanupPolicy.ALWAYS"></a>

#### ALWAYS *= 'always'*

<a id="ktisma.domain.config.ConfigLayer"></a>

### *class* ktisma.domain.config.ConfigLayer(data, source, label, base_dir=None, is_workspace_root=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One source of configuration values, before the merge.

<a id="ktisma.domain.config.ConfigLayer.data"></a>

#### data *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]*

<a id="ktisma.domain.config.ConfigLayer.source"></a>

#### source *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)*

<a id="ktisma.domain.config.ConfigLayer.label"></a>

#### label *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.ConfigLayer.base_dir"></a>

#### base_dir *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.config.ConfigLayer.is_workspace_root"></a>

#### is_workspace_root *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.config.BuildConfig"></a>

### *class* ktisma.domain.config.BuildConfig(out_dir_name, cleanup, synctex)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Values of the table `[build]`: the build directory, its cleanup, and SyncTeX.

<a id="ktisma.domain.config.BuildConfig.out_dir_name"></a>

#### out_dir_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.BuildConfig.cleanup"></a>

#### cleanup *: [CleanupPolicy](#ktisma.domain.config.CleanupPolicy)*

<a id="ktisma.domain.config.BuildConfig.synctex"></a>

#### synctex *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.domain.config.EngineConfig"></a>

### *class* ktisma.domain.config.EngineConfig(default, modern_default, strict_detection)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Values of the table `[engines]`.

`default` applies without a marker in the preamble, and `modern_default` when the markers
fit both XeLaTeX and LuaLaTeX. `strict_detection` turns the latter case into an error.

<a id="ktisma.domain.config.EngineConfig.default"></a>

#### default *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.EngineConfig.modern_default"></a>

#### modern_default *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.EngineConfig.strict_detection"></a>

#### strict_detection *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.domain.config.RoutingConfig"></a>

### *class* ktisma.domain.config.RoutingConfig(source_suffix, output_suffix, preserve_relative, collapse_entrypoint_names, entrypoint_names, default_filename_suffix, variant_filename_suffix, artifact_dirs=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Values of the table `[routing]`, which derive a destination from the place of a source.

<a id="ktisma.domain.config.RoutingConfig.source_suffix"></a>

#### source_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.RoutingConfig.output_suffix"></a>

#### output_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.RoutingConfig.preserve_relative"></a>

#### preserve_relative *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.domain.config.RoutingConfig.collapse_entrypoint_names"></a>

#### collapse_entrypoint_names *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

<a id="ktisma.domain.config.RoutingConfig.entrypoint_names"></a>

#### entrypoint_names *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.config.RoutingConfig.default_filename_suffix"></a>

#### default_filename_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.RoutingConfig.variant_filename_suffix"></a>

#### variant_filename_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.RoutingConfig.artifact_dirs"></a>

#### artifact_dirs *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.config.VariantConfig"></a>

### *class* ktisma.domain.config.VariantConfig(payload='', engine=None, output=None, filename_suffix=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One entry of the table `[variants]`.

`payload` is the TeX code executed before the source. A field left at `None` leaves the
choice to the source and to the tables `[engines]` and `[routing]`.

<a id="ktisma.domain.config.VariantConfig.payload"></a>

#### payload *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= ''*

<a id="ktisma.domain.config.VariantConfig.engine"></a>

#### engine *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.config.VariantConfig.output"></a>

#### output *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.config.VariantConfig.filename_suffix"></a>

#### filename_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.config.VariantConfig.to_spec"></a>

#### to_spec(name)

Return the variant that a build applies, under the name that the table gives it.

<a id="ktisma.domain.config.TexDependency"></a>

### *class* ktisma.domain.config.TexDependency(name, repository, commit, builder, provides)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One TeX package that the workspace requires, pinned at a Git commit.

`builder` names the installer of the package, and `provides` lists the TeX files that the
package must supply.

<a id="ktisma.domain.config.TexDependency.name"></a>

#### name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.TexDependency.repository"></a>

#### repository *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.TexDependency.commit"></a>

#### commit *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.TexDependency.builder"></a>

#### builder *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.config.TexDependency.provides"></a>

#### provides *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]*

<a id="ktisma.domain.config.TexConfig"></a>

### *class* ktisma.domain.config.TexConfig(dependencies: 'tuple[TexDependency, ...]' = ())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

<a id="ktisma.domain.config.TexConfig.dependencies"></a>

#### dependencies *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[TexDependency](#ktisma.domain.config.TexDependency), ...]* *= ()*

<a id="ktisma.domain.config.ResolvedConfig"></a>

### *class* ktisma.domain.config.ResolvedConfig(schema_version, build, engines, routing, routes=<factory>, variants=<factory>, provenance=<factory>, placeholders=<factory>, tex=<factory>, state_dir='.ktisma')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Configuration that applies to one source, after the merge and the validation.

`routes` maps the pattern of a source to its destination, and `provenance` names the merged
layers from the lowest precedence to the highest.

<a id="ktisma.domain.config.ResolvedConfig.schema_version"></a>

#### schema_version *: [int](https://docs.python.org/3/builtins/functions.html#int)*

<a id="ktisma.domain.config.ResolvedConfig.build"></a>

#### build *: [BuildConfig](#ktisma.domain.config.BuildConfig)*

<a id="ktisma.domain.config.ResolvedConfig.engines"></a>

#### engines *: [EngineConfig](#ktisma.domain.config.EngineConfig)*

<a id="ktisma.domain.config.ResolvedConfig.routing"></a>

#### routing *: [RoutingConfig](#ktisma.domain.config.RoutingConfig)*

<a id="ktisma.domain.config.ResolvedConfig.routes"></a>

#### routes *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.config.ResolvedConfig.variants"></a>

#### variants *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [VariantConfig](#ktisma.domain.config.VariantConfig)]*

<a id="ktisma.domain.config.ResolvedConfig.provenance"></a>

#### provenance *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.config.ResolvedConfig.placeholders"></a>

#### placeholders *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.config.ResolvedConfig.tex"></a>

#### tex *: [TexConfig](#ktisma.domain.config.TexConfig)*

<a id="ktisma.domain.config.ResolvedConfig.state_dir"></a>

#### state_dir *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= '.ktisma'*

<a id="ktisma.domain.config.state_folder"></a>

### ktisma.domain.config.state_folder(workspace_root, config)

Return the state folder of a workspace: `state_dir` anchored at the workspace root.

<a id="ktisma.domain.config.check_layer_schemas"></a>

### ktisma.domain.config.check_layer_schemas(file_layers)

Check the `_schema` key of every configuration file and select the workspace schema.

The file of the workspace root, the layer flagged `is_workspace_root`, must declare the key,
and its identifier governs the resolved workspace. An overlay may omit the key; when it
declares the key, the value must be supported, but it cannot change the schema of the
workspace. A root without a file requires the key of no file.

Returns the identifier of the file of the root, or `None` when no such file declares a usable
one, together with the error diagnostics.

<a id="ktisma.domain.config.validate_config"></a>

### ktisma.domain.config.validate_config(data, schema_version=1)

Return one diagnostic per invalid key or value of a merged configuration.

An empty list means that resolve_config accepts the table. An unsupported schema version ends
the validation, since the known keys depend on it.

<a id="ktisma.domain.config.merge_config_layers"></a>

### ktisma.domain.config.merge_config_layers(layers)

Merge config layers from lowest to highest precedence.

Returns the merged dict and a list of provenance labels.
Layers should be ordered from lowest to highest precedence.

<a id="ktisma.domain.config.resolve_config"></a>

### ktisma.domain.config.resolve_config(merged, provenance)

Construct a ResolvedConfig from a merged config dict.

Expects *merged* to have been produced by a pipeline that starts with
`BUILTIN_DEFAULTS`, so every key is guaranteed present.

<a id="ktisma.domain.config.default_config"></a>

### ktisma.domain.config.default_config()

Return a ResolvedConfig with all built-in defaults.

<a id="module-ktisma.domain.context"></a>

<a id="build-context"></a>

## Build context

Values that describe one request: its source, its options and its variant.

<a id="ktisma.domain.context.SourceContext"></a>

### *class* ktisma.domain.context.SourceContext(source_file, source_dir, workspace_root)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Location of a source: the file, its folder, and the root of its workspace.

<a id="ktisma.domain.context.SourceContext.source_file"></a>

#### source_file *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.context.SourceContext.source_dir"></a>

#### source_dir *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.context.SourceContext.workspace_root"></a>

#### workspace_root *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.context.ToolkitInfo"></a>

### *class* ktisma.domain.context.ToolkitInfo(toolkit_root, installation_mode)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Location of an installation of Ktisma, and the way it was installed.

<a id="ktisma.domain.context.ToolkitInfo.toolkit_root"></a>

#### toolkit_root *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.context.ToolkitInfo.installation_mode"></a>

#### installation_mode *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.context.BuildRequest"></a>

### *class* ktisma.domain.context.BuildRequest(watch=False, dry_run=False, engine_override=None, output_path_override=None, output_dir_override=None, variant=None, variant_spec=None, variant_payload=None, include_default=False, json_output=False, cleanup_override=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Options of one build, as the caller gives them.

A field left at `None` leaves the choice to the source and to the configuration.
`variant_spec` supplies a complete variant, whereas `variant` names one of the
configuration.

<a id="ktisma.domain.context.BuildRequest.watch"></a>

#### watch *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.context.BuildRequest.dry_run"></a>

#### dry_run *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.context.BuildRequest.engine_override"></a>

#### engine_override *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.output_path_override"></a>

#### output_path_override *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.output_dir_override"></a>

#### output_dir_override *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.variant"></a>

#### variant *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.variant_spec"></a>

#### variant_spec *: [VariantSpec](#ktisma.domain.context.VariantSpec) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.variant_payload"></a>

#### variant_payload *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.BuildRequest.include_default"></a>

#### include_default *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.context.BuildRequest.json_output"></a>

#### json_output *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.context.BuildRequest.cleanup_override"></a>

#### cleanup_override *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.SourceInputs"></a>

### *class* ktisma.domain.context.SourceInputs(preamble, magic_comments=<factory>, begins_document=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the domain reads of a source file.

`begins_document` states whether the file itself opens the environment `document`
outside a comment. A file read through `\input` is not followed.

<a id="ktisma.domain.context.SourceInputs.preamble"></a>

#### preamble *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.context.SourceInputs.magic_comments"></a>

#### magic_comments *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.context.SourceInputs.begins_document"></a>

#### begins_document *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.context.VariantSpec"></a>

### *class* ktisma.domain.context.VariantSpec(name, payload, engine_override=None, output_override=None, filename_suffix=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Variant applied to one build.

`payload` is the TeX code executed before the source, and `name` distinguishes the build
directory and the output file of the variant.

<a id="ktisma.domain.context.VariantSpec.name"></a>

#### name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.context.VariantSpec.payload"></a>

#### payload *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.context.VariantSpec.engine_override"></a>

#### engine_override *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.VariantSpec.output_override"></a>

#### output_override *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.VariantSpec.filename_suffix"></a>

#### filename_suffix *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.context.VariantSpec.VALID_NAME_PATTERN"></a>

#### VALID_NAME_PATTERN *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]* *= '^[a-zA-Z][a-zA-Z0-9_-]\*$'*

<a id="ktisma.domain.context.is_valid_variant_name"></a>

### ktisma.domain.context.is_valid_variant_name(name)

Return whether a variant name is safe for filenames and CLI use.

<a id="module-ktisma.domain.diagnostics"></a>

<a id="diagnostics"></a>

## Diagnostics

Messages that the use-cases return to their caller, in place of printing them.

<a id="ktisma.domain.diagnostics.DiagnosticLevel"></a>

### *class* ktisma.domain.diagnostics.DiagnosticLevel

Bases: [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Severity of a diagnostic, from information to error.

<a id="ktisma.domain.diagnostics.DiagnosticLevel.INFO"></a>

#### INFO *= 'info'*

<a id="ktisma.domain.diagnostics.DiagnosticLevel.WARNING"></a>

#### WARNING *= 'warning'*

<a id="ktisma.domain.diagnostics.DiagnosticLevel.ERROR"></a>

#### ERROR *= 'error'*

<a id="ktisma.domain.diagnostics.Diagnostic"></a>

### *class* ktisma.domain.diagnostics.Diagnostic(level, component, code, message, evidence=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One message for the user.

`code` identifies the kind of the message for a program, and `evidence` lists the
observations that support it.

<a id="ktisma.domain.diagnostics.Diagnostic.level"></a>

#### level *: [DiagnosticLevel](#ktisma.domain.diagnostics.DiagnosticLevel)*

<a id="ktisma.domain.diagnostics.Diagnostic.component"></a>

#### component *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.diagnostics.Diagnostic.code"></a>

#### code *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.diagnostics.Diagnostic.message"></a>

#### message *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.diagnostics.Diagnostic.evidence"></a>

#### evidence *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.diagnostics.Diagnostic.to_dict"></a>

#### to_dict()

Return the JSON form of the diagnostic, without `evidence` when there is none.

<a id="module-ktisma.domain.engine"></a>

<a id="engine-selection"></a>

## Engine selection

Selection of the LaTeX engine from the content of a source.

<a id="ktisma.domain.engine.EngineDecision"></a>

### *class* ktisma.domain.engine.EngineDecision(engine, evidence=<factory>, ambiguous=False, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Engine selected for a source, with the reasons of the selection.

`ambiguous` states that the markers of the source fit several engines.

<a id="ktisma.domain.engine.EngineDecision.engine"></a>

#### engine *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.engine.EngineDecision.evidence"></a>

#### evidence *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

<a id="ktisma.domain.engine.EngineDecision.ambiguous"></a>

#### ambiguous *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.engine.EngineDecision.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.domain.engine.EngineDecision.to_dict"></a>

#### to_dict()

<a id="ktisma.domain.engine.EngineRule"></a>

### *class* ktisma.domain.engine.EngineRule(engine, markers)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Markers that a caller adds to the detection of one engine.

Each marker pairs a regular expression, searched in the preamble, with the description reported
as evidence.

<a id="ktisma.domain.engine.EngineRule.engine"></a>

#### engine *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

<a id="ktisma.domain.engine.EngineRule.markers"></a>

#### markers *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)]]*

<a id="ktisma.domain.engine.detect_engine"></a>

### ktisma.domain.engine.detect_engine(source_inputs, config, custom_rules=None)

Detect the appropriate LaTeX engine from source inputs and config.

Detection steps per roadmap:
1. Honor magic comment if present.
2. Scan preamble for definitive markers.
3. Handle ambiguous markers.
4. Fall back to config default.

<a id="module-ktisma.domain.filename_suffix"></a>

<a id="filename-suffixes"></a>

## Filename suffixes

Grammar of a filename suffix, the template that names the output of a build.

A build fills the template with the stem of its source and the name of its variant, empty in a
build without a variant, and appends the result to the name of the output. The template holds
literal text, the escaped braces {{ and }}, and the replacement fields {stem} and
{variant}, each with an optional format specification. A field admits no conversion: !r and
!a would put quote characters into the name of the output, and !s changes no string. The
fields are read from the template, so that the verdict holds for every stem and every variant.

<a id="ktisma.domain.filename_suffix.filename_suffix_error"></a>

### ktisma.domain.filename_suffix.filename_suffix_error(template)

Return why a filename suffix is rejected, or None when it is accepted.

The reason is a predicate on the template, such as contains the positional field {0}.

<a id="module-ktisma.domain.errors"></a>

<a id="errors"></a>

## Errors

Exceptions that stop a command, each with the exit code that it gives.

<a id="ktisma.domain.errors.KtismaError"></a>

### *exception* ktisma.domain.errors.KtismaError(exit_code, message, diagnostics=None)

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Base exception for ktisma failures that map to a public exit code.

<a id="ktisma.domain.errors.ConfigError"></a>

### *exception* ktisma.domain.errors.ConfigError(message, diagnostics=None)

Bases: [`KtismaError`](#ktisma.domain.errors.KtismaError)

Invalid configuration or invalid option, which the diagnostics detail.

<a id="ktisma.domain.errors.ConfigLoadError"></a>

### *exception* ktisma.domain.errors.ConfigLoadError(path, message)

Bases: [`ConfigError`](#ktisma.domain.errors.ConfigError)

Configuration file that cannot be read or parsed.

<a id="ktisma.domain.errors.PrerequisiteError"></a>

### *exception* ktisma.domain.errors.PrerequisiteError(message, diagnostics=None)

Bases: [`KtismaError`](#ktisma.domain.errors.KtismaError)

Absence of a program that the command requires.

<a id="ktisma.domain.errors.LockContention"></a>

### *exception* ktisma.domain.errors.LockContention(message, diagnostics=None)

Bases: [`KtismaError`](#ktisma.domain.errors.KtismaError)

Build directory locked by another process, or by a lock that cannot be recovered.

<a id="module-ktisma.domain.exit_codes"></a>

<a id="exit-codes"></a>

## Exit codes

Exit codes of the command line, which form a public interface.

<a id="ktisma.domain.exit_codes.ExitCode"></a>

### *class* ktisma.domain.exit_codes.ExitCode

Bases: [`IntEnum`](https://docs.python.org/3/library/enum.html#enum.IntEnum)

Status that a command returns, one per kind of failure.

<a id="ktisma.domain.exit_codes.ExitCode.SUCCESS"></a>

#### SUCCESS *= 0*

<a id="ktisma.domain.exit_codes.ExitCode.COMPILATION_FAILURE"></a>

#### COMPILATION_FAILURE *= 1*

<a id="ktisma.domain.exit_codes.ExitCode.CONFIG_ERROR"></a>

#### CONFIG_ERROR *= 2*

<a id="ktisma.domain.exit_codes.ExitCode.PREREQUISITE_FAILURE"></a>

#### PREREQUISITE_FAILURE *= 3*

<a id="ktisma.domain.exit_codes.ExitCode.LOCK_CONTENTION"></a>

#### LOCK_CONTENTION *= 4*

<a id="ktisma.domain.exit_codes.ExitCode.INTERNAL_ERROR"></a>

#### INTERNAL_ERROR *= 5*

<a id="module-ktisma.domain.routing"></a>

<a id="routing"></a>

## Routing

Selection of the destination of a compiled PDF.

<a id="ktisma.domain.routing.RouteDecision"></a>

### *class* ktisma.domain.routing.RouteDecision(destination, matched_rule=None, fallback=False, diagnostics=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Destination of a PDF, with the rule that selected it.

`fallback` states that no rule applied, so that the PDF is placed beside its source.

<a id="ktisma.domain.routing.RouteDecision.destination"></a>

#### destination *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

<a id="ktisma.domain.routing.RouteDecision.matched_rule"></a>

#### matched_rule *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

<a id="ktisma.domain.routing.RouteDecision.fallback"></a>

#### fallback *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

<a id="ktisma.domain.routing.RouteDecision.diagnostics"></a>

#### diagnostics *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Diagnostic](#ktisma.domain.diagnostics.Diagnostic)]*

<a id="ktisma.domain.routing.RouteDecision.to_dict"></a>

#### to_dict(source)

<a id="ktisma.domain.routing.PlaceholderError"></a>

### *exception* ktisma.domain.routing.PlaceholderError(diagnostics)

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Raised when an output template names a placeholder that cannot be resolved.

<a id="ktisma.domain.routing.resolve_artifact_name"></a>

### ktisma.domain.routing.resolve_artifact_name(ctx, config)

Return the name of the nearest ancestor directory of the source that holds one artifact.

An ancestor qualifies when its workspace-relative path matches one of
`config.routing.artifact_dirs` component by component (`fnmatch` per component, so a
pattern `items/*` names the directories directly under `items/` and no deeper one).

<a id="ktisma.domain.routing.expand_placeholders"></a>

### ktisma.domain.routing.expand_placeholders(template, ctx, config)

Substitute `{name}` placeholders in an output template.

Available names: `stem` (source filename without extension), `artifact` (see
[`resolve_artifact_name()`](#ktisma.domain.routing.resolve_artifact_name)), and every user-defined entry of `[placeholders]`.
A placeholder that cannot be resolved yields an error diagnostic instead of a literal name.

<a id="ktisma.domain.routing.resolve_route"></a>

### ktisma.domain.routing.resolve_route(ctx, source_inputs, config, output_path_override=None, output_dir_override=None, extra_resolvers=None)

Resolve the output destination for a compiled PDF.

Precedence per roadmap:
1. CLI output-file override
2. CLI output-directory override
3. Magic-comment output override
4. Custom route resolvers
5. Explicit config route rules
6. Suffix convention
7. Safe fallback beside the source file

<a id="ktisma.domain.routing.resolve_requested_route"></a>

### ktisma.domain.routing.resolve_requested_route(ctx, source_inputs, config, request, extra_resolvers=None)

Resolve the output destination of a request, with the overrides that the request holds.

A build and the inspection of its route call this function, so that both give one answer.
