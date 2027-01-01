"""
Configuration files of Ktisma, read as layers from the stack that the locator returns.

The locator of `location.py` finds the file of the workspace root and the file of each folder
between the root and the source. This module parses each file and anchors its relative paths at
the workspace root.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from ..domain.config import ConfigLayer
from ..domain.errors import ConfigLoadError
from .location import WorkspaceLocator


class TomlConfigLoader:
    """Concrete ConfigLoader: reads the configuration files that the locator finds.

    Args:
        locator: Locator of the command, which holds its location options.
    """

    def __init__(self, locator: WorkspaceLocator) -> None:
        self._locator = locator

    def load_layers(self, workspace_root: Path, source_dir: Path) -> list[ConfigLayer]:
        """Load the configuration layers from the workspace root toward the source directory.

        Returns layers ordered from lowest to highest precedence: the file of the workspace root,
        then the file of each folder from the root down to ``source_dir``. The layer of the root is
        the file that configures the folder ``workspace_root``; a root without a file yields no
        such layer. Every layer anchors its relative paths at the workspace root, whatever folder
        holds it.
        """
        root = workspace_root.resolve()
        found = self._locator.locate(source_dir.resolve(), root=root)
        return [
            _load_layer(entry.path, root, is_workspace_root=entry.folder == found.root)
            for entry in found.stack
        ]


def _load_layer(path: Path, workspace_root: Path, *, is_workspace_root: bool) -> ConfigLayer:
    return ConfigLayer(
        data=_load_toml(path),
        source=path,
        base_dir=workspace_root,
        label=str(path),
        is_workspace_root=is_workspace_root,
    )


def _load_toml(path: Path) -> dict[str, Any]:
    """Load a TOML file or raise a config-specific error."""
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception as exc:
        raise ConfigLoadError(path, str(exc)) from exc


def normalize_route_paths(data: dict[str, Any]) -> None:
    """Expand ``~`` and resolve symlinks on route target paths.

    This function lives in the infrastructure layer because it performs
    filesystem I/O (``expanduser``, ``resolve``).  The application layer
    calls it on the merged config dict after the domain merge completes.
    """
    routes = data.get("routes")
    if not isinstance(routes, dict):
        return
    normalized: dict[str, str] = {}
    for pattern, target in routes.items():
        if isinstance(target, str):
            keep_trailing = target.endswith("/")
            resolved = Path(target).expanduser().resolve(strict=False)
            result = str(resolved)
            if keep_trailing and not result.endswith("/"):
                result += "/"
            normalized[pattern] = result
        else:
            normalized[pattern] = target
    data["routes"] = normalized
