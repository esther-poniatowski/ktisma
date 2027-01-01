# Build Lifecycle

This document covers the full build pipeline, watch mode, cleanup policies, lock semantics, and variant handling.

## Build Pipeline

A `ktisma build` invocation follows these steps in order:

1. **Resolve workspace and source context**: Determine workspace root, source file, and source directory.
2. **Load and merge configuration**: Collect config layers (built-in defaults, workspace config, overlay configs, magic comments, CLI flags) and merge them with deterministic precedence.
3. **Read source inputs**: Extract preamble text and magic comments from the source file.
4. **Resolve variant**: If a variant was requested, validate and resolve it.
5. **Detect engine**: Select the LaTeX engine based on the option `--engine`, the variant, magic comments, preamble markers, and config defaults.
6. **Resolve route**: Determine the output PDF destination from overrides, route rules, suffix conventions, or fallback.
7. **Plan build directory**: Compute the build directory path, expected PDF path, and lock file path.
8. **Verify TeX dependencies**: If managed TeX dependencies are declared, verify the installed ones.
9. **Check prerequisites**: Verify `latexmk` and the selected engine are available.
10. **Acquire lock**: Obtain an exclusive build lock for the build directory.
11. **Compile**: Invoke `latexmk` in the planned build directory.
12. **Materialize output**: Copy the compiled PDF to its final destination (atomic write).
13. **Apply cleanup policy**: Remove the build directory based on the configured policy.
14. **Release lock**: Release the build lock.
15. **Return result**: Return a `BuildResult` with exit code, decisions, produced paths, and diagnostics.

To obtain the plan without any side effect, pass the option `--dry-run`: the pipeline then stops after step 8 and returns the plan.

## Build Directories

### Default Layout

Build directories are created inside the source file's directory:

```text
source-dir/
├── main.tex
└── .ktisma_build/
    ├── main/               # Build directory for main.tex
    │   ├── main.pdf        # Intermediate PDF
    │   ├── main.aux
    │   ├── main.log
    │   └── .ktisma.lock    # Build lock file
    └── main-corrected/     # Variant build directory
        ├── main.pdf
        └── .ktisma.lock
```

The build directory name is `<stem>/` for regular builds and `<stem>-<variant>/` for variant builds. Both are created in a parent directory, whose name is configured via the key `[build].out_dir_name` (default: `.ktisma_build`).

### Expected Artifact Path

The expected PDF is always `<build-dir>/<source-stem>.pdf`, matching `latexmk`'s output naming.

## Lock Semantics

Without locks, intermediate artifacts could be corrupted by concurrent builds of the same source file and variant.

### Lock File

- Path: `<build-dir>/.ktisma.lock`
- Creation: exclusive (`O_CREAT | O_EXCL`) to prevent races
- Contents: JSON with `hostname`, `pid`, `source`, `mode`, `created` (Unix timestamp, in seconds)

### Acquisition

- If the lock file does not exist, create it atomically and write lock metadata.
- If the lock file exists, attempt recovery (see below).
- If recovery fails, raise `LockContention` (exit code 4).

### Stale Lock Recovery

A lock that names its owner is considered stale only when **both** conditions are met:

1. The lock was created on the **same hostname** as the current process.
2. The owning **PID no longer exists**.

If the lock is from a different host, or the PID is still alive, the lock is considered live and the build stops with a lock-contention error. A live lock is never assumed to be stale.

### Special Cases

- **Empty lock file** (crash between creation and write): treated as stale, removed, and acquisition retried.
- **Invalid JSON**: treated as contention (cannot determine owner).
- **Watch mode**: the lock is held for the entire session lifetime.

### Release

To release the lock, its file is removed. To ensure this removal even on exceptions, release is attempted in a `finally` block that covers the compilation and the steps after it.

## Cleanup Policies

After compilation, the build directory is removed or kept according to the cleanup policy.

| Policy | Behavior |
| --- | --- |
| `never` | Never remove the build directory. |
| `on_success` | Remove after successful compilation. |
| `on_output_success` | Remove after successful compilation **and** successful materialization. |
| `always` | Remove after any successful compile, even if output materialization later fails. Compile failures are still preserved. |

### Defaults

