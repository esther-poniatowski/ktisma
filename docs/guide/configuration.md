# Configuration Reference

The configuration of Ktisma has a single format: TOML, in one file per folder.

## Configuration Files and Their Places

Ktisma reads one configuration file per folder and stacks the files of nested folders. The three ordinary places of each folder use the name `ktisma.toml`, without a leading dot. The search skips the former name `.ktisma.toml` at these places.

Two kinds of file are distinguished by their folder:

- **The workspace-root file** holds the configuration of the whole workspace. The workspace-root file lies at an ordinary or named place of the workspace root, unless the option `--config` names another file.
- **An overlay** holds the configuration of its own folder and of the folders below it. Each folder below the workspace root, down to the source directory included, may hold one overlay.

[Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md) checks three [ordinary places](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md#the-places-of-a-folder) in each folder:

1. `ktisma.toml` in the folder;
2. `ktisma.toml` in the subfolder `.config/` of the folder;
3. `ktisma.toml` in the subfolder `config/` of the folder.

Ktisma skips the table `[tool.ktisma]` in `pyproject.toml`. The search accepts at most one configuration file across the ordinary and named places of a folder. Two occupied places raise an error that names both files. The option `--config` replaces even competing files at the root. In `config/`, the search checks only `ktisma.toml`. Files of other tools, such as `config/black.toml`, raise no error.

A file at an ordinary place needs no option. A file kept elsewhere, such as in `config/tools/`, needs one of the following options. Relative paths resolve against the current folder.

- The option `--config` selects the file for the resolved root. The search still checks the ordinary places of each folder below the root for overlays.
- `--config-for DIR FILE` binds `FILE` to `DIR` for this invocation. The search checks that file as an additional place of `DIR`. Repeat the option for distinct folders. This additional position is a *named place*. The file serves as the workspace-root file when `DIR` is the root. When `DIR` lies below the root on the search path, the file serves as an overlay.

Both commands run from the folder `.`. The file `lectures-tex/ktisma.toml` contains no boundary marker. The folder `.` and its ancestors have no configuration at their ordinary places. The variable `KTISMA_ROOT` is unset.

```sh
ktisma build lectures-tex/week1.tex --config config/tools/ktisma.toml
ktisma build lectures-tex/week1.tex --config-for . config/tools/ktisma.toml
```

- With `--config`, the search selects `lectures-tex/` as the root. The option replaces its root file `lectures-tex/ktisma.toml` with `config/tools/ktisma.toml`. The stack contains only the supplied file.
- With `--config-for`, the search also finds a configuration for `.` and selects that folder as the root. The stack begins with `config/tools/ktisma.toml`. The file `lectures-tex/ktisma.toml` now serves as an overlay.

If `lectures-tex/ktisma.toml` sets `root = true`, both commands select `lectures-tex/` as the root. The option `--config` still replaces its file. The named place of `.` lies above the boundary. The second command reads only `lectures-tex/ktisma.toml`.

When one of these options cannot be applied, the command stops with exit code `2` and one of three diagnostics:

- `missing-config`: a file named by either option does not exist;
- `competing-places`: two places of one folder hold configuration files;
- `invalid-request`: the options are invalid:
  - both options are given;
  - the option `--config-for` names one folder twice;
  - one file configures two of the folders read by the command;
  - the file bound to a folder already lies at an ordinary place of that folder;
  - the bound file lacks the extension `.toml`, or is named `pyproject.toml`.

The search checks a named place when it visits the folder. Each bound file must exist even when the search never reaches its folder. The option `--root` or the variable `KTISMA_ROOT` can select a root outside the search path. Such a root can use its named place. The fallback to the current folder checks only ordinary places when the start lies outside that folder.

The state folder holds the TeX snapshots of `ktisma tex install`, the pointer `tex-current` that selects one of them, and the lock of a running installation. This folder is `.ktisma/` below the workspace root, unless another folder is named by the key `state_dir` of the workspace-root file (see [State Folder](#state-folder)). It holds no configuration file.

## File Format

TOML is the only supported format. Configuration is parsed with the module `tomllib` of the Python 3.12+ standard library. No INI, YAML, shell fragments, or custom parsers are supported.

## Full Example

```toml
_schema = "ktisma:configuration@1"
state_dir = ".ktisma"

[build]
out_dir_name = ".ktisma_build"
cleanup = "on_output_success"
synctex = true

[engines]
default = "pdflatex"
modern_default = "lualatex"
strict_detection = false

[routing]
source_suffix = "-tex"
output_suffix = "-pdfs"
preserve_relative = true
collapse_entrypoint_names = false
entrypoint_names = ["main", "index"]
default_filename_suffix = ""
variant_filename_suffix = "_{variant}"

[routes]
"lectures-tex/**" = "lectures-pdfs/"
"drafts/*.tex" = "output/"
"thesis/main.tex" = "~/Documents/thesis-builds/"

[variants.review]
payload = "\\def\\ShowReviewMarkup{}"
filename_suffix = "_review"
```

## Schema Reference

### Top Level

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `_schema` | string | none | Format identifier, first key of the file, required in the workspace-root file: `ktisma:configuration@1`, or `ktisma:configuration@2` to enable TeX dependencies. |
| `root` | boolean | `false` | Set to `true`, makes the folder configured by the file a boundary folder, the root of a workspace of its own. See [Workspace Root Resolution](#workspace-root-resolution). |
| `state_dir` | string | `".ktisma"` | State folder of the workspace, relative to the workspace root. Accepted in the workspace-root file only. See [State Folder](#state-folder). |

### State Folder

The place of the state folder is set by the key `state_dir`, a path relative to the workspace root. The path must name a folder strictly below the root: an absolute path, a path holding `..`, and an empty path or `.` stop the command with exit code `2` and the diagnostic `invalid-state-dir`. The key is accepted by both formats, `ktisma:configuration@1` and `ktisma:configuration@2`. Without the key, the state folder is `.ktisma/`.

The key may be set only in the workspace-root file, since one state folder serves the whole workspace and the command `ktisma tex install` uses the configuration of the root alone. When `state_dir` is set in an overlay, the command stops with exit code `2` and the diagnostic `state-dir-not-root`, which names the file.

After a change of `state_dir`, the former folder is neither read nor deleted. To keep the installed snapshots, move the former folder to the new place, for instance with `mv .ktisma .cache/ktisma`: a snapshot holds no absolute path, so it is valid at its new place. Without the move, the snapshot is reported as stale by the command `ktisma tex check`. To install it again in the new folder, run `ktisma tex install`; the former folder can then be deleted by hand. The command `ktisma clean` removes no folder inside the state folder, at its configured place or at `.ktisma/`.

### `[build]`

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `out_dir_name` | string | `".ktisma_build"` | Name of the folder created inside the source directory, which holds one build directory per source and variant. |
| `cleanup` | string | `"on_output_success"` | Cleanup policy. One of: `never`, `on_success`, `on_output_success`, `always`. No policy removes the directory of a failed compilation or of a watch session. |
| `synctex` | boolean | `true` | Enable SyncTeX output for editor integration. |

### `[engines]`

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `default` | string | `"pdflatex"` | Engine used when no markers are detected, or when the markers of several engines conflict. |
| `modern_default` | string | `"lualatex"` | Engine used when only ambiguous modern-engine markers are found. |
| `strict_detection` | boolean | `false` | When `true`, ambiguous markers cause an error instead of falling back to `modern_default`. |

Valid engine values: `pdflatex`, `lualatex`, `xelatex`, `latex`.

### `[routing]`

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `source_suffix` | string | `"-tex"` | Suffix identifying source directories (e.g., `lectures-tex/`). |
| `output_suffix` | string | `"-pdfs"` | Suffix for the corresponding output directories (e.g., `lectures-pdfs/`). |
| `preserve_relative` | boolean | `true` | Preserve relative path structure from source to output. |
| `collapse_entrypoint_names` | boolean | `false` | Collapse entrypoint filenames into parent directory names. |
| `entrypoint_names` | array of strings | `["main", "index"]` | Names of entrypoint files, without the extension. The key serves two functions: `collapse_entrypoint_names` [collapses the routes](routing.md#entrypoint-collapse) of these files, and [`batch`](cli-reference.md#batch) builds these files even when they lack a document class or `\begin{document}`. |
| `default_filename_suffix` | string | `""` | Suffix template appended to non-variant outputs before `.pdf`. See [Filename Suffix Templates](#filename-suffix-templates). |
| `variant_filename_suffix` | string | `_{variant}` | Default suffix template appended to variant outputs before `.pdf`. See [Filename Suffix Templates](#filename-suffix-templates). |
| `artifact_dirs` | array of strings | `[]` | Workspace-relative glob patterns naming the directories that hold one artifact each; the nearest matching ancestor of a source supplies `{artifact}` in output paths. |

### Filename Suffix Templates

A filename suffix is a template. Its filled text is appended to the name of the source file without its extension, and the result names the output, ahead of `.pdf`. Such a template can be set in three keys: `[routing].default_filename_suffix`, `[routing].variant_filename_suffix` and `variants.<name>.filename_suffix`. The template may hold literal text, the escaped braces `{{` and `}}`, and two replacement fields:

- `{stem}`: the name of the source file without its extension.
- `{variant}`: the name of the variant, empty in a build without a variant.

Each field may carry a format specification of a Python string, such as `{variant:>8}` or `{stem:.3}`, but no conversion: `!r` and `!a` would put quote characters into the name of the output, and `!s` changes no string. With a template outside this form, the command stops with exit code `2` and the diagnostic `invalid-template`, which names the key and the template. The form excludes an index or an attribute (`{stem[0]}`, `{variant.upper}`), a conversion (`{stem!r}`, `{variant!s}`), a positional field (`{}`, `{0}`), an unknown placeholder (`{author}`), a brace inside a format specification (`{stem:{variant}}`), and a format specification rejected by a string (`{stem:d}`). The fields are read from the template, so the verdict does not depend on the name of a source or of a variant.

### `[placeholders]`

User-defined values substituted for `{name}` in the output path of a magic comment and in route targets. A name must match the pattern `^[A-Za-z_][A-Za-z0-9_-]*$` and must not shadow a built-in placeholder (`stem`, `artifact`, `variant`). Layers merge by key. See [Placeholders in Output Paths](routing.md#placeholders-in-output-paths).

```toml
[placeholders]
author = "Doe"
```

### `[routes]`

Explicit routing rules mapping source file patterns to output destinations.

```toml
[routes]
"lectures-tex/**" = "lectures-pdfs/"
"thesis/main.tex" = "~/Documents/thesis-builds/"
```

Patterns must be written in glob syntax. Targets that end in `/` or have no file extension are treated as directories; the source basename is preserved. Targets with a file extension are treated as explicit file paths.

### `[variants]`

Named build variants. A variant can be defined in one of two forms:

```toml
[variants]
review = "\\def\\ShowReviewMarkup{}"

[variants.handout]
payload = "\\def\\HandoutMode{}"
engine = "lualatex"
output = "../review-pdfs/"
filename_suffix = "_handout"
```

- **String form**: the value is a TeX preamble payload injected via `latexmk -usepretex`.
- **Table form**: supports:
  - `payload`: TeX preamble payload
  - `engine`: variant-specific engine override
  - `output`: variant-specific output directory or explicit output file, resolved relative to the source file directory
  - `filename_suffix`: variant-specific [filename suffix template](#filename-suffix-templates), overriding `[routing].variant_filename_suffix`

Variant names must match the pattern `^[a-zA-Z][a-zA-Z0-9_-]*$`, which makes them safe for use in filenames.

### `[[tex.dependencies]]`

A reproducible TeX dependency closure can be declared at the workspace root under schema version 2. For each dependency, the five keys of the table below must be declared: a name, a repository, an exact Git commit, a registered builder and the public package entry points. Every declared entry point is resolved from the installed tree.

```toml
_schema = "ktisma:configuration@2"

[[tex.dependencies]]
name = "scholia"
repository = "https://github.com/esther-poniatowski/scholia.git"
commit = "0123456789abcdef0123456789abcdef01234567"
builder = "l3build"
provides = ["scholia.sty"]
```

| Key | Constraint |
| --- | --- |
| `name` | Unique lowercase identifier |
| `repository` | Nonempty Git repository location |
| `commit` | Full 40-character Git commit hash |
| `builder` | Identifier registered by the installed Ktisma adapters |
| `provides` | One or more unique package entry points resolved through the managed TeX tree |

The adapter `l3build` is registered in Ktisma. This adapter invokes the package's ordinary `l3build install --texmfhome <package-tree>` target. Package-specific target names and source-tree paths do not enter the dependency record.

TeX files and companion resources can be exposed by a dependency as package entry points. Each exposed entry point has a qualified identifier of the form `<dependency-name>:<entrypoint>`. Only the identifiers declared in the record can be resolved with the command `ktisma tex resolve`. Before the resolution, the file of every declared entry point is checked to belong to its own dependency.

The table `[[tex.dependencies]]` may be declared only in the workspace-root file. The closure cannot be replaced or extended by an overlay. The files between the workspace root and the current folder are also checked by each `ktisma tex` command and by the command `ktisma doctor`. When a file among them declares the table, the command exits with code `2` and the diagnostic `tex-dependencies-not-root`, as a build of a source in that folder does. The command `ktisma doctor` still runs its other checks and prints its status table. The message names two remedies. The setting `root = true` in that file makes its folder a workspace of its own. The option `--root` with that folder makes the folder the root of one command. Run `ktisma tex install` after changing the record. In a normal build, the selected snapshot is verified without network access, and the absolute path of its folder `texmf` is passed to TeX as `TEXMFHOME`. The state folder, `.ktisma/` by default, is machine-local and should be ignored by version control.

After a change of snapshot, every step of the next build is run again. latexmk records each TeX input by its absolute path. The former snapshot stays on disk, so latexmk alone finds the recorded inputs unchanged and keeps the former output. Therefore, the TeX environment of each successful build is recorded in the file `.ktisma.meta.json` of its build directory. The recorded value is the record digest, which names the selected snapshot, or `system` without TeX dependencies. An update of the system TeX installation leaves the value `system` unchanged. At the next build, the recorded environment is compared with the current one. When the two differ, or when no build recorded one, the option `-g` is passed to latexmk, and the reason is reported in the diagnostic `full-run`. The declaration of a first entry of `[[tex.dependencies]]`, or the removal of the last one, also changes the environment. When the build directory lacks the latexmk database `<stem>.fdb_latexmk`, the option `-g` is not passed, since latexmk then runs every step anyway. In a watch session, the environment is checked once, at the start, so a snapshot selected during the session takes effect when the following session starts.

## Configuration Precedence

Highest priority first:

1. **CLI flags** (`--engine`, `--output`, `--output-dir`, `--cleanup`)
2. **Per-file magic comments** (`% !TeX program = ...`, `% !ktisma output = ...`)
3. **Overlays** in the folders between the source directory and the workspace root, at the places or at the named place of their folders
4. **Workspace-root file** (see [Configuration Files and Their Places](#configuration-files-and-their-places))
5. **Built-in defaults**

### Concern-Specific Precedence

| Concern | Precedence (highest first) |
| --- | --- |
| Engine | `--engine` > variant `engine` > `% !TeX program` / marker detection > `[engines].default` |
| Routing | `--output` > `--output-dir` > variant `output` > `% !ktisma output` > custom route resolvers > `[routes]` > `[routing]` suffix convention > fallback beside source |
| Cleanup | CLI > nearest config > workspace config > built-in default |
| Variants | CLI explicit variant > config-defined variant map |
| TeX dependencies | Workspace-root declaration only; overlays are rejected |

## Merge Semantics

When multiple config layers are present, they merge with these rules:

- **Nested tables** (e.g., `[build]`, `[engines]`) merge by key. A key in a higher-precedence layer overrides the same key from a lower layer, but other keys in the table are preserved.
- **Scalars** replace lower-precedence values entirely.
- **Arrays** replace lower-precedence values entirely (no concatenation).
- **`[routes]`** merges by exact pattern key. If the same glob pattern appears in multiple layers, the higher-precedence layer wins for that pattern.
- **`[variants]`** merges by exact variant name. When two layers define the same variant as a table, the two tables merge by key; otherwise, the definition of the higher-precedence layer replaces the other.
- **`_schema`** in the workspace-root file governs the resolved workspace. The file of a folder below the workspace root may omit the key; a declared value must be supported but cannot change the schema of the workspace.

### Example

Workspace-root `ktisma.toml`:

```toml
_schema = "ktisma:configuration@1"

[engines]
default = "pdflatex"
modern_default = "lualatex"

[routes]
"lectures-tex/**" = "lectures-pdfs/"
"drafts/*.tex" = "output/"
```

Subdirectory `ktisma.toml`:

```toml
[engines]
default = "xelatex"

[routes]
"drafts/*.tex" = "final/"
```

Merged result:

```toml
[engines]
default = "xelatex"          # overridden by subdirectory
modern_default = "lualatex"   # preserved from workspace

[routes]
"lectures-tex/**" = "lectures-pdfs/"   # preserved from workspace
"drafts/*.tex" = "final/"              # overridden by subdirectory
```

## Path Resolution

The anchor of a relative path is fixed by the place where the path is written:

| Source | Anchor |
| --- | --- |
| Command-line paths (the source, `--root`, `--config`, `--config-for`, `--output`, `--output-dir`) | Current working directory |
| Magic comments (`% !ktisma output = ...`) | Source file directory |
| Route targets in `[routes]`, in the root file or in an overlay | Workspace root |
| Route patterns in `[routes]` and `[routing].artifact_dirs` | Workspace root |
| Variant `output` values | Source file directory |

A path written in a configuration file is read from the workspace root, whichever file declares it. Therefore, the root file can move between the places of the root without an edit. An overlay follows the same rule for two reasons. First, the patterns of `[routes]` already match the source path relative to the root, so a target relative to the root reads in the same frame as its pattern. Second, one reading for every configuration file spares the reader a check of the folder that holds the file.

The variant `output` is the one exception. It applies to every source covered by the layer, and it admits no placeholder. A relative `output` therefore resolves against the source file directory, so that one declaration places each output beside its own source, as `../pdfs/` does.

Processing steps:

1. `~` is expanded to the user's home directory.
2. Relative paths are resolved against their anchor.
3. All paths are normalized to absolute `Path` objects at the application boundary.

## Workspace Root Resolution

The workspace root determines where the configuration files are looked up and anchors workspace-relative paths. It is resolved by [Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md), from the first of these sources that gives a root:

1. `--root` (`-r`) command-line option, relative to the current folder
2. `KTISMA_ROOT` environment variable, when set and not empty
3. Nearest folder, from the starting folder upward, whose configuration file sets `root = true`. Without such a folder, the outermost folder on that path that holds a configuration file at one of its places or at its named place (see [Configuration Files and Their Places](#configuration-files-and-their-places))
4. Current working directory

Without the key `root`, the *outermost* ancestor is taken at step 3, not the nearest one. One configuration file per folder is stacked: the file at the workspace root holds the configuration of the whole workspace, and each file below it overlays the configuration of its own folder (see [Configuration Precedence](#configuration-precedence)). The workspace root is never inferred from `.git` or other unrelated files.

When the key `root` is set to `true` in a file, the folder configured by the file becomes a boundary folder: the root of a workspace of its own. The search of step 3 stops at the nearest boundary folder, and no file `ktisma.toml` above that folder is read. To separate a repository from the larger workspace that contains it, such as a submodule from its vault, set the key in the configuration file of the repository. The configuration, the TeX dependencies and the state folder of the repository then stay apart from those of the larger workspace. The value `false` has the effect of a missing key.

The option `--root` and the variable `KTISMA_ROOT` still take precedence over the search. When the given root lies above a boundary folder, the command stops with exit code `2` and the diagnostic `crossed-boundary`. The check applies when the source of the command, or the current folder for a command that names no source, lies in that boundary folder. The message names the boundary folder to give as the root instead. Within the command `ktisma batch`, when the boundary folder lies below the folder given to the command, the source concerned fails alone: the batch reports the diagnostic for that source and returns exit code `1`. When the folder given to the command itself lies in the boundary folder, the whole command stops with exit code `2`.

The search of step 3 starts at the folder of the source when the command names one (`build`, `inspect`, `clean`, `variants`, and the folder of each source of `batch`), at the build directory when `clean` names one, and at the current folder otherwise (`doctor`, `init`, `tex`). A build of a source given by its full path thus finds the workspace of that source from any current folder, as in pytest, where the root is determined from the paths given on the command line. The folder of the source changes step 3 only. A relative `--root` and a relative `KTISMA_ROOT` are read from the current folder. When the search from the source finds no configuration file, step 4 makes the current folder the root.

The option `--config` (`-c`) takes no part in the search of step 3. Without `--root` or `KTISMA_ROOT`, the root is still the folder selected by step 3, or by step 4 when step 3 finds none, and the named file replaces the file of that folder. The search reads the key `root` only at the places of each folder, so the key of the named file takes effect only when that file lies at one of those places.

By contrast, the named place of `--config-for DIR FILE` takes part in the search of step 3. The search counts `DIR` as a folder that holds a configuration file, and the key `root` of the named file makes `DIR` a boundary folder.

## Magic Comments

Magic comments are `%`-prefixed directives in the source file, recognized before `\begin{document}`:

```latex
% !TeX program = lualatex
% !ktisma output = ../output/
```

| Comment | Effect |
| --- | --- |
| `% !TeX program = <engine>` | Override engine selection |
| `% !ktisma output = <path>` | Override output destination |

Paths in magic comments resolve relative to the source file's directory.

## Schema Versioning

The format of a configuration file is named by its first key, `_schema`:

- The value must be `ktisma:configuration@1` or `ktisma:configuration@2`; the whole string is compared with these identifiers.
- The workspace-root file of a workspace must declare the key. A file below it may omit the key, and a declared value must be one of the identifiers. A workspace root without a file takes `ktisma:configuration@1`.
- When the value is unsupported, or missing from the workspace-root file, the command stops with exit code 2 and a message that names the expected value. The former key `schema_version` is rejected, and the message gives the value to write: `schema_version = 2` becomes `_schema = "ktisma:configuration@2"`.
- The table `[[tex.dependencies]]` is added by version 2.
- Keys introduced in a later schema version are errors under an earlier version.
- Through explicit versioning, a configuration file can opt into new features, and an installation that does not support its version rejects the file with a message.

## Validation

Validation happens when config is loaded, not when values are accessed:

- Unknown keys for the declared schema version are errors.
- Type mismatches are errors.
- Invalid enum values (e.g., `cleanup = "maybe"`) are errors.
- Route targets that normalize outside the intended filesystem root are allowed when explicit; they are not silently rewritten.
