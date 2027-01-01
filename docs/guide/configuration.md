# Configuration Reference

The configuration of Ktisma has a single format: TOML, in one file per folder.

## Configuration Files and Their Places

Ktisma stacks one configuration file per folder. The file at each of the three places of a folder is named `ktisma.toml`, without a leading dot. A file named `.ktisma.toml` is not read: the former name is retired without a fallback.

Ktisma distinguishes two kinds of file by their folder:

- **The workspace-root file** holds the configuration of the whole workspace. The workspace-root file lies at one of the places of the workspace root or at its named place, unless the option `--config` names another file.
- **An overlay** holds the configuration of its own folder and of the folders below it. Each folder below the workspace root, down to the source directory included, may hold one overlay.

[Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md) searches each folder for its file at three [places](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md#the-places-of-a-folder):

1. `ktisma.toml` in the folder;
2. `ktisma.toml` in the subfolder `.config/` of the folder;
3. `ktisma.toml` in the subfolder `config/` of the folder.

Ktisma does not read the table `[tool.ktisma]` of `pyproject.toml`. A folder may hold one file among its places and its named place. When a folder holds more, the command stops with an error that names each file. Hodegos looks for `config/ktisma.toml` only, so the files of other tools in `config/`, such as `config/black.toml`, raise no error.

The files at the places of a folder configure that folder without an option. A file kept elsewhere, such as in `config/tools/`, configures a folder only when an option names it. Such a file is named, relative to the current folder, by one of two options:

- The option `--config` names the workspace-root file. The named file replaces the files at the places of the root, so two files at those places raise no error. With this option, each overlay is read only at the places of its own folder.
- The option `--config-for DIR FILE` gives the folder `DIR` a *named place*: the file `FILE`, beside the three places of the folder. The option may be repeated for several folders. The named place configures `DIR` in the same way as a file at one of its places: the file is the workspace-root file when `DIR` is the workspace root, and an overlay otherwise.

Both commands below are run from a workspace folder whose configuration file lies in `config/tools/`. The first command names that file for the root selected by the search. The second command gives the folder `.` the named place `config/tools/ktisma.toml`:

```sh
ktisma build lectures-tex/week1.tex --config config/tools/ktisma.toml
ktisma build lectures-tex/week1.tex --config-for . config/tools/ktisma.toml
```

When `lectures-tex/` holds an overlay and no folder from `.` upward holds a file at its places, the two commands select different roots. The first command takes `lectures-tex/` as the root, and the named file replaces the overlay of that folder. The second command takes `.` as the root, with the named file as the workspace-root file and the file of `lectures-tex/` as its overlay.

The command stops with exit code `2` and one of three diagnostics:

- `missing-config`: a file named by either option does not exist;
- `competing-places`: a folder holds a file at one of its three places beside its named place;
- `invalid-request`: the options are invalid:
  - both options are given;
  - the option `--config-for` names one folder twice;
  - one file configures two of the folders read by the command;
  - the named place of a folder is already one of its three places;
  - the named place lacks the extension `.toml`, or is named `pyproject.toml`.

Ktisma reads only the named places of the folders between the workspace root and the source directory. The file of any other named place must still exist.

The state folder holds the TeX snapshots of `ktisma tex install`, the pointer `tex-current` that selects one of them, and the lock of a running installation. It lies in `.ktisma/` below the workspace root, unless the key `state_dir` of the workspace-root file names another folder (see [State Folder](#state-folder)). It holds no configuration file.

## File Format

TOML is the only supported format. Ktisma parses configuration with `tomllib` from the Python 3.12+ standard library. No INI, YAML, shell fragments, or custom parsers are supported.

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
| `root` | boolean | `false` | Set to `true`, makes the folder of the file a boundary folder, the root of a workspace of its own. See [Workspace Root Resolution](#workspace-root-resolution). |
| `state_dir` | string | `".ktisma"` | State folder of the workspace, relative to the workspace root. Accepted in the workspace-root file only. See [State Folder](#state-folder). |

### State Folder

The key `state_dir` places the state folder of the workspace, as a path relative to the workspace root. The path must name a folder strictly below the root: an absolute path, a path holding `..`, and an empty path or `.` stop the command with exit code `2` and the diagnostic `invalid-state-dir`. Both formats, `ktisma:configuration@1` and `ktisma:configuration@2`, accept the key, and a file without it keeps the folder `.ktisma/`.

Only the workspace-root file may set the key, since one state folder serves the whole workspace and the command `ktisma tex install` uses the configuration of the root alone. An overlay or a command-line layer that sets `state_dir` stops the command with exit code `2` and the diagnostic `state-dir-not-root`, which names the file.

A change of `state_dir` neither reads nor deletes the former folder. To keep the installed snapshots, move the former folder to the new place, for instance with `mv .ktisma .cache/ktisma`: a snapshot holds no absolute path, so it is valid at its new place. Without the move, `ktisma tex check` reports the snapshot as stale, and `ktisma tex install` installs it again in the new folder; the former folder can then be deleted by hand. `ktisma clean` removes no folder inside the state folder, at its configured place or at `.ktisma/`.

### `[build]`

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `out_dir_name` | string | `".ktisma_build"` | Name of the build directory created inside the source directory. |
| `cleanup` | string | `"on_output_success"` | Cleanup policy. One of: `never`, `on_success`, `on_output_success`, `always`. |
| `synctex` | boolean | `true` | Enable SyncTeX output for editor integration. |

### `[engines]`

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `default` | string | `"pdflatex"` | Default engine when no markers are detected. |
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

A filename suffix is a template that Ktisma fills before it appends the suffix to the name of an output, ahead of `.pdf`. Three keys hold one: `[routing].default_filename_suffix`, `[routing].variant_filename_suffix` and `variants.<name>.filename_suffix`. The template holds literal text, the escaped braces `{{` and `}}`, and two replacement fields:

- `{stem}`: the name of the source file without its extension.
- `{variant}`: the name of the variant, empty in a build without a variant.

Each field may carry a format specification of a Python string, such as `{variant:>8}` or `{stem:.3}`, but no conversion: `!r` and `!a` would put quote characters into the name of the output, and `!s` changes no string. A template outside this form stops the command with exit code `2` and the diagnostic `invalid-template`, which names the key and the template. The form excludes an index or an attribute (`{stem[0]}`, `{variant.upper}`), a conversion (`{stem!r}`, `{variant!s}`), a positional field (`{}`, `{0}`), an unknown placeholder (`{author}`), a brace inside a format specification (`{stem:{variant}}`), and a format specification that a string rejects (`{stem:d}`). Ktisma reads the fields from the template, so the verdict does not depend on the name of a source or of a variant.

### `[placeholders]`

User-defined values substituted for `{name}` in the output path of a magic comment and in route targets. A name is an identifier and may not shadow a built-in placeholder (`stem`, `artifact`, `variant`). Layers merge by key. See [Placeholders in Output Paths](routing.md#placeholders-in-output-paths).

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

Patterns use glob syntax. Targets ending in `/` are treated as directories; the source basename is preserved. Targets with a file extension are treated as explicit file paths.

### `[variants]`

Named build variants. Variants support two forms:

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

Variant names must match the pattern `^[a-zA-Z][a-zA-Z0-9_-]*$` and be safe for use in filenames.

### `[[tex.dependencies]]`

Schema version 2 lets the workspace root declare a reproducible TeX dependency closure. Each dependency declares an exact Git commit, a registered builder and public package entry points. Ktisma resolves every declared entry point from the installed tree.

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

Ktisma registers the `l3build` adapter. This adapter invokes the package's ordinary `l3build install --texmfhome <package-tree>` target. Package-specific target names and source-tree paths do not enter the dependency record.

A dependency can expose TeX files and companion resources as package entry points. Each exposed entry point has a qualified identifier of the form `<dependency-name>:<entrypoint>`. `ktisma tex
resolve` accepts only identifiers declared by the record. Then, the command verifies that the named dependency owns the resolved file.

Only the workspace-root file may declare this table. Directory overlays and command-line configuration layers cannot replace or extend the closure. A `ktisma tex` command and the command `ktisma doctor` also check the files between the workspace root and the current folder. When a file among them declares the table, the command exits with code `2` and the diagnostic `tex-dependencies-not-root`, as a build of a source in that folder does. The command `ktisma doctor` still runs its other checks and prints its status table. The message names two remedies. The setting `root = true` in that file makes its folder a workspace of its own. The option `--root` with that folder makes the folder the root of one command. Run `ktisma tex install` after changing the record. Normal builds verify the selected snapshot without network access and pass its absolute path to TeX as `TEXMFHOME`. The state folder, `.ktisma/` by default, is machine-local and should be ignored by version control.

A change of snapshot reruns every step of the next build. latexmk records each TeX input by its absolute path. The former snapshot stays on disk, so latexmk alone finds the recorded inputs unchanged and keeps the former output. Therefore, each successful build records its TeX environment in the file `.ktisma.meta.json` of its build directory: the record digest, which names the selected snapshot, or the value `system` without TeX dependencies. An update of the system TeX installation leaves the value `system` unchanged. The next build compares the recorded environment with the current one. When the two differ, or when no build recorded one, the build passes the option `-g` to latexmk. The diagnostic `full-run` reports the reason. The declaration of a first entry of `[[tex.dependencies]]`, or the removal of the last one, also changes the environment. A build directory without the latexmk database `<stem>.fdb_latexmk` receives no option `-g`, since latexmk then runs every step anyway. A watch session checks the environment once, at its start, so a snapshot selected during the session takes effect when the following session starts.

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
- **`[variants]`** merges by exact variant name, same as routes.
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

The variant `output` is the one exception. It is a template applied to every source that the layer covers, and no placeholder names the folder of the source. A relative `output` therefore resolves against the source file directory, so that one declaration places each output beside its own source, as `../pdfs/` does.

Processing steps:

1. `~` is expanded to the user's home directory.
2. Relative paths are resolved against their anchor.
3. All paths are normalized to absolute `Path` objects at the application boundary.

## Workspace Root Resolution

The workspace root determines where ktisma searches for its configuration files and anchors workspace-relative paths. [Hodegos](https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md) takes the workspace root from the first source that answers:

1. `--root` (`-r`) command-line option, relative to the current folder
2. `KTISMA_ROOT` environment variable, when set and not empty
3. Nearest ancestor folder whose configuration file sets `root = true`. Without such a folder, the outermost ancestor folder that holds a configuration file at one of its places or at its named place (see [Configuration Files and Their Places](#configuration-files-and-their-places))
4. Current working directory

Without the key `root`, step 3 takes the *outermost* ancestor, not the nearest one. Ktisma stacks one configuration file per folder: the file at the workspace root holds the configuration of the whole workspace, and each file below it overlays the configuration of its own folder (see [Configuration Precedence](#configuration-precedence)). The workspace root is never inferred from `.git` or other unrelated files.

The key `root`, set to `true`, makes the folder of its file a boundary folder: the root of a workspace of its own. The search of step 3 stops at the nearest boundary folder. Ktisma reads no file `ktisma.toml` above that folder. A repository inside a larger workspace, such as a submodule of a vault, sets the key in its own file. Its configuration, its TeX dependencies and its state folder then stay apart from those of the larger workspace. The value `false` has the effect of a missing key.

The option `--root` and the variable `KTISMA_ROOT` still take precedence over the search. A root given above a boundary folder stops the command with exit code `2` and the diagnostic `crossed-boundary`. The check applies when the source of the command, or the current folder for a command that names no source, lies in that boundary folder. The message names the boundary folder to give as the root instead. Within the command `ktisma batch`, the source concerned fails alone: the batch reports the diagnostic for that source and returns exit code `1`.

The search of step 3 starts at the folder of the source when the command names one (`build`, `inspect`, `clean`, `variants`, and the folder of each source of `batch`), and at the current folder otherwise (`doctor`, `init`, `tex`). A build of a source given by its full path thus finds the workspace of that source from any current folder, as pytest determines its root from the paths given on its command line. The folder of the source changes step 3 only. Ktisma reads a relative `--root` and a relative `KTISMA_ROOT` from the current folder. When the search from the source finds no configuration file, step 4 makes the current folder the root.

The option `--config` (`-c`) takes no part in the search of step 3. Without `--root` or `KTISMA_ROOT`, the root is still the folder that step 3 selects, and the named file replaces the file of that folder. The search reads the key `root` only at the places of each folder, so the key of the named file takes effect only when that file lies at one of those places.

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

The first key of a configuration file is `_schema`, which names the format of the file:

- The value is `ktisma:configuration@1` or `ktisma:configuration@2`; the reader compares the whole string with these identifiers.
- The workspace-root file of a workspace must declare the key. A file below it may omit the key, and a declared value must be one of the identifiers. A workspace root without a file takes `ktisma:configuration@1`.
- A missing or unsupported value stops the command with exit code 2 and a message that names the expected value. The former key `schema_version` is rejected, and the message gives the value to write: `schema_version = 2` becomes `_schema = "ktisma:configuration@2"`.
- Version 2 adds `[[tex.dependencies]]`.
- Keys introduced in a later schema version are errors under an earlier version.
- Explicit versioning allows config files to opt into new features without breaking older ktisma installations.

## Validation

Validation happens when config is loaded, not when values are accessed:

- Unknown keys for the declared schema version are errors.
- Type mismatches are errors.
- Invalid enum values (e.g., `cleanup = "maybe"`) are errors.
- Route targets that normalize outside the intended filesystem root are allowed when explicit; ktisma does not silently rewrite them.
