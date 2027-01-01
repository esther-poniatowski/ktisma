"""Tests for ktisma.app.batch — recursive entrypoint-aware batch builds."""

from __future__ import annotations

from pathlib import Path

import pytest

from ktisma.app.batch import BatchResult, execute_batch
from ktisma.app.protocols import BuildServices
from ktisma.domain.context import BuildRequest
from ktisma.domain.diagnostics import DiagnosticLevel
from ktisma.domain.exit_codes import ExitCode
from ktisma.infra.config_loader import TomlConfigLoader
from ktisma.infra.location import WorkspaceLocator
from ktisma.infra.source_reader import FileSourceReader

from .test_build import (
    FakeBackendRunner,
    FakeConfigLoader,
    FakeLockManager,
    FakeMaterializer,
    FakePrerequisiteProbe,
    FakeWorkspaceOps,
)


def test_batch_recurses_and_only_builds_entrypoints(tmp_path: Path) -> None:
    source_dir = tmp_path / "notes-tex"
    deck_dir = source_dir / "deck"
    deck_dir.mkdir(parents=True)
    (deck_dir / "main.tex").write_text(
        "\\documentclass{beamer}\n\\begin{document}\n\\end{document}\n",
        encoding="utf-8",
    )
    (deck_dir / "section.tex").write_text("\\section{Intro}\n", encoding="utf-8")

    backend = FakeBackendRunner()
    services = BuildServices(
        config_loader=FakeConfigLoader(),
        source_reader=FileSourceReader(),
        lock_manager=FakeLockManager(),
        backend_runner=backend,
        materializer=FakeMaterializer(),
        prerequisite_probe=FakePrerequisiteProbe(),
        workspace_ops=FakeWorkspaceOps(),
    )
    result = execute_batch(
        source_dir=source_dir,
        workspace_root=tmp_path,
        request=BuildRequest(),
        services=services,
    )

    assert result.exit_code == ExitCode.SUCCESS
    assert len(result.results) == 1
    assert result.results[0][0].name == "main.tex"
    assert len(backend.compile_calls) == 1
    assert backend.compile_calls[0]["source_file"].name == "main.tex"


DOCUMENT = "\\documentclass{article}\n\\begin{document}\n\\end{document}\n"
FRAGMENT = "\\section{Intro}\n"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _batch(workspace_root: Path, source_dir: Path) -> BatchResult:
    """Run batch on real sources and real configuration files, with a fake compiler."""
    services = BuildServices(
        config_loader=TomlConfigLoader(WorkspaceLocator()),
        source_reader=FileSourceReader(),
        lock_manager=FakeLockManager(),
        backend_runner=FakeBackendRunner(),
        materializer=FakeMaterializer(),
        prerequisite_probe=FakePrerequisiteProbe(),
        workspace_ops=FakeWorkspaceOps(),
    )
    return execute_batch(
        source_dir=source_dir,
        workspace_root=workspace_root,
        request=BuildRequest(),
        services=services,
    )


def _built(result: BatchResult, source_dir: Path) -> list[str]:
    return [path.relative_to(source_dir).as_posix() for path, _ in result.results]


def _left_out(result: BatchResult) -> list[str]:
    return [
        name for d in result.diagnostics if d.code == "files-left-out" for name in d.evidence or []
    ]


def test_batch_leaves_out_and_lists_a_fragment_at_the_root(tmp_path: Path) -> None:
    source_dir = tmp_path / "notes-tex"
    _write(source_dir / "week1.tex", DOCUMENT)
    _write(source_dir / "macros.tex", FRAGMENT)
    _write(source_dir / "parts" / "intro.tex", FRAGMENT)

    result = _batch(tmp_path, source_dir)

    assert result.exit_code == ExitCode.SUCCESS
    assert _built(result, source_dir) == ["week1.tex"]
    assert _left_out(result) == ["macros.tex"]
    (diagnostic,) = result.diagnostics
    assert diagnostic.level == DiagnosticLevel.WARNING
    assert "routing.entrypoint_names" in diagnostic.message


def test_batch_lists_the_left_out_files_when_it_builds_nothing(tmp_path: Path) -> None:
    _write(tmp_path / "macros.tex", FRAGMENT)

    result = _batch(tmp_path, tmp_path)

    assert result.exit_code == ExitCode.SUCCESS
    assert [d.code for d in result.diagnostics] == ["files-left-out", "no-tex-files"]


