# Engine Detection

The correct LaTeX engine of each source file is selected automatically from magic comments, preamble markers, and configuration defaults.

## Detection Steps

Engine detection follows a strict precedence chain. The engine is given by the first step that produces a definitive result:

1. **Magic comment**: Honor `% !TeX program = <engine>` if present in the source file.
2. **Definitive preamble markers**: Scan the main-file preamble (up to `\begin{document}`) for engine-specific commands.
3. **Ambiguous preamble markers**: If only ambiguous "modern engine required" markers are found, select `[engines].modern_default` (default: `lualatex`) and emit a diagnostic. If `strict_detection = true`, fail with an error instead.
4. **Config default**: If no markers are found, use `[engines].default` (default: `pdflatex`).

### CLI Override

To bypass all detection and use a given engine directly, pass the option `--engine`. This option takes the highest precedence of all.

## Input Boundary

The inputs of engine detection are extracted from the source file by the infrastructure layer:

- **Magic comments**: `% !TeX program = ...` directives
- **Preamble text**: all content before `\begin{document}`

These inputs are packaged into a `SourceInputs` object. This typed object and the resolved configuration are passed to the domain detection function, which never reads files directly.

## Marker Classes

### Definitive XeLaTeX Markers

XeLaTeX is conclusively required by a document that contains one of these markers:

| Pattern | Description |
| --- | --- |
| `\RequireXeTeX` | Explicit XeTeX requirement |
| `ifxetex` | XeTeX conditional |
| XeTeX primitives | Engine-specific primitives |

### Definitive LuaLaTeX Markers

LuaLaTeX is conclusively required by a document that contains one of these markers:

| Pattern | Description |
| --- | --- |
| `\RequireLuaTeX` | Explicit LuaTeX requirement |
| `luacode` | Lua code environment |
| `\directlua` | Direct Lua execution |
| `ifluatex` | LuaTeX conditional |
| `\luaexec` | Lua execution command |

### Ambiguous Modern-Engine Markers

The need for a modern Unicode engine is indicated by these markers, but not the choice between XeLaTeX and LuaLaTeX:

| Pattern | Description |
| --- | --- |
| `fontspec` | Unicode font selection package |
| `polyglossia` | Multilingual support (Unicode engines) |
| `unicode-math` | Unicode math package |

## Ambiguity Handling

When only ambiguous markers are found:

- **Default behavior** (`strict_detection = false`): Select `[engines].modern_default` (defaults to `lualatex`) and emit a warning diagnostic explaining the ambiguity and the evidence found.
- **Strict mode** (`strict_detection = true`): Fail with an error diagnostic. The user must pin the engine via a magic comment or explicit config.

## Engine Normalization

Engine names are normalized to canonical forms:

| Input | Normalized |
| --- | --- |
| `luatex` | `lualatex` |
| `pdftex` | `pdflatex` |
| `xetex` | `xelatex` |
| `pdflatex`, `lualatex`, `xelatex`, `latex` | unchanged |

## Custom Engine Rules

To supplement detection without modifying the core module, pass a list of `EngineRule` objects to the detection function, as the optional parameter `custom_rules`. Each object contains an engine name and a list of `(regex_pattern, description)` marker tuples. Custom rules are checked after magic comments but before the built-in marker scan.

## Limitations

- **Include-following**: The directives `\input` and `\include` are not followed in v1. For a document whose engine-specific setup is written in included files, the engine must be pinned via magic comment or config.
- **Preamble boundary**: Only the text before `\begin{document}` is scanned. Markers appearing after this boundary are not considered.

## Configuration

Relevant configuration keys:

```toml
[engines]
default = "pdflatex"        # Fallback when no markers are detected
modern_default = "lualatex"  # Used for ambiguous modern-engine markers
strict_detection = false     # Fail on ambiguity instead of falling back
```

## Example Scenarios

**Document with `\RequireLuaTeX`**: Detected as `lualatex` (definitive marker, step 2).

**Document using `fontspec` only**: Detected as `lualatex` with an ambiguity warning (step 3, using `modern_default`). With `strict_detection = true`, the detection fails with an error.

**Document with `% !TeX program = xelatex` and `fontspec`**: Detected as `xelatex` (engine given by the magic comment at step 1; preamble markers are not checked).

**Plain document with no markers**: Detected as `pdflatex` (config default, step 4).
