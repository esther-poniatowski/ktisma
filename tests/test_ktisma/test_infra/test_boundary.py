"""Tests of the boundary of a workspace: a file that sets `root = true` opens a workspace."""

from __future__ import annotations

from pathlib import Path

import pytest

from ktisma.adapters import bootstrap
from ktisma.app.batch import execute_batch
from ktisma.app.configuration import check_root_only_keys
from ktisma.app.protocols import BuildServices
from ktisma.domain.context import BuildRequest
from ktisma.domain.errors import ConfigError, ConfigLoadError
from ktisma.domain.exit_codes import ExitCode
from ktisma.infra.config_loader import TomlConfigLoader
from ktisma.infra.location import LocationRequest, WorkspaceLocator
from ktisma.infra.source_reader import FileSourceReader

from ..test_app.test_build import (
    FakeBackendRunner,
    FakeLockManager,
    FakeMaterializer,
    FakePrerequisiteProbe,
    FakeWorkspaceOps,
)
from .test_location import _root_of

SCHEMA = '_schema = "ktisma:configuration@2"\n'
DEPENDENCY = (
    "[[tex.dependencies]]\n"
    'name = "probe"\n'
    'repository = "https://example.org/probe.git"\n'
    'commit = "0123456789abcdef0123456789abcdef01234567"\n'
    'builder = "l3build"\n'
    'provides = ["probe.sty"]\n'
)
DOCUMENT = "\\documentclass{article}\n\\begin{document}\n\\end{document}\n"


@pytest.fixture(autouse=True)
def _clear_root_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the root variables of the calling shell out of every test."""
    monkeypatch.delenv("KTISMA_ROOT", raising=False)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _nested(tmp_path: Path, *, mark: bool = True, nested_text: str = "") -> tuple[Path, Path]:
    """Write an outer workspace and a nested project, whose file sets `root = true` by default."""
    outer = tmp_path / "outer"
    nested = outer / "projects" / "nested"
    _write(outer / "config" / "ktisma.toml", SCHEMA + DEPENDENCY)
    _write(nested / "ktisma.toml", SCHEMA + ("root = true\n" if mark else "") + nested_text)
    (nested / "doc" / "tex").mkdir(parents=True)
    return outer.resolve(), nested.resolve()


class TestResolution:
    def test_a_marked_file_is_the_root_of_its_sources(self, tmp_path: Path) -> None:
        _, nested = _nested(tmp_path)
        assert _root_of(start=nested / "doc" / "tex") == nested

    def test_without_a_mark_the_outermost_folder_wins(self, tmp_path: Path) -> None:
        outer, nested = _nested(tmp_path, mark=False)
        assert _root_of(start=nested / "doc" / "tex") == outer

    def test_root_false_marks_no_boundary(self, tmp_path: Path) -> None:
        outer, nested = _nested(tmp_path, mark=False, nested_text="root = false\n")
        assert _root_of(start=nested / "doc") == outer

    def test_a_variable_above_the_boundary_is_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        outer, nested = _nested(tmp_path)
        monkeypatch.setenv("KTISMA_ROOT", str(outer))
        with pytest.raises(ConfigError) as caught:
            _root_of(start=nested / "doc")
        [diagnostic] = caught.value.diagnostics
        assert diagnostic.code == "crossed-boundary"
        assert str(nested) in diagnostic.message

    def test_a_variable_through_a_symbolic_link_is_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        outer, nested = _nested(tmp_path)
        link = tmp_path / "link"
        link.symlink_to(outer, target_is_directory=True)
        monkeypatch.setenv("KTISMA_ROOT", str(link))
        with pytest.raises(ConfigError) as caught:
            _root_of(start=nested / "doc")
        assert caught.value.diagnostics[0].code == "crossed-boundary"

    def test_an_option_naming_the_boundary_is_accepted(self, tmp_path: Path) -> None:
        _, nested = _nested(tmp_path)
        assert _root_of(root=nested, start=nested / "doc") == (nested)

    def test_a_file_that_does_not_parse_stops_the_search(self, tmp_path: Path) -> None:
        _, nested = _nested(tmp_path, mark=False, nested_text="[build\n")
        with pytest.raises(ConfigLoadError):
            _root_of(start=nested / "doc")

    def test_origin_names_the_marked_file(self, tmp_path: Path) -> None:
        _, nested = _nested(tmp_path)
        locator = WorkspaceLocator()
        origin = locator.describe(locator.locate(nested))
        assert "root = true" in origin
        assert str(nested / "ktisma.toml") in origin

    def test_origin_names_the_outermost_file(self, tmp_path: Path) -> None:
        outer, _ = _nested(tmp_path, mark=False)
        locator = WorkspaceLocator()
        assert "outermost" in locator.describe(locator.locate(outer))


class TestLayers:
    def test_layers_of_the_outer_root_load_from_inside_the_nested_project(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Reading the files of a folder checks no boundary between the current folder and it."""
        outer, nested = _nested(tmp_path)
        monkeypatch.chdir(nested / "doc")
        layers = TomlConfigLoader(WorkspaceLocator()).load_layers(outer, outer)
        assert [layer.source for layer in layers] == [outer / "config" / "ktisma.toml"]


