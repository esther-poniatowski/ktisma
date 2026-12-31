"""Use-case that builds the entrypoints of a directory tree."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from ..domain.context import BuildRequest, SourceContext
from ..domain.engine import EngineRule
from ..domain.diagnostics import Diagnostic, DiagnosticLevel
from ..domain.errors import KtismaError
from ..domain.exit_codes import ExitCode
from ..domain.routing import RouteResolver
from .build import BuildResult, build_failure_diagnostics, execute_build
from .configuration import load_resolved_config
from .protocols import BuildServices

# Matches a document class declared outside a comment. A `%` that no backslash escapes starts a
# comment, so only plain characters and escaped characters may precede the command on its line.
_DOCUMENT_CLASS_RE = re.compile(
    r"^(?:[^%\\\n]|\\.)*?\\document(?:class|style)(?![A-Za-z])", re.MULTILINE
)


@dataclass(frozen=True)
class BatchResult:
    """Outcome of a batch, with one result per file whose build ran."""

    exit_code: ExitCode
    results: list[tuple[Path, BuildResult]] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)


def execute_batch(
    source_dir: Path,
    workspace_root: Path,
    request: BuildRequest,
    services: BuildServices,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
    root_of: Optional[Callable[[Path], Path]] = None,
) -> BatchResult:
    """Build the entrypoint .tex files of a directory tree.

    ``root_of`` returns the workspace root of the sources of a folder, so that a folder inside a
    nested workspace, whose file sets ``root = true``, builds against its own root. Without it,
    every folder takes ``workspace_root``.

    An entrypoint declares a document class and opens the environment ``document``, or bears one
    of the names that ``routing.entrypoint_names`` holds in the configuration of its folder. A
    diagnostic lists the other .tex files directly inside the directory.

    Composes the same build use-case for each entrypoint.
    batch --watch is unsupported in v1 and rejected explicitly.
    """
    diagnostics: list[Diagnostic] = []

    if request.watch:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="batch",
                code="batch-watch-unsupported",
                message="batch --watch is not supported in v1.",
            )
        )
        return BatchResult(exit_code=ExitCode.CONFIG_ERROR, diagnostics=diagnostics)

    if not services.workspace_ops.is_directory(source_dir):
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.ERROR,
                component="batch",
                code="not-a-directory",
                message=f"{source_dir} is not a directory.",
            )
        )
        return BatchResult(exit_code=ExitCode.CONFIG_ERROR, diagnostics=diagnostics)

    roots: dict[Path, Path] = {}

    def root(folder: Path) -> Path:
        if folder not in roots:
            roots[folder] = root_of(folder) if root_of is not None else workspace_root
        return roots[folder]

    tex_files, selection_diagnostics = _select_entrypoints(source_dir, root, services)
    diagnostics.extend(selection_diagnostics)
    if not tex_files:
        diagnostics.append(
            Diagnostic(
                level=DiagnosticLevel.WARNING,
                component="batch",
                code="no-tex-files",
                message=f"No batch-buildable .tex entrypoints found in {source_dir}.",
            )
        )

    results: list[tuple[Path, BuildResult]] = []
    any_failure = any(d.level == DiagnosticLevel.ERROR for d in selection_diagnostics)

    for tex_file in tex_files:
        try:
            ctx = SourceContext(
                source_file=tex_file,
                source_dir=tex_file.parent,
                workspace_root=root(tex_file.parent),
            )
            result = execute_build(
                ctx=ctx,
                request=request,
                services=services,
                route_resolvers=route_resolvers,
                engine_rules=engine_rules,
            )
            results.append((tex_file, result))
            if result.exit_code != ExitCode.SUCCESS:
                any_failure = True
        # The failure of one file is reported, and the batch continues with the other files.
        except Exception as exc:  # pylint: disable=broad-exception-caught
            diagnostics.extend(
                build_failure_diagnostics(
                    exc,
                    component="batch",
                    code="build-exception",
                    message=f"Build failed for {tex_file.name}",
                )
            )
            any_failure = True

    exit_code = ExitCode.COMPILATION_FAILURE if any_failure else ExitCode.SUCCESS
    return BatchResult(exit_code=exit_code, results=results, diagnostics=diagnostics)


def _select_entrypoints(
    source_dir: Path,
    root: Callable[[Path], Path],
    services: BuildServices,
) -> tuple[list[Path], list[Diagnostic]]:
    """Return the files that batch builds, and the diagnostics of the selection.

    A file that cannot be read and a folder whose configuration is invalid each give an error
    diagnostic, and the selection continues with the other files.
    """
    candidates = services.workspace_ops.glob_files(source_dir, "**/*.tex")
    diagnostics: list[Diagnostic] = []
    selected: set[Path] = set()
    incomplete: dict[Path, list[Path]] = {}

    for tex_file in candidates:
        try:
            source = services.source_reader.read_source(tex_file)
        except OSError as exc:
            diagnostics.append(_selection_failure(tex_file, exc))
            continue
        if source.begins_document and _DOCUMENT_CLASS_RE.search(source.preamble):
            selected.add(tex_file)
        else:
            incomplete.setdefault(tex_file.parent, []).append(tex_file)

    for folder, tex_files in incomplete.items():
        try:
            config, _ = load_resolved_config(root(folder), folder, services.config_loader)
        except KtismaError as exc:
            diagnostics.extend(exc.diagnostics)
            diagnostics.append(_selection_failure(folder, exc))
            continue
        named = [p for p in tex_files if p.stem in config.routing.entrypoint_names]
        selected.update(named)
        left_out = [p for p in tex_files if p not in named]
        if folder == source_dir and left_out:
            diagnostics.append(_left_out_files(source_dir, left_out))

    return [p for p in candidates if p in selected], diagnostics


def _selection_failure(path: Path, exc: Exception) -> Diagnostic:
    """Report a file or a folder whose entrypoints cannot be determined."""
    return Diagnostic(
        level=DiagnosticLevel.ERROR,
        component="batch",
        code="selection-failed",
        message=f"Selection of the entrypoints failed for {path}: {exc}",
    )


def _left_out_files(source_dir: Path, left_out: list[Path]) -> Diagnostic:
    """List the files directly inside the batch directory that are not entrypoints."""
    return Diagnostic(
        level=DiagnosticLevel.WARNING,
        component="batch",
        code="files-left-out",
        message=(
            f"Files of {source_dir} left out of the batch: each one lacks a document class or "
            "\\begin{document}, and 'routing.entrypoint_names' does not hold its name. To build "
            "one of them, add its name without the extension to 'routing.entrypoint_names' in "
            "ktisma.toml."
        ),
        evidence=[p.name for p in left_out],
    )
