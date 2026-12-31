"""The published schemas of the configuration agree with the loader on the form of each value.

Each case of `CASES` is the file of a workspace root that a published schema and the loader both
accept, or both reject. The checks that only the loader makes, which the header of
`common.v1.schema.yaml` lists, are the cases of `LOADER_ONLY`: the schemas accept each
of them and the loader rejects it, so that the list of the header stays exact.
"""

from __future__ import annotations

from copy import deepcopy
from importlib.resources import files
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from ktisma.app.configuration import load_resolved_config
from ktisma.domain.config import (
    CONFIG_SCHEMAS,
    SCHEMA_COMMON_KEYS,
    SCHEMA_TOP_LEVEL_KEYS,
    TEX_DEPENDENCY_KEYS,
    VALID_ENGINES,
    CleanupPolicy,
    ConfigLayer,
)
from ktisma.domain.errors import ConfigError

SCHEMA_FILES = {
    "ktisma:configuration@1": "configuration.v1.schema.yaml",
    "ktisma:configuration@2": "configuration.v2.schema.yaml",
}
SUPPORT_FILE = "common.v1.schema.yaml"


def _read(name: str) -> dict[str, Any]:
    return yaml.safe_load(files("ktisma.schemas").joinpath(name).read_text(encoding="utf-8"))


SCHEMAS = {identifier: _read(name) for identifier, name in SCHEMA_FILES.items()}
REGISTRY: Registry = Registry().with_resources(
    (schema["$id"], Resource.from_contents(schema, default_specification=DRAFT202012))
    for schema in [*SCHEMAS.values(), _read(SUPPORT_FILE)]
)
VALIDATORS = [Draft202012Validator(schema, registry=REGISTRY) for schema in SCHEMAS.values()]

COMMIT = "0123456789abcdef0123456789abcdef01234567"
VALID_V1: dict[str, Any] = {
    "_schema": "ktisma:configuration@1",
    "root": True,
    "state_dir": ".cache/ktisma",
    "build": {"out_dir_name": ".ktisma_build", "cleanup": "never", "synctex": True},
    "engines": {"default": "lualatex", "modern_default": "xelatex", "strict_detection": False},
    "routing": {
        "source_suffix": "tex",
        "output_suffix": "pdfs",
        "preserve_relative": True,
        "collapse_entrypoint_names": True,
        "entrypoint_names": ["main", "index"],
        "default_filename_suffix": "",
        "variant_filename_suffix": "_{variant}",
        "artifact_dirs": ["artifacts/*"],
    },
    "routes": {"lectures-tex/**": "lectures-pdfs/"},
    "variants": {
        "review": "\\def\\ShowReviewMarkup{}",
        "handout": {
            "payload": "\\def\\HandoutMode{}",
            "engine": "pdflatex",
            "output": "../handout-pdfs/",
            "filename_suffix": "{stem}-{variant}",
        },
    },
    "placeholders": {"author": "doe"},
}
VALID_V2: dict[str, Any] = {
    **deepcopy(VALID_V1),
    "_schema": "ktisma:configuration@2",
    "tex": {
        "dependencies": [
            {
                "name": "scholia",
                "repository": "https://example.test/scholia.git",
                "commit": COMMIT,
                "builder": "l3build",
                "provides": ["scholia.sty", "tex/scholia-colors.sty"],
            }
        ]
    },
}
DELETE = object()


def changed(base: dict[str, Any], path: tuple[Any, ...], value: Any) -> dict[str, Any]:
    """Return a copy of `base` with the value at `path` replaced, or removed for `DELETE`."""
    data = deepcopy(base)
    *parents, last = path
    node: Any = data
    for key in parents:
        node = node[key]
    if value is DELETE:
        del node[last]
    else:
        node[last] = value
    return data


def v1(*path: Any, value: Any) -> dict[str, Any]:
    """Return a copy of the valid file of version 1, changed at `path`."""
    return changed(VALID_V1, path, value)


def v2(*path: Any, value: Any) -> dict[str, Any]:
    """Return a copy of the valid file of version 2, changed at `path`."""
    return changed(VALID_V2, path, value)


