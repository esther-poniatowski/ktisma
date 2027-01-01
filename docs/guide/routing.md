# Routing

The destination of the compiled PDF after a successful build is determined by routing. For every successful build, a destination is guaranteed by a multi-step resolution chain, whose final step always succeeds.

## Resolution Chain

Routing precedence, highest first:

1. **CLI exact output override** (`--output`)
2. **CLI output directory override** (`--output-dir`)
3. **Variant output override** (`variants.<name>.output`)
4. **Magic-comment output override** (`% !ktisma output = ...`)
5. **Custom route resolvers**
6. **Explicit config route rules** (`[routes]`)
7. **Suffix convention** (`-tex/` to `-pdfs/`)
8. **Safe fallback** (beside the source file)

The first step that produces a match is used. Step 8 always resolves, so no PDF can be stranded by a routing mismatch.

## CLI Overrides

To choose the exact PDF path, use the option `--output`:

```bash
ktisma build paper.tex --output ~/Desktop/review-copy.pdf
```

To override the directory while preserving ktisma's filename logic, use the option `--output-dir`:

```bash
ktisma build paper.tex --output-dir ~/Desktop/
```

`--output` takes absolute precedence. `--output-dir` is consulted only when `--output` is not set. Both paths resolve relative to the current working directory.

## Magic Comment Override

```latex
% !ktisma output = ../output/
```

The path resolves relative to the source file's directory. When the path ends with `/` or has no file extension, it designates a directory, and the source basename is preserved.

## Placeholders in Output Paths

The output path of a magic comment and the target of a `[routes]` rule can contain `{name}` placeholders, so that the published filename can differ from the source filename without repeating names derivable by ktisma:

| Placeholder | Value |
| --- | --- |
| `{stem}` | the source filename without its extension |
| `{artifact}` | the name of the nearest ancestor directory of the source whose workspace-relative path matches a pattern of `[routing].artifact_dirs` |
| any key of `[placeholders]` | the string declared there, for example `{author}` |

```toml
[routing]
artifact_dirs = ["artifacts/*"]

[placeholders]
author = "Doe"
```

```latex
% !ktisma output = ../poster-pdfs/{author}_{artifact}.pdf
```

With this configuration, and this comment in `artifacts/topic_poster_ccn2026/poster-tex/poster.tex`, the PDF is written to `artifacts/topic_poster_ccn2026/poster-pdfs/Doe_topic_poster_ccn2026.pdf`.

An artifact pattern is matched against the whole workspace-relative path of an ancestor, one path component at a time, so `artifacts/*` names the directories directly under `artifacts/` and never a directory nested inside one of them. When a placeholder cannot be resolved, the build stops with an `unresolved-placeholder` error, so no file will be written under a name that contains the literal `{name}`.

## Explicit Route Rules

Route rules are defined in the `[routes]` section of `ktisma.toml`:

```toml
[routes]
"lectures-tex/**" = "lectures-pdfs/"
"drafts/*.tex" = "output/"
"thesis/main.tex" = "~/Documents/thesis-builds/"
```

Patterns are written in glob syntax and matched against the path of the source file relative to the workspace root. A `*` also matches `/`, so `drafts/*.tex` also matches `drafts/sub/b.tex`.

### Specificity Scoring

When multiple route rules match the same source file, one rule is chosen by specificity scoring:

1. **Exact file matches** beat glob matches.
2. **More literal path segments** beat fewer.
3. **Fewer wildcard segments** beat more.
4. If remaining candidates resolve to the **same destination**, the ambiguity is harmless and no diagnostic is emitted.
5. Otherwise, a **warning diagnostic** is emitted and the first matching rule in declaration order is used.

### Route Target Resolution

