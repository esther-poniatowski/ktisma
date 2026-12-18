"""Use-case that removes the build directories of a source, or one build directory."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..domain.build_dir import plan_build_dir
from ..domain.config import DEFAULT_STATE_DIR, state_folder
from ..domain.context import SourceContext
from ..domain.diagnostics import Diagnostic, DiagnosticLevel
from ..domain.exit_codes import ExitCode
from .configuration import load_resolved_config
from .protocols import ConfigLoader, WorkspaceOps


@dataclass(frozen=True)
class CleanResult:
    """Outcome of a cleaning, with the directories that were removed."""

    exit_code: ExitCode
    removed_dirs: list[Path] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)


def execute_clean(
    target: Path,
    workspace_root: Optional[Path],
    config_loader: ConfigLoader,
    workspace_ops: WorkspaceOps,
) -> CleanResult:
    """Clean build directories for a source file or a specific build directory.

    If target is a .tex file, removes its build directory; ``workspace_root`` must then be the root
    resolved for that source, as for ``build``, so that the same configuration applies.
    If target is a directory, removes it directly (if it looks like a ktisma build dir). Only
    build directories are removed: they are derived and the next build recreates them. A folder
    inside the state folder is never removed: the folder ``.ktisma/`` by name, and, when
    ``workspace_root`` is given, the folder that its ``state_dir`` names.
    """
    diagnostics: list[Diagnostic] = []
    removed: list[Path] = []

    if target.suffix == ".tex":
        target = target.expanduser().resolve()
        if workspace_root is None:
            raise ValueError("Cleaning a source requires the workspace root resolved for it.")

        ctx = SourceContext(
            source_file=target,
            source_dir=target.parent,
            workspace_root=workspace_root,
        )

        config, _ = load_resolved_config(ctx.workspace_root, ctx.source_dir, config_loader)

        build_plan = plan_build_dir(ctx, config)
        build_dir = build_plan.build_dir

        if workspace_ops.path_exists(build_dir):
            try:
                workspace_ops.remove_tree(build_dir)
                removed.append(build_dir)
            except OSError as exc:
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="clean",
                        code="clean-failed",
                        message=f"Failed to remove {build_dir}: {exc}",
                    )
                )
                return CleanResult(exit_code=ExitCode.INTERNAL_ERROR, diagnostics=diagnostics)

        # Also clean variant build dirs that explicitly belong to this source.
        parent = build_dir.parent
        canonical_source = _canonical_source_identity(target)
        if workspace_ops.path_exists(parent):
            for entry in workspace_ops.list_directory(parent):
                if not workspace_ops.is_directory(entry) or entry == build_dir:
                    continue
                metadata = _read_build_metadata(entry / ".ktisma.meta.json", workspace_ops)
                if metadata.get("source") != canonical_source:
                    continue
                if metadata.get("variant") is None:
                    continue
                try:
                    workspace_ops.remove_tree(entry)
                    removed.append(entry)
                except OSError as exc:
                    diagnostics.append(
                        Diagnostic(
                            level=DiagnosticLevel.WARNING,
                            component="clean",
                            code="clean-variant-failed",
                            message=f"Failed to remove variant build dir {entry}: {exc}",
                        )
                    )

        if not removed:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.INFO,
                    component="clean",
                    code="nothing-to-clean",
                    message=f"No build directories found for {target.name}.",
                )
            )

    elif workspace_ops.is_directory(target):
        lock_marker = target / ".ktisma.lock"
        parent_name = target.parent.name if target.parent else ""
        # The state folder holds the TeX snapshots that `ktisma tex install` manages; it is not a
        # build directory, so `clean` never removes a folder inside it.
        in_build_parent = parent_name.startswith(".ktisma") and parent_name != DEFAULT_STATE_DIR
        in_state_folder = workspace_root is not None and _lies_in_state_folder(
            target, workspace_root, config_loader
        )
        if not in_state_folder and (workspace_ops.path_exists(lock_marker) or in_build_parent):
            try:
                workspace_ops.remove_tree(target)
                removed.append(target)
            except OSError as exc:
                diagnostics.append(
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="clean",
                        code="clean-failed",
                        message=f"Failed to remove {target}: {exc}",
                    )
                )
                return CleanResult(exit_code=ExitCode.INTERNAL_ERROR, diagnostics=diagnostics)
        else:
            diagnostics.append(
                Diagnostic(
                    level=DiagnosticLevel.ERROR,
                    component="clean",
                    code="not-build-dir",
                    message=f"{target} does not appear to be a ktisma build directory.",
                )
            )
            return CleanResult(exit_code=ExitCode.CONFIG_ERROR, diagnostics=diagnostics)
    else:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="clean",
                code="invalid-target",
                message=f"Clean target must be a .tex file or a build directory: {target}",
            )
        )
        return CleanResult(exit_code=ExitCode.CONFIG_ERROR, diagnostics=diagnostics)

    return CleanResult(exit_code=ExitCode.SUCCESS, removed_dirs=removed, diagnostics=diagnostics)


def _lies_in_state_folder(target: Path, workspace_root: Path, config_loader: ConfigLoader) -> bool:
    """Return whether ``target`` is the state folder of the workspace or lies inside it."""
    config, _ = load_resolved_config(workspace_root, workspace_root, config_loader)
    state_root = state_folder(workspace_root, config).expanduser().resolve()
    return target.expanduser().resolve().is_relative_to(state_root)


def _read_build_metadata(metadata_file: Path, workspace_ops: WorkspaceOps) -> dict[str, object]:
    """Return the metadata of a build directory, empty when the file is absent or invalid.

    An empty result matches no source, so a directory with unreadable metadata is kept.
    """
    if not workspace_ops.path_exists(metadata_file):
        return {}
    try:
        metadata = json.loads(workspace_ops.read_text(metadata_file))
    except (OSError, ValueError):
        return {}
    return metadata if isinstance(metadata, dict) else {}


def _canonical_source_identity(source_file: Path) -> str:
    """Return the canonical source identity used by build metadata."""
    return str(source_file.expanduser().resolve())
