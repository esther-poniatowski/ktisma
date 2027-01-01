"""
Location of the workspace root and of its configuration files, answered by Hodegos for Ktisma.

Hodegos resolves the root of a command and the places of `ktisma.toml`, as its specification states
(https://github.com/esther-poniatowski/hodegos/blob/main/docs/specification.md). The ordinary places
of a folder are `ktisma.toml` in the folder, the same file in its subfolder `.config/`, and the same
file in its subfolder `config/`. Two places of one folder holding a file is an error. The option
`--config` names the file of the root, and the option `--config-for` binds a file to one folder.
Ktisma stacks one file per folder: the file of the root configures the whole workspace, and the
file of each folder below it overlays the configuration of that folder. A file that sets
`root = true` opens a workspace of its own: the search of the root stops at the folder that the
file configures, so a project nested in a larger workspace resolves to the same root as in a copy
of its own.

This module is the only one that asks Hodegos for a location. The loader reads the files that the
locator returns, and the composition root asks the locator for the root of each command.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from hodegos import (
    Discovery,
    DiscoveryError,
    FileSystem,
    LocalFileSystem,
    Location,
    NamedPlace,
    Tool,
    discover,
)

from ..domain.diagnostics import Diagnostic, DiagnosticLevel
from ..domain.errors import ConfigError, ConfigLoadError

ROOT_KEY = "root"
"""Key of a configuration file whose value `true` makes the configured folder a workspace root."""


def opens_workspace(location: Location, files: FileSystem) -> bool:
    """Return whether a configuration file sets ``root = true``, the boundary test of Ktisma.

    Hodegos calls the test on each configuration file that its search meets, and stops the search
    at the first file for which the test holds. The test reads the file through the port of
    Hodegos, so that the search reads the same files as the discovery.

    Raises:
        ConfigLoadError: The file cannot be read or does not parse as TOML.
    """
    try:
        data = tomllib.loads(files.read_text(location.path))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigLoadError(location.path, str(exc)) from exc
    return data.get(ROOT_KEY) is True


TOOL = Tool("ktisma", ("toml",), stacked=True, boundary=opens_workspace)
"""Convention of Ktisma for Hodegos: the file `ktisma.toml`, the variable `KTISMA_ROOT`, one file
stacked per folder, and the key `root` as the boundary of a workspace. The search of the root takes
the nearest folder whose file sets `root = true`, else the outermost folder holding a file."""

CONFIG_FILENAME = TOOL.file_names[0]
"""Name of the configuration file at each of the three ordinary places of a folder."""


@dataclass(frozen=True)
class LocationRequest:
    """Options of one command that locate its root and its configuration files.

    ``root`` holds the value of ``--root``, ``config`` the value of ``--config``, and ``places``
    the values of ``--config-for``, each a folder with the file that configures it. A field left
    at its default leaves the choice to ``KTISMA_ROOT`` and to the search. Every path is absolute
    or relative to the current folder. Hodegos rejects a request that gives both ``config`` and
    ``places``.
    """

    root: Optional[Path] = None
    config: Optional[Path] = None
    places: tuple[tuple[Path, Path], ...] = ()


_ORIGINS = {
    "root-option": "given by the option --root",
    "root-variable": f"given by the variable {TOOL.variable}",
    "boundary-folder": "the nearest folder whose configuration sets root = true",
    "outermost-folder": "the outermost folder that holds a configuration",
    "nearest-folder": "the nearest folder that holds a configuration",
    "current-folder": "the current folder, since no folder from the start upward holds a "
    "configuration",
}
"""Report of each rule of Hodegos that selects a root, keyed by its value of `root_origin`."""

_SOURCES = {
    "place": "found at an ordinary place of the root",
    "named-place": "named by --config-for",
    "option": "named by --config",
}
"""Report of each source of the configuration of the root, keyed by its value of `origin`."""


class WorkspaceLocator:
    """Answer every question of one command about its root and its configuration files.

    Args:
        request: Location options of the command.
        files: Port through which Hodegos reads every file; the local file system by default.
    """

    def __init__(
        self, request: LocationRequest = LocationRequest(), files: Optional[FileSystem] = None
    ) -> None:
        self._request = request
        self._places = tuple(NamedPlace(folder, file) for folder, file in request.places)
        self._files = files if files is not None else LocalFileSystem()

    def locate(self, start: Optional[Path] = None, *, root: Optional[Path] = None) -> Discovery:
        """Return the root, its configuration and the stack from the root to ``start``.

        Args:
            start: Folder where the search of the root begins, such as the folder of a source;
                the current folder by default. The start bounds the stack, whereas the options
                and a relative ``KTISMA_ROOT`` resolve against the current folder.
            root: Root already resolved for this command, which replaces the value of ``--root``.
                The loader passes it, so that the stack belongs to the root of the command.

        Raises:
            ConfigError: Hodegos rejects the request: a named file does not exist, two places of
                one folder hold a file, the request is invalid, or a given root lies above a
                folder whose file sets ``root = true`` (``crossed-boundary``). The diagnostic
                carries the code of Hodegos.
        """
        try:
            return discover(
                TOOL,
                root=root if root is not None else self._request.root,
                config=self._request.config,
                places=self._places,
                start=start,
                files=self._files,
            )
        except DiscoveryError as error:
            raise ConfigError(
                f"The configuration of Ktisma cannot be located: {error}",
                diagnostics=[
                    Diagnostic(
                        level=DiagnosticLevel.ERROR,
                        component="config",
                        code=error.code.value,
                        message=str(error),
                    )
                ],
            ) from error

    def root_of(self, start: Optional[Path] = None) -> Path:
        """Return the real path of the root that the search from ``start`` selects."""
        return self.locate(start).root.resolve()

    def describe(self, found: Discovery) -> str:
        """Return the rule that selected the root of ``found``, and the source of its file."""
        origin = _ORIGINS[found.root_origin]
        if found.configuration is None:
            return origin
        source = _SOURCES[found.configuration.origin]
        return f"{origin}; configuration {source}: {found.configuration.path}"
