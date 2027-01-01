"""Resolution of the workspace root, and the file operations that the use-cases require."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Optional

from hodegos import LocalFileSystem

from .config_loader import TOOL, discover_configuration, opens_workspace


def resolve_workspace_root(
    cli_workspace_root: Optional[Path] = None,
    source_dir: Optional[Path] = None,
) -> Path:
    """Resolve the workspace root through Hodegos, stopping at the first answer.

    Resolution order:

    1. ``--root`` (CLI option), relative to the current folder
    2. ``KTISMA_ROOT`` environment variable, when set and not empty
    3. Nearest folder, from the start folder upward, whose ``ktisma.toml`` sets ``root = true``;
       else the outermost folder that holds ``ktisma.toml`` at one of the places of Hodegos. The
       search starts at ``source_dir`` when the command names a source, and at the current folder
       otherwise
    4. Current folder

    A root given by step 1 or 2 above a folder whose file sets ``root = true``, between the start
    and that root, stops the command with the diagnostic ``crossed-boundary``.

    The start changes step 3 only: a relative ``--root`` and a relative ``KTISMA_ROOT`` resolve
    against the current folder.

    Raises:
        ConfigError: Two places of the root hold a configuration file, or a given root crosses a
            boundary.
    """
    start = source_dir.resolve() if source_dir is not None else None
    # Hodegos reads KTISMA_ROOT and compares real paths in the check crossed-boundary; the shell
    # leaves a tilde after --root= unexpanded, so the option expands it here.
    root = cli_workspace_root.expanduser() if cli_workspace_root is not None else None
    return discover_configuration(root=root, start=start).root.resolve()


def describe_workspace_root(root: Path, cli_workspace_root: Optional[Path]) -> str:
    """Return the rule of `resolve_workspace_root` that chose ``root``, for a report to the user."""
    if cli_workspace_root is not None:
        return "given by the option --root"
    if os.environ.get(TOOL.variable):
        return f"given by the variable {TOOL.variable}"
    location = discover_configuration(root=root, start=root).configuration
    if location is None:
        return "the current folder, since no folder above it holds ktisma.toml"
    if opens_workspace(location, LocalFileSystem()):
        return f"the nearest folder whose file sets root = true: {location.path}"
    return f"the outermost folder that holds ktisma.toml: {location.path}"


class FileWorkspaceOps:
    """Filesystem implementation for build-dir creation and cleanup helpers."""

    def ensure_directory(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)

    def path_exists(self, path: Path) -> bool:
        return path.exists()

    def is_directory(self, path: Path) -> bool:
        return path.is_dir()

    def list_directory(self, path: Path) -> list[Path]:
        return list(path.iterdir())

    def read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def read_bytes(self, path: Path) -> bytes:
        return path.read_bytes()

    def write_text(self, path: Path, content: str) -> None:
        """Write UTF-8 text to a file, creating its parent folders."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def remove_tree(self, path: Path) -> None:
        shutil.rmtree(path)

    def glob_files(self, path: Path, pattern: str) -> list[Path]:
        return sorted(path.glob(pattern))