DEPENDENCY = ("tex", "dependencies", 0)
CASES: list[tuple[str, dict[str, Any], bool]] = [
    ("valid version 1", VALID_V1, True),
    ("valid version 2", VALID_V2, True),
    ("format alone, version 1", {"_schema": "ktisma:configuration@1"}, True),
    ("format alone, version 2", {"_schema": "ktisma:configuration@2"}, True),
    # Format
    ("absent format", v1("_schema", value=DELETE), False),
    ("other format", v1("_schema", value="ktisma:configuration@3"), False),
    ("format as number", v1("_schema", value=2), False),
    ("retired format key", v1("schema_version", value=1), False),
    ("unknown top key", v1("extra", value=1), False),
    ("table tex in version 1", v1("tex", value={"dependencies": []}), False),
    # Boundary of a workspace
    ("root false", v1("root", value=False), True),
    ("root as string", v1("root", value="true"), False),
    ("root as number", v1("root", value=1), False),
    # State folder
    ("state folder with dot segment", v1("state_dir", value="./state"), True),
    ("state folder of three dots", v1("state_dir", value="..."), True),
    ("empty state folder", v1("state_dir", value=""), False),
    ("state folder at the root", v1("state_dir", value="."), False),
    ("state folder at the root with slash", v1("state_dir", value="./"), False),
    ("absolute state folder", v1("state_dir", value="/tmp/ktisma"), False),
    ("state folder with parent segment", v1("state_dir", value="cache/../state"), False),
    ("state folder as number", v1("state_dir", value=1), False),
    # Build
    *[
        (f"cleanup {policy.value}", v1("build", "cleanup", value=policy.value), True)
        for policy in CleanupPolicy
    ],
    ("other cleanup", v1("build", "cleanup", value="maybe"), False),
    ("build directory as number", v1("build", "out_dir_name", value=1), False),
    ("synctex as string", v1("build", "synctex", value="yes"), False),
    ("unknown build key", v1("build", "extra", value=1), False),
    ("build as string", v1("build", value="never"), False),
    # Engines
    *[
        (f"default engine {engine}", v1("engines", "default", value=engine), True)
        for engine in sorted(VALID_ENGINES)
    ],
    *[
        (f"modern engine {engine}", v1("engines", "modern_default", value=engine), True)
        for engine in sorted(VALID_ENGINES)
    ],
    ("other default engine", v1("engines", "default", value="context"), False),
    ("other modern engine", v1("engines", "modern_default", value="tectonic"), False),
    ("engine as number", v1("engines", "default", value=1), False),
    ("strict detection as number", v1("engines", "strict_detection", value=1), False),
    ("unknown engines key", v1("engines", "extra", value=1), False),
    ("engines as array", v1("engines", value=["lualatex"]), False),
    # Routing
    *[
        (f"{key} as number", v1("routing", key, value=1), False)
        for key in (
            "source_suffix",
            "output_suffix",
            "default_filename_suffix",
            "variant_filename_suffix",
        )
    ],
    *[
        (f"{key} as string", v1("routing", key, value="true"), False)
        for key in ("preserve_relative", "collapse_entrypoint_names")
    ],
    ("suffix with escaped braces", v1("routing", "default_filename_suffix", value="{{x}}"), True),
    (
        "suffix with specification",
        v1("routing", "variant_filename_suffix", value="_{variant:>4}"),
        True,
    ),
    *[
        (
            f"suffix with conversion {template}",
            v1("routing", "variant_filename_suffix", value=template),
            False,
        )
        for template in ("_{stem!r}", "_{variant!s}", "_{variant!a}", "_{variant!s:>4}")
    ],
    (
        "suffix with unknown placeholder",
        v1("routing", "default_filename_suffix", value="_{author}"),
        False,
    ),
    ("suffix with open brace", v1("routing", "variant_filename_suffix", value="_{variant"), False),
    (
        "suffix with lone closing brace",
        v1("routing", "variant_filename_suffix", value="_variant}"),
        False,
    ),
    (
        "suffix with unknown conversion",
        v1("routing", "variant_filename_suffix", value="_{variant!x}"),
        False,
    ),
    (
        "suffix with nested field",
        v1("routing", "variant_filename_suffix", value="_{stem:{variant}}"),
        False,
    ),
    ("suffix with automatic field", v1("routing", "variant_filename_suffix", value="_{}"), False),
    ("suffix with numbered field", v1("routing", "variant_filename_suffix", value="_{0}"), False),
    (
        "suffix with automatic nested field",
        v1("routing", "variant_filename_suffix", value="_{stem:{}}"),
        False,
    ),
    (
        "suffix with escaped brace in specification",
        v1("routing", "variant_filename_suffix", value="_{stem:{{}}}"),
        False,
    ),
    *[
        (f"suffix with {label}", v1("routing", "variant_filename_suffix", value=template), False)
        for label, template in (
            ("index within the sample stem", "_{stem[6]}"),
            ("index within the sample variant", "_{variant[0]}"),
            ("index beyond the sample stem", "_{stem[99]}"),
            ("index that a string rejects", "_{stem[a]}"),
            ("attribute of a string", "_{variant.upper}"),
            ("attribute that a string lacks", "_{stem.foo}"),
            ("attribute of an index", "_{stem[0].x}"),
            ("attribute and format specification", "_{stem.join:d}"),
        )
    ],
    ("no artifact folders", v1("routing", "artifact_dirs", value=[]), True),
    ("artifact folders as string", v1("routing", "artifact_dirs", value="artifacts/*"), False),
    ("artifact folder as number", v1("routing", "artifact_dirs", value=[1]), False),
    ("entry points as string", v1("routing", "entrypoint_names", value="main"), False),
    ("entry point as number", v1("routing", "entrypoint_names", value=["main", 1]), False),
    ("unknown routing key", v1("routing", "extra", value=1), False),
    ("routing as string", v1("routing", value="tex"), False),
    # Routes
    ("route to number", v1("routes", "lectures-tex/**", value=1), False),
    ("routes as array", v1("routes", value=["lectures-pdfs/"]), False),
    # Placeholders
    (
        "placeholder with dash and underscore",
        v1("placeholders", "_first-author", value="doe"),
        True,
    ),
    *[
        (f"placeholder {name}", v1("placeholders", name, value="x"), False)
        for name in ("stem", "artifact", "variant")
    ],
    ("placeholder that starts with a digit", v1("placeholders", "1author", value="x"), False),
    ("placeholder with a dot", v1("placeholders", "first.author", value="x"), False),
    ("placeholder as number", v1("placeholders", "author", value=1), False),
    ("placeholders as string", v1("placeholders", value="doe"), False),
    # Variants
    ("variant that starts with a digit", v1("variants", "2col", value="x"), False),
    ("variant with a dot", v1("variants", "two.col", value="x"), False),
    ("variant as number", v1("variants", "review", value=1), False),
    ("variant as array", v1("variants", "review", value=["x"]), False),
    ("unknown variant key", v1("variants", "handout", "extra", value=1), False),
    ("variant payload as number", v1("variants", "handout", "payload", value=1), False),
    ("other variant engine", v1("variants", "handout", "engine", value="context"), False),
    ("variant engine as number", v1("variants", "handout", "engine", value=1), False),
    ("variant output as number", v1("variants", "handout", "output", value=1), False),
    ("variant suffix as number", v1("variants", "handout", "filename_suffix", value=1), False),
    (
        "variant suffix with unknown placeholder",
        v1("variants", "handout", "filename_suffix", value="_{author}"),
        False,
    ),
    (
        "variant suffix with index",
        v1("variants", "handout", "filename_suffix", value="{variant[0]}"),
        False,
    ),
    ("empty variant table", v1("variants", "handout", value={}), True),
    ("variants as string", v1("variants", value="review"), False),
    # TeX dependencies
    ("no TeX dependencies", v2("tex", "dependencies", value=[]), True),
    ("empty table tex", v2("tex", value={}), True),
    ("tex as array", v2("tex", value=[]), False),
    ("unknown tex key", v2("tex", "extra", value=1), False),
    ("dependencies as table", v2("tex", "dependencies", value={}), False),
    ("dependency as string", v2("tex", "dependencies", value=["scholia"]), False),
    ("unknown dependency key", v2(*DEPENDENCY, "extra", value=1), False),
    *[
        (f"dependency without {key}", v2(*DEPENDENCY, key, value=DELETE), False)
        for key in sorted(TEX_DEPENDENCY_KEYS)
    ],
    ("dependency name with capital", v2(*DEPENDENCY, "name", value="Scholia"), False),
    ("dependency name as number", v2(*DEPENDENCY, "name", value=1), False),
    ("blank repository", v2(*DEPENDENCY, "repository", value="  "), False),
    ("repository as number", v2(*DEPENDENCY, "repository", value=1), False),
    ("uppercase commit", v2(*DEPENDENCY, "commit", value=COMMIT.upper()), True),
    ("short commit", v2(*DEPENDENCY, "commit", value=COMMIT[:12]), False),
    ("commit with other letter", v2(*DEPENDENCY, "commit", value="g" + COMMIT[1:]), False),
    ("commit as number", v2(*DEPENDENCY, "commit", value=1), False),
    ("builder with capital", v2(*DEPENDENCY, "builder", value="L3build"), False),
    ("builder as number", v2(*DEPENDENCY, "builder", value=1), False),
    ("no provided file", v2(*DEPENDENCY, "provides", value=[]), False),
    ("provided files as string", v2(*DEPENDENCY, "provides", value="scholia.sty"), False),
    ("provided file as number", v2(*DEPENDENCY, "provides", value=[1]), False),
    ("provided file twice", v2(*DEPENDENCY, "provides", value=["a.sty", "a.sty"]), False),
    ("empty provided file", v2(*DEPENDENCY, "provides", value=[""]), False),
    ("absolute provided file", v2(*DEPENDENCY, "provides", value=["/a.sty"]), False),
    ("provided file with parent segment", v2(*DEPENDENCY, "provides", value=["../a.sty"]), False),
]

