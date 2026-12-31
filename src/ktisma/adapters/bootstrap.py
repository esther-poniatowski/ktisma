"""Composition root: supplies the infrastructure to the use-cases.

Each function is the entry point of one command, for the command line and for a Python caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from ..app.build import execute_build, BuildResult
from ..app.clean import execute_clean, CleanResult
from ..app.configuration import check_root_only_keys
from ..app.check_log import execute_check_log, CheckLogResult
from ..app.doctor import execute_doctor, DoctorResult
from ..app.inspect import inspect_engine, inspect_route
from ..app.batch import execute_batch, BatchResult
from ..app.variants import execute_variants, VariantsResult
from ..app.protocols import BuildServices, PostProcessor
from ..app.tex_dependencies import (
    ConfiguredTexRuntimeVerifier,
    TexDependencyResult,
    TexInstallServices,
    TexPackageBuilder,
    TexResolutionResult,
    TexRuntimeServices,
    execute_tex_check,
    execute_tex_inspect,
    execute_tex_install,
    execute_tex_resolve,
)
from ..domain.context import BuildRequest, SourceContext
from ..domain.engine import EngineDecision
from ..domain.engine import EngineRule
from ..domain.errors import ConfigError
from ..domain.routing import RouteDecision
from ..domain.routing import RouteResolver
from ..infra.config_loader import TomlConfigLoader
from ..infra.latexmk import LatexmkRunner
from ..infra.locks import FileLockManager
from ..infra.materialize import FileMaterializer
from ..infra.prerequisites import SystemPrerequisiteProbe
from ..infra.source_reader import FileSourceReader
from ..infra.tex_dependencies import (
    FileTexSnapshotStore,
    GitTexSourceFetcher,
    KpsewhichTexPathResolver,
    L3BuildTexPackageBuilder,
)
from ..infra.workspace import (
    FileWorkspaceOps,
    describe_workspace_root,
    resolve_workspace_root,
)


@dataclass
class Services:
    """Wired infrastructure implementations.

    All wiring of concrete infrastructure into application use-cases
    happens here in the composition root.
    """

    config_loader: TomlConfigLoader
    source_reader: FileSourceReader
    lock_manager: FileLockManager
    backend_runner: LatexmkRunner
    materializer: FileMaterializer
    probe: SystemPrerequisiteProbe
    workspace_ops: FileWorkspaceOps
    tex_store: FileTexSnapshotStore
    tex_source_fetcher: GitTexSourceFetcher
    tex_resolver: KpsewhichTexPathResolver
    tex_builders: Mapping[str, TexPackageBuilder]


def create_services(config: Optional[Path] = None) -> Services:
    """Construct concrete infrastructure implementations.

    ``config`` is the configuration file of the workspace root named by ``--config``.
    """
    return Services(
        config_loader=TomlConfigLoader(config),
        source_reader=FileSourceReader(),
        lock_manager=FileLockManager(),
        backend_runner=LatexmkRunner(),
        materializer=FileMaterializer(),
        probe=SystemPrerequisiteProbe(),
        workspace_ops=FileWorkspaceOps(),
        tex_store=FileTexSnapshotStore(),
        tex_source_fetcher=GitTexSourceFetcher(),
        tex_resolver=KpsewhichTexPathResolver(),
        tex_builders={"l3build": L3BuildTexPackageBuilder()},
    )


def _tex_runtime_services(services: Services) -> TexRuntimeServices:
    """Bundle the read-only services available to checks and builds."""
    return TexRuntimeServices(
        config_loader=services.config_loader,
        resolver=services.tex_resolver,
        store=services.tex_store,
        supported_builders=frozenset(services.tex_builders),
    )


def _build_services(
    services: Services,
    post_processor: Optional[PostProcessor] = None,
) -> BuildServices:
    """Bundle infrastructure services into a BuildServices container."""
    return BuildServices(
        config_loader=services.config_loader,
        source_reader=services.source_reader,
        lock_manager=services.lock_manager,
        backend_runner=services.backend_runner,
        materializer=services.materializer,
        prerequisite_probe=services.probe,
        workspace_ops=services.workspace_ops,
        post_processor=post_processor,
        tex_runtime_verifier=ConfiguredTexRuntimeVerifier(_tex_runtime_services(services)),
    )


def tex_install(
    workspace_root: Optional[Path] = None, config: Optional[Path] = None
) -> TexDependencyResult:
    """Install the declared TeX dependency closure."""
    services = create_services(config)
    root = _resolve_tex_workspace(workspace_root, services)
    runtime = _tex_runtime_services(services)
    return execute_tex_install(
        root,
        TexInstallServices(
            runtime=runtime,
            source_fetcher=services.tex_source_fetcher,
            builders=services.tex_builders,
            lock_manager=services.lock_manager,
        ),
    )


def tex_check(
    workspace_root: Optional[Path] = None, config: Optional[Path] = None
) -> TexDependencyResult:
    """Validate the selected TeX dependency snapshot."""
    services = create_services(config)
    return execute_tex_check(
        _resolve_tex_workspace(workspace_root, services), _tex_runtime_services(services)
    )


def tex_inspect(
    workspace_root: Optional[Path] = None, config: Optional[Path] = None
) -> TexDependencyResult:
    """Inspect the selected TeX dependency snapshot."""
    services = create_services(config)
    return execute_tex_inspect(
        _resolve_tex_workspace(workspace_root, services), _tex_runtime_services(services)
    )


def tex_resolve(
    reference: str, workspace_root: Optional[Path] = None, config: Optional[Path] = None
) -> TexResolutionResult:
    """Resolve one declared entry point from the selected TeX snapshot."""
    services = create_services(config)
    return execute_tex_resolve(
        _resolve_tex_workspace(workspace_root, services),
        reference,
        _tex_runtime_services(services),
    )


def build(
    source_file: Path,
    request: BuildRequest,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> BuildResult:
    """Composition root entry for the build use-case."""
    infra = create_services(config)
    ctx = _make_context(source_file, workspace_root)
    return execute_build(
        ctx=ctx,
        request=request,
        services=_build_services(infra, post_processor),
        route_resolvers=route_resolvers,
        engine_rules=engine_rules,
    )


def inspect_engine_cmd(
    source_file: Path,
    request: BuildRequest,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> EngineDecision:
    """Composition root entry for inspect engine."""
    services = create_services(config)
    ctx = _make_context(source_file, workspace_root)
    return inspect_engine(
        ctx,
        request,
        services.config_loader,
        services.source_reader,
        engine_rules=engine_rules,
    )


def inspect_route_cmd(
    source_file: Path,
    request: BuildRequest,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
) -> RouteDecision:
    """Composition root entry for inspect route."""
    services = create_services(config)
    ctx = _make_context(source_file, workspace_root)
    return inspect_route(
        ctx,
        request,
        services.config_loader,
        services.source_reader,
        route_resolvers=route_resolvers,
    )


def clean(
    target: Path,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
) -> CleanResult:
    """Composition root entry for the clean use-case.

    A source target resolves its workspace root as ``build`` does, so that ``clean`` reads the same
    configuration layers and removes the build directory that ``build`` created. A folder target
    resolves its workspace root from that folder, so that ``clean`` refuses the configured state
    folder of that workspace.
    """
    services = create_services(config)
    resolved = target.expanduser().resolve()
    root = resolve_workspace_root(
        cli_workspace_root=workspace_root,
        source_dir=resolved.parent if target.suffix == ".tex" else resolved,
    )
    return execute_clean(target, root, services.config_loader, services.workspace_ops)


def check_log(
    source_dir: Path,
    build_dir_name: str = ".ktisma_build",
    stem: str | None = None,
    channels: tuple[str, ...] = (),
) -> CheckLogResult:
    """Composition root entry for the build-log check use case."""
    services = create_services()
    return execute_check_log(
        source_dir=source_dir,
        build_dir_name=build_dir_name,
        stem=stem,
        channels=channels,
        workspace_ops=services.workspace_ops,
    )


def doctor(
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
) -> DoctorResult:
    """Composition root entry for the doctor use-case.

    A root that does not resolve, or a file between the root and the current folder that sets a key
    of the root only, is reported among the checks instead of stopping the command.
    """
    services = create_services(config)
    try:
        root = _resolve_tex_workspace(workspace_root, services)
    except ConfigError as exc:
        return execute_doctor(None, services.config_loader, services.probe, root_error=exc)
    return execute_doctor(
        root,
        services.config_loader,
        services.probe,
        root_origin=describe_workspace_root(root, workspace_root),
    )


def batch(
    source_dir: Path,
    request: BuildRequest,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> BatchResult:
    """Composition root entry for the batch use-case."""
    infra = create_services(config)
    ws = resolve_workspace_root(
        cli_workspace_root=workspace_root, source_dir=source_dir.expanduser().resolve()
    )
    return execute_batch(
        source_dir=source_dir,
        workspace_root=ws,
        request=request,
        services=_build_services(infra, post_processor),
        route_resolvers=route_resolvers,
        engine_rules=engine_rules,
        root_of=lambda folder: resolve_workspace_root(
            cli_workspace_root=workspace_root, source_dir=folder.expanduser().resolve()
        ),
    )


def variants(
    source_file: Path,
    request: BuildRequest,
    workspace_root: Optional[Path] = None,
    config: Optional[Path] = None,
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> VariantsResult:
    """Composition root entry for the variants use-case."""
    infra = create_services(config)
    ctx = _make_context(source_file, workspace_root)
    return execute_variants(
        ctx=ctx,
        request=request,
        services=_build_services(infra, post_processor),
        route_resolvers=route_resolvers,
        engine_rules=engine_rules,
    )


def _make_context(
    source_file: Path,
    cli_workspace_root: Optional[Path],
) -> SourceContext:
    """Construct a SourceContext with resolved workspace root."""
    source_file = source_file.expanduser().resolve()
    source_dir = source_file.parent

    workspace_root = resolve_workspace_root(
        cli_workspace_root=cli_workspace_root,
        source_dir=source_dir,
    )

    return SourceContext(
        source_file=source_file,
        source_dir=source_dir,
        workspace_root=workspace_root,
    )


def _resolve_tex_workspace(workspace_root: Optional[Path], services: Services) -> Path:
    """Resolve the root of a command that names no source, from the current folder upward.

    A file between the root and the current folder that sets a key of the root only stops the
    command, as it stops a build of a source in the current folder. Otherwise, the command would
    act on the dependencies of the root while the file of the current folder declares its own.
    """
    root = resolve_workspace_root(cli_workspace_root=workspace_root)
    check_root_only_keys(root, Path.cwd().resolve(), services.config_loader)
    return root