- Targets that end in `/`, or that have no file extension, are treated as directories: the source basename (with `.pdf` extension) is placed inside, below the subdirectories matched by the wildcard part of the pattern.
- Other targets are treated as explicit file paths.
- `~` is expanded before resolution.
- Relative targets resolve against the workspace root, in an overlay as in the workspace-root file (see [Path Resolution](configuration.md#path-resolution)).

## Suffix Convention

Under the default naming convention, `*-tex/` source directories are mapped to sibling `*-pdfs/` output directories:

| Source | Output |
| --- | --- |
| `slides-tex/week1.tex` | `slides-pdfs/week1.pdf` |
| `slides-tex/deck/main.tex` | `slides-pdfs/deck/main.pdf` |

This convention applies when:

- The source directory name ends with the configured `source_suffix` (default: `-tex`)
- No explicit route rule or override matched

By default, both the source basename and the relative path beneath the source directory are preserved by the suffix convention. Missing `*-pdfs/` siblings are created automatically when the output is materialized.

If multiple nested directories match the configured `source_suffix`, the nearest match is used, and the ignored outer matches are described in a warning diagnostic.

### Configuring the Convention

```toml
[routing]
source_suffix = "-tex"        # Suffix identifying source directories
output_suffix = "-pdfs"       # Suffix for output directories
preserve_relative = true       # Preserve relative path structure
default_filename_suffix = ""   # Applied to non-variant outputs
variant_filename_suffix = "_{variant}"
```

### Entrypoint Collapse

By default, the source basename is always preserved. To collapse entrypoint filenames into the parent directory name instead, enable the key `collapse_entrypoint_names`:

```toml
[routing]
collapse_entrypoint_names = true
entrypoint_names = ["main", "index"]
```

With this configuration:

| Source | Output |
| --- | --- |
| `slides-tex/deck/main.tex` | `slides-pdfs/deck.pdf` |
| `slides-tex/deck/appendix.tex` | `slides-pdfs/deck/appendix.pdf` |

Collapse applies only under the suffix convention, to files in a subdirectory of the source directory whose stem matches one of the `entrypoint_names`. For other files, the full relative path is preserved.

A file is also selected for [`ktisma batch`](cli-reference.md#batch) when its stem is listed in the key `entrypoint_names`, whether or not `collapse_entrypoint_names` is enabled. Therefore, when the collapse is enabled, the route of each such file that bears a name added for `batch` is also collapsed.

## Safe Fallback

If no explicit rule or convention applies:

- The PDF is materialized **next to the source file** (same directory, `.pdf` extension).
- A diagnostic is emitted explaining that fallback routing was used.
- If the source lies outside the workspace root, an additional warning is emitted, explaining that workspace-relative routes and suffix conventions were skipped.
- The build remains successful — fallback does not change the exit code.

Therefore, the only successful PDF cannot be lost because of a gap in the routing configuration.

## Variant Output Naming

Both the filename and the destination can be customized for a variant build. By default, the configured `variant_filename_suffix` [template](configuration.md#filename-suffix-templates) is added to the filename, before the extension:

| Base | Variant | Output |
| --- | --- | --- |
| `exercises.tex` | `review` | `exercises_review.pdf` |
| `exercises.tex` | `handout` | `exercises_handout.pdf` |

To override the filename or the destination of one variant, set the keys of its table `[variants.<name>]`:

```toml
[routing]
default_filename_suffix = "_draft"
variant_filename_suffix = "_{variant}"

[variants.review]
payload = "\\def\\ShowReviewMarkup{}"
filename_suffix = ""
output = "../review-pdfs/"
```

- The non-variant filename is changed by the key `default_filename_suffix`.
- The default variant filename pattern is changed by the key `variant_filename_suffix`.
- The pattern for one variant is overridden by the key `variants.<name>.filename_suffix`.
- The routed output directory or file for one variant is overridden by the key `variants.<name>.output`.

## Inspecting Routes

To see where a file would be routed without building, use the command `ktisma inspect route`:

```bash
ktisma inspect route slides-tex/week1.tex
```

For machine-readable output, add `--format json`:

```json
{
  "source": "slides-tex/week1.tex",
  "destination": "/path/to/project/slides-pdfs/week1.pdf",
  "matched_rule": "suffix convention (-tex -> -pdfs)",
  "fallback": false,
  "diagnostics": []
}
```

## Custom Route Resolvers

To plug in a resolution strategy without modifying the core routing module, pass a list of callables matching the `RouteResolver` signature to the routing function, as the optional parameter `extra_resolvers`. Custom resolvers are checked after magic-comment overrides but before the built-in config route rules.
