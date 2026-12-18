"""Values that describe one request: its source, its options and its variant."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import ClassVar, Optional


@dataclass(frozen=True)
class SourceContext:
    """Location of a source: the file, its folder, and the root of its workspace."""

    source_file: Path
    source_dir: Path
    workspace_root: Path


@dataclass(frozen=True)
class ToolkitInfo:
    """Location of an installation of Ktisma, and the way it was installed."""

    toolkit_root: Path
    installation_mode: str  # "vendored" | "development" | "installed"


@dataclass(frozen=True)
class BuildRequest:
    """Options of one build, as the caller gives them.

    A field left at ``None`` leaves the choice to the source and to the configuration.
    ``variant_spec`` supplies a complete variant, whereas ``variant`` names one of the
    configuration.
    """

    watch: bool = False
    dry_run: bool = False
    engine_override: Optional[str] = None
    output_path_override: Optional[Path] = None
    output_dir_override: Optional[Path] = None
    variant: Optional[str] = None
    variant_spec: Optional["VariantSpec"] = None
    variant_payload: Optional[str] = None
    include_default: bool = False
    json_output: bool = False
    cleanup_override: Optional[str] = None


@dataclass(frozen=True)
class SourceInputs:
    """What the domain reads of a source file.

    ``begins_document`` states whether the file itself opens the environment ``document``
    outside a comment. A file read through ``\\input`` is not followed.
    """

    preamble: str
    magic_comments: dict[str, str] = field(default_factory=dict)
    begins_document: bool = False


@dataclass(frozen=True)
class VariantSpec:
    """Variant applied to one build.

    ``payload`` is the TeX code executed before the source, and ``name`` distinguishes the build
    directory and the output file of the variant.
    """

    name: str
    payload: str
    engine_override: Optional[str] = None
    output_override: Optional[str] = None
    filename_suffix: Optional[str] = None

    VALID_NAME_PATTERN: ClassVar[str] = r"^[a-zA-Z][a-zA-Z0-9_-]*$"


def is_valid_variant_name(name: str) -> bool:
    """Return whether a variant name is safe for filenames and CLI use."""
    return bool(re.fullmatch(VariantSpec.VALID_NAME_PATTERN, name))
