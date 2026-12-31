"""Location of the files of one build, below the folder of its source."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import ResolvedConfig
from .context import SourceContext, VariantSpec

TEX_ENVIRONMENT_KEY = "tex_environment"
"""Key of the build metadata that records the TeX environment of the last successful build."""

SYSTEM_TEX = "system"
"""TeX environment of a workspace that declares no TeX dependency: the TeX installation alone."""


def tex_environment(snapshot_digest: Optional[str]) -> str:
    """Return the identity of the TeX environment of a build.

    The identity is the digest of the selected snapshot of the managed TeX dependencies, or
    `SYSTEM_TEX` when the workspace declares none.
    """
    return snapshot_digest if snapshot_digest else SYSTEM_TEX


def latexmk_database(plan: "BuildDirPlan") -> Path:
    """Return the file in which latexmk records the inputs of the builds of a build directory."""
    return plan.build_dir / f"{plan.source_stem}.fdb_latexmk"


def requires_full_run(recorded: Optional[str], current: str, has_database: bool) -> bool:
    """Return whether a build reruns every step of latexmk.

    latexmk records each input of a build by its path, and a new snapshot leaves the files of the
    former one in place. Therefore, latexmk finds its recorded inputs unchanged after a change of
    snapshot, and keeps the output of the former snapshot. A build directory that holds a database
    of latexmk reruns every step when the TeX environment recorded by the last successful build
    differs from the current one, and when no build recorded one. Without a database, latexmk runs
    every step anyway.
    """
    return has_database and recorded != current


@dataclass(frozen=True)
class BuildDirPlan:
    """Paths of one build directory: the compiled PDF, the lock and the metadata."""

    build_dir: Path
    expected_pdf: Path
    lock_file: Path
    metadata_file: Path
    source_stem: str
    variant: Optional[VariantSpec] = None

    def to_dict(self) -> dict[str, object]:
        """Return the JSON form of the plan, with the name of the variant when there is one."""
        result: dict[str, object] = {
            "build_dir": str(self.build_dir),
            "expected_pdf": str(self.expected_pdf),
            "lock_file": str(self.lock_file),
            "metadata_file": str(self.metadata_file),
            "source_stem": self.source_stem,
        }
        if self.variant is not None:
            result["variant"] = self.variant.name
        return result


def plan_build_dir(
    ctx: SourceContext,
    config: ResolvedConfig,
    variant: Optional[VariantSpec] = None,
) -> BuildDirPlan:
    """Plan the build directory and expected artifact paths.

    Default pattern per roadmap:
    - <source-dir>/.ktisma_build/<stem>/
    - <source-dir>/.ktisma_build/<stem>-<variant>/ for variants
    """
    stem = ctx.source_file.stem
    out_dir_name = config.build.out_dir_name

    if variant is not None:
        dir_name = f"{stem}-{variant.name}"
    else:
        dir_name = stem

    build_dir = ctx.source_dir / out_dir_name / dir_name
    expected_pdf = build_dir / f"{stem}.pdf"
    lock_file = build_dir / ".ktisma.lock"
    metadata_file = build_dir / ".ktisma.meta.json"

    return BuildDirPlan(
        build_dir=build_dir,
        expected_pdf=expected_pdf,
        lock_file=lock_file,
        metadata_file=metadata_file,
        source_stem=stem,
        variant=variant,
    )
