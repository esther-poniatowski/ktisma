"""Interfaces that the use-cases require, and the values that cross them.

The infrastructure implements the protocols, and the composition root supplies the
implementations, so that no use-case depends on a file system, a process or latexmk.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Protocol

from ..domain.config import ConfigLayer
from ..domain.context import SourceContext, SourceInputs, VariantSpec
from ..domain.diagnostics import Diagnostic


class ConfigLoader(Protocol):
    """Access to the configuration files that apply to a source."""

    def load_layers(self, workspace_root: Path, source_dir: Path) -> list[ConfigLayer]:
        """Load config layers from workspace root to source directory.

        Returns layers ordered from lowest to highest precedence
        (workspace config first, nearest overlays last).
        """


class SourceReader(Protocol):
    """Access to the content of a source that the decisions depend on."""

    def read_source(self, source_file: Path) -> SourceInputs:
        """Read a source file and extract preamble text and magic comments."""


class LockManager(Protocol):
    """Exclusive access to a build directory, between processes."""

    def acquire(
        self,
        lock_file: Path,
        source_path: Path,
        mode: str,
    ) -> None:
        """Acquire an exclusive build lock.

        Raises LockContention if the lock cannot be acquired.
        """

    def release(self, lock_file: Path) -> None:
        """Release a previously acquired build lock."""


@dataclass(frozen=True)
class BackendResult:
    """Outcome of one run of the compilation backend.

    ``exit_code`` is -1 when the backend did not start or exceeded its time limit. ``pdf_path`` is
    ``None`` when no PDF was found.
    """

    success: bool
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    pdf_path: Optional[Path] = None
    diagnostics: list[Diagnostic] = field(default_factory=list)


@dataclass(frozen=True)
class WatchUpdate:
    """Event of a watch session: one compilation, or the end of the process when ``finished``."""

    result: BackendResult
    finished: bool = False


class WatchSession(Protocol):
    """Compilation that runs until it is stopped, and reports each new PDF."""

    def poll(self, timeout_seconds: float = 0.5) -> Optional[WatchUpdate]:
        """Wait briefly for a rebuild update or final process completion."""

    def terminate(self) -> BackendResult:
        """Terminate the active watch process and return its final status."""


class BackendRunner(Protocol):
    """Program that compiles a source, once or continuously."""

    def compile(
        self,
        source_file: Path,
        build_dir: Path,
        engine: str,
        synctex: bool,
        extra_args: Optional[list[str]] = None,
        environment: Optional[Mapping[str, str]] = None,
        force_full: bool = False,
    ) -> BackendResult:
        """Run the compilation backend and return structured results.

        With ``force_full``, the backend reruns every step of the build, even when the inputs that
        it recorded are unchanged.
        """

    def start_watch(
        self,
        source_file: Path,
        build_dir: Path,
        engine: str,
        synctex: bool,
        extra_args: Optional[list[str]] = None,
        environment: Optional[Mapping[str, str]] = None,
        force_full: bool = False,
    ) -> WatchSession:
        """Launch the backend in continuous watch mode; ``force_full`` reruns the first build."""


@dataclass(frozen=True)
class TexRuntimeCheck:
    """Result of validating the selected managed TeX snapshot."""

    texmf_root: Optional[Path] = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
    # Digest of the selected snapshot, which names the TeX environment of a build.
    digest: Optional[str] = None


class TexRuntimeVerifier(Protocol):
    """Check of the managed TeX tree before a build uses it."""

    def verify(self, workspace_root: Path) -> TexRuntimeCheck:
        """Validate the selected snapshot without fetching or installing packages."""


class Materializer(Protocol):
    """Transfer of a compiled PDF from the build directory to its destination."""

    def materialize(self, source: Path, destination: Path) -> None:
        """Copy or move a build artifact to its final destination.

        Creates parent directories as needed.
        """


class WorkspaceOps(Protocol):
    """File operations that the use-cases require."""

    def ensure_directory(self, path: Path) -> None:
        """Create a directory and any missing parents."""

    def path_exists(self, path: Path) -> bool:
        """Return whether a path exists."""

    def is_directory(self, path: Path) -> bool:
        """Return whether a path is a directory."""

    def list_directory(self, path: Path) -> list[Path]:
        """List a directory's entries."""

    def read_text(self, path: Path) -> str:
        """Read UTF-8 text from a file."""

    def read_bytes(self, path: Path) -> bytes:
        """Read the raw content of a file."""

    def write_text(self, path: Path, content: str) -> None:
        """Write UTF-8 text to a file, creating parents as needed."""

    def remove_tree(self, path: Path) -> None:
        """Recursively remove a directory tree."""

    def glob_files(self, path: Path, pattern: str) -> list[Path]:
        """Return sorted files matching a glob pattern in a directory."""


@dataclass(frozen=True)
class PrerequisiteCheck:
    """Availability of one program or capability, with its version when known."""

    name: str
    available: bool
    version: Optional[str] = None
    message: str = ""


class PrerequisiteProbe(Protocol):
    """Detection of the programs and capabilities that a build requires."""

    def check_latexmk(self) -> PrerequisiteCheck:
        """Check if latexmk is available on PATH."""

    def check_engine(self, engine: str) -> PrerequisiteCheck:
        """Check if a specific LaTeX engine is available."""

    def check_python_version(self) -> PrerequisiteCheck:
        """Check if the Python version meets minimum requirements."""

    def check_toml_support(self) -> PrerequisiteCheck:
        """Check if TOML parsing is available."""


class PostProcessor(Protocol):
    """Step that the caller adds between the copy of the PDF and the cleanup."""

    def process(
        self,
        materialized_pdf: Path,
        ctx: SourceContext,
        variant: Optional[VariantSpec] = None,
    ) -> list[Diagnostic]:
        """Run post-materialization steps before cleanup."""


@dataclass(frozen=True)
class BuildServices:
    """Bundle of protocol dependencies for build use-cases.

    Constructed once at the composition root and threaded through
    ``execute_build``, ``execute_batch``, and ``execute_variants``
    instead of passing each dependency as a separate argument.
    """

    config_loader: ConfigLoader
    source_reader: SourceReader
    lock_manager: LockManager
    backend_runner: BackendRunner
    materializer: Materializer
    prerequisite_probe: PrerequisiteProbe
    workspace_ops: WorkspaceOps
    post_processor: Optional[PostProcessor] = None
    tex_runtime_verifier: Optional[TexRuntimeVerifier] = None