| Mode | Default Policy |
| --- | --- |
| One-shot build | `on_output_success` |
| Watch mode | `never` |

### Safety Rules

- After a compile failure, the build directory is **never** removed, regardless of the configured policy. Failed builds are preserved for inspection.
- When cleanup fails after a successful build, a warning is emitted, but the exit code does not change.
- On signal-driven teardown (SIGINT, SIGTERM), cleanup is skipped entirely.

## Watch Mode

Watch mode wraps `latexmk -pvc` in an application-level session.

### Session Lifecycle

1. **Startup**: Resolve config, engine, route, build directory, and variant once. These decisions are fixed for the session.
2. **Lock**: Acquire the build lock and hold it for the entire session.
3. **Launch**: Start `latexmk -pvc` as a subprocess against the planned build directory.
4. **Poll loop**: Monitor the subprocess for rebuild completions by tracking PDF modification times. After each update of the PDF, materialize it to the fixed destination. `latexmk` remains attached to the session's stdout/stderr, so backend failures remain visible and no unread subprocess pipes can deadlock the watcher.
5. **Teardown**: On SIGINT or SIGTERM, terminate the subprocess, release the lock, and exit cleanly.

### Key Properties

- **Fixed decisions**: Config, route, and engine are resolved once. To apply a change to any of them, restart the session.
- **Continuous lock**: The lock is held for the full session, preventing concurrent one-shot builds of the same source and variant.
- **Safe materialization**: When a rebuild cycle is interrupted, the previous successful output is never overwritten by a partial materialization.
- **No cleanup on signal**: The build directory is preserved on teardown for inspection.

### Incompatibilities

- `batch --watch` is explicitly rejected in v1.
- A one-shot build of the same source and variant during a watch session fails with lock contention.
- Config hot-reload is not supported.

## Variants

Variants are named build profiles that inject TeX preamble content before compilation and can also override engine selection, output naming, and routed destination.

### Definition

Variants can be defined in `ktisma.toml`:

```toml
[variants.review]
payload = "\\def\\ShowReviewMarkup{}"
filename_suffix = "_review"
```

A variant can be declared in two forms:

- String form: the value is a TeX preamble payload.
- Table form: the build can be customized by the keys `payload`, `engine`, `output`, and `filename_suffix`.

### Name Validation

Variant names must match `^[a-zA-Z][a-zA-Z0-9_-]*$`. Names that fail validation are rejected with a diagnostic.

### Injection Mechanism

Variant payloads are passed to `latexmk` via `-usepretex` and `-pretex=<payload>` arguments. The payload is passed as subprocess arguments, never through shell interpolation.

### Isolation

Each variant:

- Uses its own build directory: `<source-dir>/.ktisma_build/<stem>-<variant>/`
- Produces its own output filename using the [filename suffix template](configuration.md#filename-suffix-templates) `[routing].variant_filename_suffix` unless overridden
- Can override the routed destination with `variants.<name>.output`
- Shares the same base build pipeline as the non-variant document

### Building Variants

To build a single variant, run:

```bash
ktisma build exercises.tex --variant corrected
```

To build all configured variants, run:

```bash
ktisma variants exercises.tex
```

To build the default output and all configured variants together, run:

```bash
ktisma variants exercises.tex --include-default
```

To provide an explicit payload without a config entry, run:

```bash
ktisma build exercises.tex --variant custom --variant-payload "\\def\\ShowReviewMarkup{}"
```

## Materialization

After successful compilation, the PDF is copied from the build directory to its final destination.

### Atomic Writes

The PDF is first written to a temporary file (`.tmp` suffix), which is then atomically renamed to the final path. If the process is interrupted, the output therefore cannot be corrupted by a partial write.

### Safety Guarantees

- Parent directories are created automatically.
- If the source PDF does not exist after compilation, the build is reported as failed.
- When materialization fails after a successful compile, an error diagnostic is emitted, and the build directory is kept with the intermediate PDF.

## Prerequisite Checking

Before the compilation, a fast check covers two prerequisites:

1. `latexmk` must be on `PATH`.
2. The selected engine must be on `PATH`.

If either is missing, the build fails with exit code 3 (prerequisite failure) and a diagnostic that names the missing prerequisite.

For a comprehensive check, use the command `ktisma doctor`.