class TestCommandsWithoutSource:
    def test_a_tex_key_between_the_root_and_the_current_folder_is_an_error(
        self, tmp_path: Path
    ) -> None:
        outer, nested = _nested(tmp_path, mark=False, nested_text=DEPENDENCY)
        with pytest.raises(ConfigError) as caught:
            check_root_only_keys(outer, nested / "doc", TomlConfigLoader(WorkspaceLocator()))
        [diagnostic] = caught.value.diagnostics
        assert diagnostic.code == "tex-dependencies-not-root"
        assert "root = true" in diagnostic.message
        assert "--root" in diagnostic.message

    def test_a_current_folder_outside_the_root_is_not_checked(self, tmp_path: Path) -> None:
        outer, _ = _nested(tmp_path, mark=False, nested_text=DEPENDENCY)
        check_root_only_keys(outer, tmp_path, TomlConfigLoader(WorkspaceLocator()))

    def test_tex_check_stops_where_a_build_stops(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _, nested = _nested(tmp_path, mark=False, nested_text=DEPENDENCY)
        monkeypatch.chdir(nested)
        with pytest.raises(ConfigError) as caught:
            bootstrap.tex_check()
        assert caught.value.diagnostics[0].code == "tex-dependencies-not-root"

    def test_tex_check_takes_the_marked_project_as_its_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _, nested = _nested(tmp_path, nested_text=DEPENDENCY)
        monkeypatch.chdir(nested / "doc")
        result = bootstrap.tex_check()
        assert [d.code for d in result.diagnostics] == ["tex-snapshot-stale"]
        assert not (tmp_path / "outer" / ".ktisma").exists()


class TestBatch:
    def test_a_nested_boundary_holds_below_an_outer_named_place(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A folder below a nested boundary builds against that boundary, under a named file."""
        outer = tmp_path / "outer"
        settings = _write(tmp_path / "settings.toml", SCHEMA + '[build]\nout_dir_name = ".outer"\n')
        _write(outer / "nested" / "ktisma.toml", SCHEMA + "root = true\n")
        _write(outer / "a" / "doc.tex", DOCUMENT)
        _write(outer / "nested" / "b" / "doc.tex", DOCUMENT)
        location = LocationRequest(places=((outer, settings),))
        services = bootstrap.create_services(location)
        backend = FakeBackendRunner()
        monkeypatch.setattr(services, "backend_runner", backend)
        monkeypatch.setattr(services, "lock_manager", FakeLockManager())
        monkeypatch.setattr(services, "materializer", FakeMaterializer())
        monkeypatch.setattr(services, "probe", FakePrerequisiteProbe())
        monkeypatch.setattr(bootstrap, "create_services", lambda _location: services)

        result = bootstrap.batch(outer, BuildRequest(), location)

        assert result.exit_code == ExitCode.SUCCESS
        build_dirs = {
            call["source_file"].parent.name: call["build_dir"] for call in backend.compile_calls
        }
        assert ".outer" in build_dirs["a"].parts
        assert ".ktisma_build" in build_dirs["b"].parts

    def test_each_source_builds_against_the_root_of_its_folder(self, tmp_path: Path) -> None:
        outer = tmp_path / "outer"
        _write(outer / "ktisma.toml", SCHEMA + '[build]\nout_dir_name = ".outer_build"\n')
        _write(outer / "nested" / "ktisma.toml", SCHEMA + "root = true\n")
        _write(outer / "a" / "doc.tex", DOCUMENT)
        _write(outer / "nested" / "b" / "doc.tex", DOCUMENT)
        backend = FakeBackendRunner()
        services = BuildServices(
            config_loader=TomlConfigLoader(WorkspaceLocator()),
            source_reader=FileSourceReader(),
            lock_manager=FakeLockManager(),
            backend_runner=backend,
            materializer=FakeMaterializer(),
            prerequisite_probe=FakePrerequisiteProbe(),
            workspace_ops=FakeWorkspaceOps(),
        )
        execute_batch(
            source_dir=outer,
            workspace_root=outer,
            request=BuildRequest(),
            services=services,
            root_of=lambda folder: _root_of(start=folder),
        )
        build_dirs = {
            call["source_file"].parent.name: call["build_dir"] for call in backend.compile_calls
        }
        assert ".outer_build" in build_dirs["a"].parts
        assert ".ktisma_build" in build_dirs["b"].parts


class TestClean:
    def test_state_folder_of_nested_project_is_kept(self, tmp_path: Path) -> None:
        _, nested = _nested(tmp_path, nested_text='state_dir = ".ktisma_state"\n')
        snapshots = nested / ".ktisma_state" / "tex-snapshots"
        snapshots.mkdir(parents=True)

        result = bootstrap.clean(snapshots)

        assert [d.code for d in result.diagnostics] == ["not-build-dir"]
        assert snapshots.is_dir()


class TestDoctor:
    def test_a_crossed_boundary_is_reported_among_the_checks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        outer, nested = _nested(tmp_path)
        monkeypatch.setenv("KTISMA_ROOT", str(outer))
        monkeypatch.chdir(nested / "doc")

        result = bootstrap.doctor()

        assert result.exit_code == ExitCode.CONFIG_ERROR
        assert "crossed-boundary" in [d.code for d in result.diagnostics]
        assert result.checks