SECOND_DEPENDENCY = {**VALID_V2["tex"]["dependencies"][0], "provides": ["other.sty"]}
LOADER_ONLY: list[tuple[str, dict[str, Any], bool]] = [
    (
        "two dependencies of one name",
        v2("tex", "dependencies", value=[*VALID_V2["tex"]["dependencies"], SECOND_DEPENDENCY]),
        True,
    ),
    (
        "format specification that a string rejects",
        v1("routing", "variant_filename_suffix", value="_{variant:d}"),
        True,
    ),
    (
        "alignment that a string rejects",
        v1("routing", "variant_filename_suffix", value="_{stem:=4}"),
        True,
    ),
    (
        "nested file with state folder",
        {"_schema": "ktisma:configuration@1", "state_dir": "s"},
        False,
    ),
    ("nested file with tex", {"_schema": "ktisma:configuration@2", "tex": {}}, False),
]


class FixedLayers:
    """Return fixed configuration layers, in place of the files of a workspace."""

    def __init__(self, layers: list[ConfigLayer]) -> None:
        self.layers = layers

    def load_layers(self, workspace_root: Path, source_dir: Path) -> list[ConfigLayer]:
        return list(self.layers)


def loader_accepts(root: Path, data: dict[str, Any], *, workspace_root: bool = True) -> bool:
    """Return whether the loader accepts `data` as the file of the root, or of a nested folder."""
    layer = ConfigLayer(
        data=deepcopy(data),
        source=None,
        label="ktisma.toml",
        base_dir=root,
        is_workspace_root=workspace_root,
    )
    layers = [layer]
    if not workspace_root:
        root_layer = ConfigLayer(
            data={"_schema": "ktisma:configuration@2"},
            source=None,
            label="root ktisma.toml",
            base_dir=root,
            is_workspace_root=True,
        )
        layers = [root_layer, layer]
    try:
        load_resolved_config(root, root, FixedLayers(layers))
    except ConfigError:
        return False
    return True