def test_batch_builds_a_name_configured_for_the_folder(tmp_path: Path) -> None:
    """The overlay of a folder governs its files only, and its array replaces the default names."""
    source_dir = tmp_path / "notes-tex"
    _write(tmp_path / "ktisma.toml", '_schema = "ktisma:configuration@1"\n')
    _write(source_dir / "deck" / "ktisma.toml", '[routing]\nentrypoint_names = ["document"]\n')
    _write(source_dir / "deck" / "document.tex", "\\input{class}\n")
    _write(source_dir / "deck" / "main.tex", FRAGMENT)
    _write(source_dir / "document.tex", "\\input{class}\n")
    _write(source_dir / "main.tex", "\\input{class}\n")

    result = _batch(tmp_path, source_dir)

    assert _built(result, source_dir) == ["deck/document.tex", "main.tex"]
    assert _left_out(result) == ["document.tex"]


def test_batch_builds_a_declared_class_in_a_subfolder(tmp_path: Path) -> None:
    _write(tmp_path / "deck" / "talk.tex", DOCUMENT)

    result = _batch(tmp_path, tmp_path)

    assert _built(result, tmp_path) == ["deck/talk.tex"]
    assert result.diagnostics == []


@pytest.mark.parametrize(
    ("preamble", "declares_class"),
    [
        ("\\documentclass{article}\n", True),
        ("\\documentstyle{article}\n", True),
        ("  \\documentclass[a4paper]{article}\n", True),
        ("% \\documentclass{book}\n\\documentclass{article}\n", True),
        ("\\def\\rate{5\\%}\\documentclass{article}\n", True),
        ("%\\documentclass{article}\n", False),
        ("\\section{Intro} % needs \\documentclass{article}\n", False),
        ("5\\% of cases % \\documentclass{article}\n", False),
        ("\\documentclassname\n", False),
    ],
)
def test_batch_ignores_a_class_in_a_comment(
    tmp_path: Path, preamble: str, declares_class: bool
) -> None:
    _write(tmp_path / "notes.tex", f"{preamble}\\begin{{document}}\n\\end{{document}}\n")

    result = _batch(tmp_path, tmp_path)

    assert _built(result, tmp_path) == (["notes.tex"] if declares_class else [])


@pytest.mark.parametrize(
    "body",
    [
        "",
        "\\input{body}\n",
        "% \\begin{document}\n",
        "\\begin{documentation}\n",
    ],
    ids=["class-only", "body-in-another-file", "comment", "other-environment"],
)
def test_batch_leaves_out_a_class_without_a_document(tmp_path: Path, body: str) -> None:
    """A file that holds only the class is read by another one, and does not compile alone."""
    _write(tmp_path / "class.tex", "\\documentclass{article}\n" + body)
    _write(tmp_path / "main.tex", "\\documentclass{article}\n" + body)

    result = _batch(tmp_path, tmp_path)

    assert _built(result, tmp_path) == ["main.tex"]
    assert _left_out(result) == ["class.tex"]
    assert "\\begin{document}" in result.diagnostics[0].message


def test_batch_reports_an_invalid_configuration_and_builds_the_rest(tmp_path: Path) -> None:
    _write(tmp_path / "ktisma.toml", '_schema = "ktisma:configuration@1"\n')
    _write(tmp_path / "deck" / "ktisma.toml", "[routing]\nentrypoint_names = 3\n")
    _write(tmp_path / "deck" / "one.tex", FRAGMENT)
    _write(tmp_path / "deck" / "two.tex", FRAGMENT)
    _write(tmp_path / "week1.tex", DOCUMENT)

    result = _batch(tmp_path, tmp_path)

    assert result.exit_code == ExitCode.COMPILATION_FAILURE
    assert _built(result, tmp_path) == ["week1.tex"]
    failures = [d.message for d in result.diagnostics if d.code == "selection-failed"]
    assert len(failures) == 1
    assert str(tmp_path / "deck") in failures[0]


def test_batch_reports_an_unreadable_file_and_builds_the_rest(tmp_path: Path) -> None:
    _write(tmp_path / "week1.tex", DOCUMENT)
    (tmp_path / "broken.tex").symlink_to(tmp_path / "absent.tex")

    result = _batch(tmp_path, tmp_path)

    assert result.exit_code == ExitCode.COMPILATION_FAILURE
    assert _built(result, tmp_path) == ["week1.tex"]
    assert [d.code for d in result.diagnostics] == ["selection-failed"]
