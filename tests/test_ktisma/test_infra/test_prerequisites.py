"""Tests for the detection of the programs and of the Python version."""

import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from ktisma.infra import prerequisites
from ktisma.infra.prerequisites import MIN_PYTHON_VERSION, SystemPrerequisiteProbe

PYPROJECT = Path(__file__).parents[3] / "pyproject.toml"


def test_minimum_version_is_the_bound_of_the_package() -> None:
    project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]
    assert project["requires-python"] == ">=" + ".".join(str(part) for part in MIN_PYTHON_VERSION)


@pytest.mark.parametrize(("version", "available"), [((3, 11, 9), False), ((3, 12, 0), True)])
def test_python_version_is_compared_with_the_minimum(
    monkeypatch: pytest.MonkeyPatch, version: tuple[int, int, int], available: bool
) -> None:
    monkeypatch.setattr(prerequisites, "sys", SimpleNamespace(version_info=version))
    assert SystemPrerequisiteProbe().check_python_version().available is available


def test_toml_support_is_found_in_the_standard_library() -> None:
    assert SystemPrerequisiteProbe().check_toml_support().available


def test_version_of_an_absent_command_is_unknown() -> None:
    assert prerequisites._get_command_version(["ktisma-absent-command"]) is None