def schema_accepts(data: dict[str, Any]) -> bool:
    """Return whether one of the published schemas accepts `data`."""
    return any(validator.is_valid(data) for validator in VALIDATORS)


@pytest.mark.parametrize(
    ("data", "accepted"), [case[1:] for case in CASES], ids=[case[0] for case in CASES]
)
def test_schema_and_loader_agree(tmp_path: Path, data: dict[str, Any], accepted: bool) -> None:
    assert (schema_accepts(data), loader_accepts(tmp_path, data)) == (accepted, accepted)


@pytest.mark.parametrize(
    ("data", "workspace_root"),
    [case[1:] for case in LOADER_ONLY],
    ids=[case[0] for case in LOADER_ONLY],
)
def test_loader_alone_rejects(tmp_path: Path, data: dict[str, Any], workspace_root: bool) -> None:
    assert schema_accepts(data)
    assert not loader_accepts(tmp_path, data, workspace_root=workspace_root)


def test_valid_files_hold_every_key() -> None:
    assert set(VALID_V1) == SCHEMA_TOP_LEVEL_KEYS[1]
    assert set(VALID_V2) == SCHEMA_TOP_LEVEL_KEYS[2]
    for table, keys in SCHEMA_COMMON_KEYS.items():
        if table:
            assert set(VALID_V1[table]) == keys
    assert set(VALID_V2["tex"]["dependencies"][0]) == TEX_DEPENDENCY_KEYS


def test_every_format_has_a_schema() -> None:
    assert set(SCHEMAS) == set(CONFIG_SCHEMAS)
    for identifier, schema in SCHEMAS.items():
        assert schema["properties"]["_schema"]["const"] == identifier


@pytest.mark.parametrize("name", [*SCHEMA_FILES.values(), SUPPORT_FILE])
def test_schema_is_valid(name: str) -> None:
    Draft202012Validator.check_schema(_read(name))
