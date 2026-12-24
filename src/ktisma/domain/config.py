"""Configuration of Ktisma: its keys, their validation, and the merge of its layers.

A configuration is a stack of layers: the built-in defaults, the file of the workspace root,
the file of each folder down to the source, and the options of the command line.
`merge_config_layers` merges the layers, `validate_config` reports every invalid key or value, and
`resolve_config` converts the validated table into typed values.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from .context import VariantSpec, is_valid_variant_name
from .diagnostics import Diagnostic, DiagnosticLevel

# Default state folder of Ktisma, relative to the workspace root: it holds the TeX snapshots, their
# staging folder, the pointer `tex-current` and the lock of `ktisma tex install`.
DEFAULT_STATE_DIR = ".ktisma"


class CleanupPolicy(Enum):
    """Condition under which a build directory is removed after a build.

    ``on_success`` requires the compilation to succeed, and ``on_output_success`` also requires the
    PDF to reach its destination. No policy removes the directory of a failed compilation.
    """

    NEVER = "never"
    ON_SUCCESS = "on_success"
    ON_OUTPUT_SUCCESS = "on_output_success"
    ALWAYS = "always"


@dataclass(frozen=True)
class ConfigLayer:
    """One source of configuration values, before the merge."""

    data: dict[str, Any]
    source: Optional[Path]  # Declaring config file path; None for built-in defaults and CLI
    label: str  # human-readable provenance description
    base_dir: Optional[Path] = None  # Directory to anchor relative paths against; set by infra
    # True for the configuration file of the workspace root, which alone may declare TeX
    # dependencies; set by infra.
    is_workspace_root: bool = False


@dataclass(frozen=True)
class BuildConfig:
    """Values of the table ``[build]``: the build directory, its cleanup, and SyncTeX."""

    out_dir_name: str
    cleanup: CleanupPolicy
    synctex: bool


@dataclass(frozen=True)
class EngineConfig:
    """Values of the table ``[engines]``.

    ``default`` applies without a marker in the preamble, and ``modern_default`` when the markers
    fit both XeLaTeX and LuaLaTeX. ``strict_detection`` turns the latter case into an error.
    """

    default: str
    modern_default: str
    strict_detection: bool


@dataclass(frozen=True)
class RoutingConfig:
    """Values of the table ``[routing]``, which derive a destination from the place of a source."""

    source_suffix: str
    output_suffix: str
    preserve_relative: bool
    collapse_entrypoint_names: bool
    entrypoint_names: list[str]
    default_filename_suffix: str
    variant_filename_suffix: str
    # Workspace-relative glob patterns naming the directories that hold one artifact each; the
    # nearest ancestor of a source matching one of them supplies the `{artifact}` placeholder.
    artifact_dirs: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class VariantConfig:
    """One entry of the table ``[variants]``.

    ``payload`` is the TeX code executed before the source. A field left at ``None`` leaves the
    choice to the source and to the tables ``[engines]`` and ``[routing]``.
    """

    payload: str = ""
    engine: Optional[str] = None
    output: Optional[str] = None
    filename_suffix: Optional[str] = None

    def to_spec(self, name: str) -> VariantSpec:
        """Return the variant that a build applies, under the name that the table gives it."""
        return VariantSpec(
            name=name,
            payload=self.payload,
            engine_override=self.engine,
            output_override=self.output,
            filename_suffix=self.filename_suffix,
        )


@dataclass(frozen=True)
class TexDependency:
    """One TeX package that the workspace requires, pinned at a Git commit.

    ``builder`` names the installer of the package, and ``provides`` lists the TeX files that the
    package must supply.
    """

    name: str
    repository: str
    commit: str
    builder: str
    provides: tuple[str, ...]


@dataclass(frozen=True)
class TexConfig:
    dependencies: tuple[TexDependency, ...] = ()


@dataclass(frozen=True)
class ResolvedConfig:
    """Configuration that applies to one source, after the merge and the validation.

    ``routes`` maps the pattern of a source to its destination, and ``provenance`` names the merged
    layers from the lowest precedence to the highest.
    """

    schema_version: int
    build: BuildConfig
    engines: EngineConfig
    routing: RoutingConfig
    routes: dict[str, str] = field(default_factory=dict)
    variants: dict[str, VariantConfig] = field(default_factory=dict)
    provenance: list[str] = field(default_factory=list)
    # User-defined values substituted for `{name}` in output paths, e.g. `owner`.
    placeholders: dict[str, str] = field(default_factory=dict)
    tex: TexConfig = field(default_factory=TexConfig)
    # State folder of the workspace, relative to the workspace root; set by the workspace-root file.
    state_dir: str = DEFAULT_STATE_DIR


def state_folder(workspace_root: Path, config: ResolvedConfig) -> Path:
    """Return the state folder of a workspace: ``state_dir`` anchored at the workspace root."""
    return workspace_root / config.state_dir


# --- Schema validation ---

SCHEMA_COMMON_KEYS: dict[str, set[str]] = {
    "": {
        "_schema",
        "state_dir",
        "build",
        "engines",
        "routing",
        "routes",
        "variants",
        "placeholders",
    },
    "build": {"out_dir_name", "cleanup", "synctex"},
    "engines": {"default", "modern_default", "strict_detection"},
    "routing": {
        "source_suffix",
        "output_suffix",
        "preserve_relative",
        "collapse_entrypoint_names",
        "entrypoint_names",
        "default_filename_suffix",
        "variant_filename_suffix",
        "artifact_dirs",
    },
}

SCHEMA_TOP_LEVEL_KEYS: dict[int, set[str]] = {
    1: set(SCHEMA_COMMON_KEYS[""]),
    2: set(SCHEMA_COMMON_KEYS[""]) | {"tex"},
}

TEX_DEPENDENCY_KEYS: frozenset[str] = frozenset(
    {"name", "repository", "commit", "builder", "provides"}
)
TEX_DEPENDENCY_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
TEX_BUILDER_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
FULL_GIT_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")

# Placeholders that ktisma derives itself; a user-defined placeholder may not shadow them.
BUILTIN_PLACEHOLDERS: frozenset[str] = frozenset({"stem", "artifact", "variant"})
PLACEHOLDER_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

VALID_ENGINES: set[str] = {"pdflatex", "lualatex", "xelatex", "latex"}

# Identifiers accepted in the ``_schema`` key of a configuration file, with their schema versions.
CONFIG_SCHEMAS: dict[str, int] = {
    "ktisma:configuration@1": 1,
    "ktisma:configuration@2": 2,
}
DEFAULT_CONFIG_SCHEMA = "ktisma:configuration@1"
# Key retired by ``_schema``; a file that still holds it receives the value to write.
RETIRED_SCHEMA_KEY = "schema_version"


def check_layer_schemas(file_layers: list[ConfigLayer]) -> tuple[Optional[str], list[Diagnostic]]:
    """Check the ``_schema`` key of every configuration file and select the workspace schema.

    Layers are ordered from the outermost file inward. The outermost file must declare the key,
    and its identifier governs the resolved workspace. The file of a nested folder may omit the
    key; when it declares the key, the value must be supported, but it cannot change the schema of
    the workspace.

    Returns the identifier of the outermost file, or ``None`` when no file declares a usable one,
    together with the error diagnostics.
    """
    diagnostics: list[Diagnostic] = []
    outermost: Optional[str] = None
    for position, layer in enumerate(file_layers):
        identifier, error = _read_layer_schema(layer, required=position == 0)
        if error is not None:
            diagnostics.append(error)
        elif position == 0:
            outermost = identifier
    return outermost, diagnostics


def _read_layer_schema(
    layer: ConfigLayer, *, required: bool
) -> tuple[Optional[str], Optional[Diagnostic]]:
    """Return the identifier declared by ``layer``, or the diagnostic that rejects the file."""
    supported = ", ".join(sorted(CONFIG_SCHEMAS))
    if RETIRED_SCHEMA_KEY in layer.data:
        return None, _schema_error(
            "retired-schema-key",
            f"{layer.label}: the key '{RETIRED_SCHEMA_KEY}' is retired; write "
            f"{_replacement_for(layer.data[RETIRED_SCHEMA_KEY])} as the first key of the file.",
        )
    if "_schema" not in layer.data:
        if not required:
            return None, None
        return None, _schema_error(
            "missing-schema",
            f"{layer.label} does not declare '_schema'; expected one of: {supported}.",
        )
    value = layer.data["_schema"]
    if isinstance(value, str) and value in CONFIG_SCHEMAS:
        return value, None
    return None, _schema_error(
        "unsupported-schema",
        f"{layer.label} declares _schema = {value!r}; expected one of: {supported}.",
    )


def _replacement_for(old_value: object) -> str:
    """Return the ``_schema`` assignment that replaces a former ``schema_version`` value."""
    identifier = f"ktisma:configuration@{old_value}"
    if isinstance(old_value, int) and identifier in CONFIG_SCHEMAS:
        return f'_schema = "{identifier}"'
    return "_schema = one of " + ", ".join(sorted(CONFIG_SCHEMAS))


def _schema_error(code: str, message: str) -> Diagnostic:
    return Diagnostic(
        level=DiagnosticLevel.ERROR,
        component="config",
        code=code,
        message=message,
    )


def validate_config(data: dict[str, Any], schema_version: int = 1) -> list[Diagnostic]:
    """Return one diagnostic per invalid key or value of a merged configuration.

    An empty list means that `resolve_config` accepts the table. An unsupported schema version ends
    the validation, since the known keys depend on it.
    """
    diagnostics: list[Diagnostic] = []

    if schema_version not in SCHEMA_TOP_LEVEL_KEYS:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="unsupported-schema-version",
                message=(
                    f"Unsupported schema version {schema_version}; supported versions: "
                    f"{', '.join(str(version) for version in sorted(SCHEMA_TOP_LEVEL_KEYS))}."
                ),
            )
        )
        return diagnostics

    _validate_keys(data, "", diagnostics, schema_version=schema_version)
    if "state_dir" in data:
        _validate_state_dir(data["state_dir"], diagnostics)

    build = data.get("build", {})
    if isinstance(build, dict):
        _validate_keys(build, "build", diagnostics)
        cleanup = build.get("cleanup")
        if cleanup is not None:
            try:
                CleanupPolicy(cleanup)
            except ValueError:
                valid = ", ".join(p.value for p in CleanupPolicy)
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="invalid-cleanup-policy",
                        message=f"Invalid cleanup policy '{cleanup}'; valid values: {valid}.",
                    )
                )
        out_dir_name = build.get("out_dir_name")
        if out_dir_name is not None and not isinstance(out_dir_name, str):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=(
                        f"'build.out_dir_name' must be a string, "
                        f"got {type(out_dir_name).__name__}."
                    ),
                )
            )
        synctex = build.get("synctex")
        if synctex is not None and not isinstance(synctex, bool):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=f"'build.synctex' must be a boolean, got {type(synctex).__name__}.",
                )
            )
    elif "build" in data:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'build' must be a table.",
            )
        )

    engines = data.get("engines", {})
    if isinstance(engines, dict):
        _validate_keys(engines, "engines", diagnostics)
        for key in ("default", "modern_default"):
            val = engines.get(key)
            if val is not None:
                if not isinstance(val, str):
                    diagnostics.append(
                        Diagnostic(
                            level=DiagnosticLevel.ERROR,
                            component="config",
                            code="type-mismatch",
                            message=f"'engines.{key}' must be a string, got {type(val).__name__}.",
                        )
                    )
                elif val not in VALID_ENGINES:
                    diagnostics.append(
                        Diagnostic(
                            level=DiagnosticLevel.ERROR,
                            component="config",
                            code="invalid-engine",
                            message=(
                                f"'engines.{key}' is '{val}'; valid engines: "
                                f"{', '.join(sorted(VALID_ENGINES))}."
                            ),
                        )
                    )
        strict = engines.get("strict_detection")
        if strict is not None and not isinstance(strict, bool):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=(
                        f"'engines.strict_detection' must be a boolean, "
                        f"got {type(strict).__name__}."
                    ),
                )
            )
    elif "engines" in data:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'engines' must be a table.",
            )
        )

    routing = data.get("routing", {})
    if isinstance(routing, dict):
        _validate_keys(routing, "routing", diagnostics)
        for key in (
            "source_suffix",
            "output_suffix",
            "default_filename_suffix",
            "variant_filename_suffix",
        ):
            val = routing.get(key)
            if val is not None and not isinstance(val, str):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=f"'routing.{key}' must be a string, got {type(val).__name__}.",
                    )
                )
            elif val is not None and key in {
                "default_filename_suffix",
                "variant_filename_suffix",
            }:
                _validate_filename_suffix_template(
                    section=f"routing.{key}",
                    template=val,
                    diagnostics=diagnostics,
                )
        for key in ("preserve_relative", "collapse_entrypoint_names"):
            val = routing.get(key)
            if val is not None and not isinstance(val, bool):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=f"'routing.{key}' must be a boolean, got {type(val).__name__}.",
                    )
                )
        artifact_dirs = routing.get("artifact_dirs")
        if artifact_dirs is not None and (
            not isinstance(artifact_dirs, list)
            or not all(isinstance(p, str) for p in artifact_dirs)
        ):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message="'routing.artifact_dirs' must be an array of strings.",
                )
            )
        entrypoint_names = routing.get("entrypoint_names")
        if entrypoint_names is not None:
            if not isinstance(entrypoint_names, list):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(
                            f"'routing.entrypoint_names' must be an array, "
                            f"got {type(entrypoint_names).__name__}."
                        ),
                    )
                )
            else:
                for i, name in enumerate(entrypoint_names):
                    if not isinstance(name, str):
                        diagnostics.append(
                            Diagnostic(
                                level=DiagnosticLevel.ERROR,
                                component="config",
                                code="type-mismatch",
                                message=(
                                    f"'routing.entrypoint_names[{i}]' must be a string, "
                                    f"got {type(name).__name__}."
                                ),
                            )
                        )
    elif "routing" in data:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'routing' must be a table.",
            )
        )

    routes = data.get("routes", {})
    if not isinstance(routes, dict):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'routes' must be a table.",
            )
        )
    else:
        for pattern, target in routes.items():
            if not isinstance(pattern, str):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(f"'routes' keys must be strings, got {type(pattern).__name__}."),
                    )
                )
            if not isinstance(target, str):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(
                            f"'routes.{pattern}' must be a string, got {type(target).__name__}."
                        ),
                    )
                )

    placeholders = data.get("placeholders", {})
    if not isinstance(placeholders, dict):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'placeholders' must be a table.",
            )
        )
    else:
        for name, value in placeholders.items():
            if not PLACEHOLDER_NAME.match(name) or name in BUILTIN_PLACEHOLDERS:
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="invalid-placeholder-name",
                        message=(
                            f"Placeholder name '{name}' must be an identifier and must not "
                            f"shadow a built-in placeholder "
                            f"({', '.join(sorted(BUILTIN_PLACEHOLDERS))})."
                        ),
                    )
                )
            if not isinstance(value, str):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(
                            f"'placeholders.{name}' must be a string, got {type(value).__name__}."
                        ),
                    )
                )

    variants = data.get("variants", {})
    if not isinstance(variants, dict):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'variants' must be a table.",
            )
        )
    else:
        for name, definition in variants.items():
            if not isinstance(name, str):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(f"'variants' keys must be strings, got {type(name).__name__}."),
                    )
                )
                continue
            if not is_valid_variant_name(name):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="invalid-variant-name",
                        message=(
                            f"'variants.{name}' is not a valid variant name; "
                            "names must start with a letter and contain only letters, "
                            "numbers, underscores, and dashes."
                        ),
                    )
                )
            if isinstance(definition, str):
                continue
            if not isinstance(definition, dict):
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="type-mismatch",
                        message=(
                            f"'variants.{name}' must be a string or table, "
                            f"got {type(definition).__name__}."
                        ),
                    )
                )
                continue
            _validate_variant_definition(name, definition, diagnostics)

    if schema_version == 2:
        _validate_tex_config(data.get("tex", {}), diagnostics)

    return diagnostics


def _validate_keys(
    data: dict[str, Any],
    section: str,
    diagnostics: list[Diagnostic],
    schema_version: int = 1,
) -> None:
    """Report each key of a table that the schema does not define."""
    allowed = (
        SCHEMA_TOP_LEVEL_KEYS.get(schema_version)
        if section == ""
        else SCHEMA_COMMON_KEYS.get(section)
    )
    if allowed is None:
        return
    for key in data:
        if key not in allowed:
            prefix = f"'{section}.{key}'" if section else f"'{key}'"
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="unknown-key",
                    message=(
                        f"{prefix} is not a recognized key in schema version " f"{schema_version}."
                    ),
                )
            )


def _validate_state_dir(value: Any, diagnostics: list[Diagnostic]) -> None:
    """Require ``state_dir`` to name a folder strictly below the workspace root."""
    if not isinstance(value, str):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message=f"'state_dir' must be a string, got {type(value).__name__}.",
            )
        )
        return
    path = Path(value)
    parts = [part for part in path.parts if part != "."]
    if not value or path.is_absolute() or not parts or ".." in parts:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="invalid-state-dir",
                message=(
                    f"'state_dir' is {value!r}; it must name a folder below the workspace root, "
                    f"as a relative path without '..', such as {DEFAULT_STATE_DIR!r}."
                ),
            )
        )


def _validate_tex_config(tex: Any, diagnostics: list[Diagnostic]) -> None:
    """Report the invalid entries of the table ``[tex]``, defined by version 2 of the schema."""
    if not isinstance(tex, dict):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'tex' must be a table.",
            )
        )
        return

    for key in tex:
        if key != "dependencies":
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="unknown-key",
                    message=f"'tex.{key}' is not a recognized key in schema version 2.",
                )
            )

    dependencies = tex.get("dependencies", [])
    if not isinstance(dependencies, list):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message="'tex.dependencies' must be an array of tables.",
            )
        )
        return

    names: set[str] = set()
    for index, dependency in enumerate(dependencies):
        path = f"tex.dependencies[{index}]"
        if not isinstance(dependency, dict):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=f"'{path}' must be a table.",
                )
            )
            continue

        for key in dependency:
            if key not in TEX_DEPENDENCY_KEYS:
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code="unknown-key",
                        message=f"'{path}.{key}' is not recognized in schema version 2.",
                    )
                )

        missing = sorted(TEX_DEPENDENCY_KEYS - dependency.keys())
        for key in missing:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="missing-key",
                    message=f"'{path}.{key}' is required.",
                )
            )

        name = dependency.get("name")
        if not isinstance(name, str):
            _tex_type_mismatch(path, "name", "a string", name, diagnostics)
        elif not TEX_DEPENDENCY_NAME.fullmatch(name):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-tex-dependency-name",
                    message=(
                        f"'{path}.name' must start with a lowercase letter and contain only "
                        "lowercase letters, numbers, underscores, and dashes."
                    ),
                )
            )
        elif name in names:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="duplicate-tex-dependency",
                    message=f"TeX dependency name '{name}' is declared more than once.",
                )
            )
        else:
            names.add(name)

        repository = dependency.get("repository")
        if not isinstance(repository, str):
            _tex_type_mismatch(path, "repository", "a string", repository, diagnostics)
        elif not repository.strip():
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-tex-repository",
                    message=f"'{path}.repository' must not be empty.",
                )
            )

        commit = dependency.get("commit")
        if not isinstance(commit, str):
            _tex_type_mismatch(path, "commit", "a string", commit, diagnostics)
        elif not FULL_GIT_COMMIT.fullmatch(commit):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-tex-commit",
                    message=f"'{path}.commit' must be a full 40-character hexadecimal commit.",
                )
            )

        builder = dependency.get("builder")
        if not isinstance(builder, str):
            _tex_type_mismatch(path, "builder", "a string", builder, diagnostics)
        elif not TEX_BUILDER_NAME.fullmatch(builder):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-tex-builder-name",
                    message=f"'{path}.builder' is not a valid builder identifier.",
                )
            )

        provides = dependency.get("provides")
        if not isinstance(provides, list):
            _tex_type_mismatch(path, "provides", "an array of strings", provides, diagnostics)
        elif not provides:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-tex-provides",
                    message=f"'{path}.provides' must name at least one TeX entry point.",
                )
            )
        else:
            seen_provides: set[str] = set()
            for entry in provides:
                if not isinstance(entry, str):
                    _tex_type_mismatch(
                        path, "provides", "an array of strings", provides, diagnostics
                    )
                    break
                entry_path = Path(entry)
                if (
                    not entry
                    or entry_path.is_absolute()
                    or ".." in entry_path.parts
                    or entry in seen_provides
                ):
                    diagnostics.append(
                        Diagnostic(
                            level=DiagnosticLevel.ERROR,
                            component="config",
                            code="invalid-tex-provides",
                            message=(
                                f"'{path}.provides' entries must be unique, non-empty, "
                                "relative TeX paths without parent traversal."
                            ),
                        )
                    )
                    break
                seen_provides.add(entry)


def _tex_type_mismatch(
    path: str,
    key: str,
    expected: str,
    value: Any,
    diagnostics: list[Diagnostic],
) -> None:
    """Report a field of a TeX dependency whose value has the wrong type."""
    diagnostics.append(
        Diagnostic(
            level=DiagnosticLevel.ERROR,
            component="config",
            code="type-mismatch",
            message=(f"'{path}.{key}' must be {expected}, got {type(value).__name__}."),
        )
    )


def _validate_variant_definition(
    name: str,
    definition: dict[str, Any],
    diagnostics: list[Diagnostic],
) -> None:
    """Report the invalid fields of a variant declared as a table."""
    allowed = {"payload", "engine", "output", "filename_suffix"}
    for key in definition:
        if key not in allowed:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="unknown-key",
                    message=f"'variants.{name}.{key}' is not a recognized key in schema version 1.",
                )
            )

    payload = definition.get("payload")
    if payload is not None and not isinstance(payload, str):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message=(
                    f"'variants.{name}.payload' must be a string, got {type(payload).__name__}."
                ),
            )
        )

    engine = definition.get("engine")
    if engine is not None:
        if not isinstance(engine, str):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=(
                        f"'variants.{name}.engine' must be a string, got {type(engine).__name__}."
                    ),
                )
            )
        elif engine not in VALID_ENGINES:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="invalid-engine",
                    message=(
                        f"'variants.{name}.engine' is '{engine}'; valid engines: "
                        f"{', '.join(sorted(VALID_ENGINES))}."
                    ),
                )
            )

    output = definition.get("output")
    if output is not None and not isinstance(output, str):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="config",
                code="type-mismatch",
                message=(
                    f"'variants.{name}.output' must be a string, got {type(output).__name__}."
                ),
            )
        )

    filename_suffix = definition.get("filename_suffix")
    if filename_suffix is not None:
        if not isinstance(filename_suffix, str):
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="config",
                    code="type-mismatch",
                    message=(
                        f"'variants.{name}.filename_suffix' must be a string, "
                        f"got {type(filename_suffix).__name__}."
                    ),
                )
            )
        else:
            _validate_filename_suffix_template(
                section=f"variants.{name}.filename_suffix",
                template=filename_suffix,
                diagnostics=diagnostics,
            )


def _validate_filename_suffix_template(
    section: str,
    template: str,
    diagnostics: list[Diagnostic],
) -> None:
    """Report a filename suffix that cannot be formatted with a stem and a variant.

    The template goes through the call that fills it at build time, with the sample stem
    `example` and the sample variant `alt`, so that nested replacement fields are checked too;
    an index is checked against the sample values only.
    """
    try:
        template.format(stem="example", variant="alt")
    except KeyError as exc:
        message = (
            f"'{section}' contains unknown placeholder {exc}; "
            "allowed placeholders are {stem} and {variant}."
        )
    except ValueError as exc:
        message = f"'{section}' is not a valid format string: {exc}."
    except (AttributeError, IndexError, TypeError) as exc:
        # A positional field (`{}`, `{0}`), an attribute or an index that a string lacks
        # (`{stem.foo}`, `{stem[99]}`, `{stem[a]}`), or a specification that the value of an
        # attribute rejects (`{stem.join:d}`).
        message = (
            f"'{section}' contains a replacement field that a stem and a variant "
            f"cannot fill in {template!r}: {exc}."
        )
    else:
        return
    diagnostics.append(
        Diagnostic(
            level=DiagnosticLevel.ERROR,
            component="config",
            code="invalid-template",
            message=message,
        )
    )


# --- Merge logic ---


def merge_config_layers(layers: list[ConfigLayer]) -> tuple[dict[str, Any], list[str]]:
    """Merge config layers from lowest to highest precedence.

    Returns the merged dict and a list of provenance labels.
    Layers should be ordered from lowest to highest precedence.
    """
    merged: dict[str, Any] = {}
    provenance: list[str] = []

    for layer in layers:
        if layer.data:
            prepared = _prepare_layer_for_merge(copy.deepcopy(layer.data), layer)
            _deep_merge(merged, prepared)
            provenance.append(layer.label)

    return merged, provenance


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    """Merge override into base in-place.

    Semantics per roadmap:
    - Nested tables merge by key.
    - Scalars replace.
    - Arrays replace (do not concatenate).
    - Routes and variants merge by exact key (handled naturally since they are flat dicts).
    """
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def _prepare_layer_for_merge(data: dict[str, Any], layer: ConfigLayer) -> dict[str, Any]:
    """Normalize layer-local path semantics before precedence merging.

    This is a pure transformation: it anchors relative route targets to the
    layer's base_dir using only Path arithmetic (no I/O).
    """
    base_dir = layer.base_dir
    if base_dir is None:
        return data

    routes = data.get("routes")
    if isinstance(routes, dict):
        anchored_routes: dict[str, Any] = {}
        for pattern, target in routes.items():
            if isinstance(target, str):
                anchored_routes[pattern] = _anchor_config_path(target, base_dir)
            else:
                anchored_routes[pattern] = target
        data["routes"] = anchored_routes

    return data


def _anchor_config_path(raw_path: str, base_dir: Path) -> str:
    """Anchor a config-declared path to the declaring config directory.

    Pure path arithmetic only — no filesystem access.
    Tilde expansion and symlink resolution are handled at the application boundary.
    """
    keep_trailing_sep = raw_path.endswith("/")
    anchored = Path(raw_path)
    if not anchored.is_absolute():
        anchored = base_dir / anchored
    normalized_str = str(anchored)
    if keep_trailing_sep and not normalized_str.endswith("/"):
        return normalized_str + "/"
    return normalized_str


# --- Config construction ---

BUILTIN_DEFAULTS: dict[str, Any] = {
    "_schema": DEFAULT_CONFIG_SCHEMA,
    "state_dir": DEFAULT_STATE_DIR,
    "build": {
        "out_dir_name": ".ktisma_build",
        "cleanup": "on_output_success",
        "synctex": True,
    },
    "engines": {
        "default": "pdflatex",
        "modern_default": "lualatex",
        "strict_detection": False,
    },
    "routing": {
        "source_suffix": "-tex",
        "output_suffix": "-pdfs",
        "preserve_relative": True,
        "collapse_entrypoint_names": False,
        "entrypoint_names": ["main", "index"],
        "default_filename_suffix": "",
        "variant_filename_suffix": "_{variant}",
        "artifact_dirs": [],
    },
    "routes": {},
    "variants": {},
    "placeholders": {},
}


def resolve_config(merged: dict[str, Any], provenance: list[str]) -> ResolvedConfig:
    """Construct a ResolvedConfig from a merged config dict.

    Expects *merged* to have been produced by a pipeline that starts with
    ``BUILTIN_DEFAULTS``, so every key is guaranteed present.
    """
    build_data = merged["build"]
    engines_data = merged["engines"]
    routing_data = merged["routing"]

    return ResolvedConfig(
        schema_version=CONFIG_SCHEMAS[merged["_schema"]],
        build=BuildConfig(
            out_dir_name=build_data["out_dir_name"],
            cleanup=CleanupPolicy(build_data["cleanup"]),
            synctex=build_data["synctex"],
        ),
        engines=EngineConfig(
            default=engines_data["default"],
            modern_default=engines_data["modern_default"],
            strict_detection=engines_data["strict_detection"],
        ),
        routing=RoutingConfig(
            source_suffix=routing_data["source_suffix"],
            output_suffix=routing_data["output_suffix"],
            preserve_relative=routing_data["preserve_relative"],
            collapse_entrypoint_names=routing_data["collapse_entrypoint_names"],
            entrypoint_names=routing_data["entrypoint_names"],
            default_filename_suffix=routing_data["default_filename_suffix"],
            variant_filename_suffix=routing_data["variant_filename_suffix"],
            artifact_dirs=list(routing_data.get("artifact_dirs", [])),
        ),
        routes=dict(merged["routes"]),
        variants={
            name: _resolve_variant_config(name, definition)
            for name, definition in merged["variants"].items()
        },
        provenance=list(provenance),
        placeholders=dict(merged.get("placeholders", {})),
        state_dir=merged.get("state_dir", DEFAULT_STATE_DIR),
        tex=TexConfig(
            dependencies=tuple(
                sorted(
                    (
                        TexDependency(
                            name=dependency["name"],
                            repository=dependency["repository"],
                            commit=dependency["commit"].lower(),
                            builder=dependency["builder"],
                            provides=tuple(sorted(dependency["provides"])),
                        )
                        for dependency in merged.get("tex", {}).get("dependencies", [])
                    ),
                    key=lambda dependency: dependency.name,
                )
            )
        ),
    )


def default_config() -> ResolvedConfig:
    """Return a ResolvedConfig with all built-in defaults."""
    return resolve_config(BUILTIN_DEFAULTS, ["built-in defaults"])


def _resolve_variant_config(name: str, definition: Any) -> VariantConfig:
    """Return a variant from its definition, where a text alone is the payload."""
    if isinstance(definition, str):
        return VariantConfig(payload=definition)
    if isinstance(definition, dict):
        return VariantConfig(
            payload=definition.get("payload", ""),
            engine=definition.get("engine"),
            output=definition.get("output"),
            filename_suffix=definition.get("filename_suffix"),
        )
    raise TypeError(f"Variant '{name}' must resolve to a string or table definition.")
