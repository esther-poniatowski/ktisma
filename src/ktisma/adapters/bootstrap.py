"""Composition root: supplies the infrastructure to the use-cases.

Each function is the entry point of one command, for the command line and for a Python caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from hodegos import Discovery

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
from ..infra.location import LocationRequest, WorkspaceLocator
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
from ..infra.workspace import FileWorkspaceOps
from .init import execute_init

__all__ = ["LocationRequest"]


# A wiring container holds one field per service, so its size follows the services of Ktisma.
@dataclass
class Services:  # pylint: disable=too-many-instance-attributes
    """Wired infrastructure implementations.

    All wiring of concrete infrastructure into application use-cases
    happens here in the composition root.
    """

    locator: WorkspaceLocator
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


def create_services(location: LocationRequest = LocationRequest()) -> Services:
    """Construct concrete infrastructure implementations.

    One locator holds the location options of the command, and the loader reads the files that
    this locator finds, so that the root and the layers of a command follow the same options.
    """
    locator = WorkspaceLocator(location)
    return Services(
        locator=locator,
        config_loader=TomlConfigLoader(locator),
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


def tex_install(location: LocationRequest = LocationRequest()) -> TexDependencyResult:
    """Install the declared TeX dependency closure."""
    services = create_services(location)
    root, _ = _locate_tex_workspace(services)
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


def tex_check(location: LocationRequest = LocationRequest()) -> TexDependencyResult:
    """Validate the selected TeX dependency snapshot."""
    services = create_services(location)
    root, _ = _locate_tex_workspace(services)
    return execute_tex_check(root, _tex_runtime_services(services))


def tex_inspect(location: LocationRequest = LocationRequest()) -> TexDependencyResult:
    """Inspect the selected TeX dependency snapshot."""
    services = create_services(location)
    root, _ = _locate_tex_workspace(services)
    return execute_tex_inspect(root, _tex_runtime_services(services))


def tex_resolve(
    reference: str, location: LocationRequest = LocationRequest()
) -> TexResolutionResult:
    """Resolve one declared entry point from the selected TeX snapshot."""
    services = create_services(location)
    root, _ = _locate_tex_workspace(services)
    return execute_tex_resolve(root, reference, _tex_runtime_services(services))


def build(
    source_file: Path,
    request: BuildRequest,
    location: LocationRequest = LocationRequest(),
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> BuildResult:
    """Composition root entry for the build use-case."""
    infra = create_services(location)
    ctx = _make_context(source_file, infra.locator)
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
    location: LocationRequest = LocationRequest(),
    engine_rules: Optional[list[EngineRule]] = None,
) -> EngineDecision:
    """Composition root entry for inspect engine."""
    services = create_services(location)
    ctx = _make_context(source_file, services.locator)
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
    location: LocationRequest = LocationRequest(),
    route_resolvers: Optional[list[RouteResolver]] = None,
) -> RouteDecision:
    """Composition root entry for inspect route."""
    services = create_services(location)
    ctx = _make_context(source_file, services.locator)
    return inspect_route(
        ctx,
        request,
        services.config_loader,
        services.source_reader,
        route_resolvers=route_resolvers,
    )


def clean(target: Path, location: LocationRequest = LocationRequest()) -> CleanResult:
    """Composition root entry for the clean use-case.

    A source target resolves its workspace root as ``build`` does, so that ``clean`` reads the same
    configuration layers and removes the build directory that ``build`` created. A folder target
    resolves its workspace root from that folder, so that ``clean`` refuses the configured state
    folder of that workspace.
    """
    services = create_services(location)
    resolved = target.expanduser().resolve()
    root = services.locator.root_of(resolved.parent if target.suffix == ".tex" else resolved)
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


def doctor(location: LocationRequest = LocationRequest()) -> DoctorResult:
    """Composition root entry for the doctor use-case.

    A root that does not resolve, or a file between the root and the current folder that sets a key
    of the root only, is reported among the checks instead of stopping the command. The report of
    the rule that selected the root comes from the same answer of Hodegos as the root itself.
    """
    services = create_services(location)
    try:
        root, found = _locate_tex_workspace(services)
    except ConfigError as exc:
        return execute_doctor(None, services.config_loader, services.probe, root_error=exc)
    return execute_doctor(
        root,
        services.config_loader,
        services.probe,
        root_origin=services.locator.describe(found),
    )


def init(location: LocationRequest = LocationRequest(), force: bool = False) -> int:
    """Composition root entry for ``init``: writes the wrapper script at the root of the command.

    The location options select the root only. The wrapper carries none of them, so each command
    run through the wrapper states its own options.
    """
    return execute_init(WorkspaceLocator(location).root_of(), force=force)


def batch(
    source_dir: Path,
    request: BuildRequest,
    location: LocationRequest = LocationRequest(),
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> BatchResult:
    """Composition root entry for the batch use-case.

    Each source folder resolves its own root through the locator of the command, so that a folder
    below a nested boundary builds against the root of that boundary.
    """
    infra = create_services(location)
    return execute_batch(
        source_dir=source_dir,
        workspace_root=infra.locator.root_of(source_dir.expanduser().resolve()),
        request=request,
        services=_build_services(infra, post_processor),
        route_resolvers=route_resolvers,
        engine_rules=engine_rules,
        root_of=infra.locator.root_of,
    )


def variants(
    source_file: Path,
    request: BuildRequest,
    location: LocationRequest = LocationRequest(),
    post_processor: Optional["PostProcessor"] = None,
    route_resolvers: Optional[list[RouteResolver]] = None,
    engine_rules: Optional[list[EngineRule]] = None,
) -> VariantsResult:
    """Composition root entry for the variants use-case."""
    infra = create_services(location)
    ctx = _make_context(source_file, infra.locator)
    return execute_variants(
        ctx=ctx,
        request=request,
        services=_build_services(infra, post_processor),
        route_resolvers=route_resolvers,
        engine_rules=engine_rules,
    )


def _make_context(source_file: Path, locator: WorkspaceLocator) -> SourceContext:
    """Construct a SourceContext with the workspace root of the folder of the source."""
    source_file = source_file.expanduser().resolve()
    source_dir = source_file.parent
    return SourceContext(
        source_file=source_file,
        source_dir=source_dir,
        workspace_root=locator.root_of(source_dir),
    )


def _locate_tex_workspace(services: Services) -> tuple[Path, Discovery]:
    """Resolve the root of a command that names no source, from the current folder upward.

    A file between the root and the current folder that sets a key of the root only stops the
    command, as it stops a build of a source in the current folder. Otherwise, the command would
    act on the dependencies of the root while the file of the current folder declares its own.

    Returns the real path of the root, and the answer of Hodegos that selected it.
    """
    found = services.locator.locate()
    root = found.root.resolve()
    check_root_only_keys(root, Path.cwd().resolve(), services.config_loader)
    return root, found
