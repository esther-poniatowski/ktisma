"""Tests for ktisma.infra.workspace – workspace root resolution."""

from __future__ import annotations

from pathlib import Path

import pytest

from ktisma.domain.errors import ConfigError
from ktisma.domain.exit_codes import ExitCode
from ktisma.infra.workspace import resolve_workspace_root


@pytest.fixture(autouse=True)
def _clear_root_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the root variables of the calling shell out of every test."""
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    monkeypatch.delenv("KTISMA_WORKSPACE_ROOT", raising=False)


# ---------------------------------------------------------------------------
# 1. CLI flag takes highest precedence
# ---------------------------------------------------------------------------


class TestCliFlag:
    def test_cli_flag_returns_resolved_path(self, tmp_path: Path) -> None:
        ws = tmp_path / "my_workspace"
        ws.mkdir()
        result = resolve_workspace_root(cli_workspace_root=ws)
        assert result == ws.resolve()

    def test_cli_flag_overrides_env_var(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws_cli = tmp_path / "cli_ws"
        ws_cli.mkdir()
        ws_env = tmp_path / "env_ws"
        ws_env.mkdir()
        monkeypatch.setenv("KTISMA_ROOT", str(ws_env))
        result = resolve_workspace_root(cli_workspace_root=ws_cli)
        assert result == ws_cli.resolve()

    def test_relative_cli_flag_is_read_from_the_current_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws = tmp_path / "ws"
        ws.mkdir()
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root(cli_workspace_root=Path("ws"))
        assert result == ws.resolve()

    def test_cli_flag_expands_user(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A tilde that the shell leaves in --root=~/ws names the home folder."""
        ws = tmp_path / "ws"
        ws.mkdir()
        monkeypatch.setenv("HOME", str(tmp_path))
        result = resolve_workspace_root(cli_workspace_root=Path("~/ws"))
        assert result == ws.resolve()


# ---------------------------------------------------------------------------
# 2. Environment variable
# ---------------------------------------------------------------------------


class TestEnvVar:
    def test_env_var_used_when_no_cli_flag(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws = tmp_path / "env_ws"
        ws.mkdir()
        monkeypatch.setenv("KTISMA_ROOT", str(ws))
        result = resolve_workspace_root()
        assert result == ws.resolve()

    def test_env_var_overrides_config_ancestor(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws_env = tmp_path / "env_ws"
        ws_env.mkdir()
        source_dir = tmp_path / "project" / "src"
        source_dir.mkdir(parents=True)
        (tmp_path / "project" / "ktisma.toml").write_text("[build]\n")
        monkeypatch.setenv("KTISMA_ROOT", str(ws_env))
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == ws_env.resolve()

    def test_empty_env_var_is_ignored(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An empty string in the env var should be treated as unset."""
        monkeypatch.setenv("KTISMA_ROOT", "")
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root()
        assert result == tmp_path.resolve()

    def test_relative_env_var_is_read_from_the_current_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws = tmp_path / "env_ws"
        ws.mkdir()
        source_dir = tmp_path / "elsewhere" / "src"
        source_dir.mkdir(parents=True)
        monkeypatch.setenv("KTISMA_ROOT", "env_ws")
        monkeypatch.chdir(tmp_path)
        assert resolve_workspace_root(source_dir=source_dir) == ws.resolve()

    def test_relative_env_var_ignores_a_configured_folder_beside_the_source(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The folder of the source starts the search only, and never anchors KTISMA_ROOT."""
        ws = tmp_path / "env_ws"
        ws.mkdir()
        source_dir = tmp_path / "elsewhere" / "src"
        (source_dir / "env_ws").mkdir(parents=True)
        (source_dir / "env_ws" / "ktisma.toml").write_text("[build]\n")
        monkeypatch.setenv("KTISMA_ROOT", "env_ws")
        monkeypatch.chdir(tmp_path)
        assert resolve_workspace_root(source_dir=source_dir) == ws.resolve()


class TestRetiredEnvVar:
    """The former variable KTISMA_WORKSPACE_ROOT is retired without a fallback."""

    def test_former_variable_is_ignored(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        former = tmp_path / "former_ws"
        former.mkdir()
        monkeypatch.setenv("KTISMA_WORKSPACE_ROOT", str(former))
        monkeypatch.chdir(tmp_path)
        assert resolve_workspace_root() == tmp_path.resolve()

    def test_former_variable_is_ignored_when_new_variable_is_empty(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        former = tmp_path / "former_ws"
        former.mkdir()
        monkeypatch.setenv("KTISMA_ROOT", "")
        monkeypatch.setenv("KTISMA_WORKSPACE_ROOT", str(former))
        monkeypatch.chdir(tmp_path)
        assert resolve_workspace_root() == tmp_path.resolve()


# ---------------------------------------------------------------------------
# 3. Outermost ancestor holding a configuration file
# ---------------------------------------------------------------------------


class TestConfigAncestor:
    def test_finds_config_in_source_dir(self, tmp_path: Path) -> None:
        source_dir = tmp_path / "project"
        source_dir.mkdir()
        (source_dir / "ktisma.toml").write_text("[build]\n")
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == source_dir.resolve()

    def test_finds_config_in_ancestor_dir(self, tmp_path: Path) -> None:
        root_dir = tmp_path / "project"
        root_dir.mkdir()
        (root_dir / "ktisma.toml").write_text("[build]\n")
        source_dir = root_dir / "chapters" / "ch1"
        source_dir.mkdir(parents=True)
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == root_dir.resolve()

    def test_finds_config_in_dot_config(self, tmp_path: Path) -> None:
        root_dir = tmp_path / "project"
        (root_dir / ".config").mkdir(parents=True)
        (root_dir / ".config" / "ktisma.toml").write_text("[build]\n")
        source_dir = root_dir / "chapters"
        source_dir.mkdir()
        assert resolve_workspace_root(source_dir=source_dir) == root_dir.resolve()

    def test_finds_config_in_config_folder(self, tmp_path: Path) -> None:
        root_dir = tmp_path / "project"
        (root_dir / "config").mkdir(parents=True)
        (root_dir / "config" / "ktisma.toml").write_text("[build]\n")
        source_dir = root_dir / "chapters"
        source_dir.mkdir()
        assert resolve_workspace_root(source_dir=source_dir) == root_dir.resolve()

    def test_ignores_a_folder_that_no_place_admits(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root_dir = tmp_path / "project"
        (root_dir / "shared").mkdir(parents=True)
        (root_dir / "shared" / "ktisma.toml").write_text("[build]\n")
        source_dir = root_dir / "chapters"
        source_dir.mkdir()
        monkeypatch.chdir(tmp_path)
        assert resolve_workspace_root(source_dir=source_dir) == tmp_path.resolve()

    def test_outermost_ancestor_wins(self, tmp_path: Path) -> None:
        """When multiple ancestors hold ktisma.toml, the outermost one wins."""
        outer = tmp_path / "outer"
        inner = outer / "inner"
        deep = inner / "deep"
        deep.mkdir(parents=True)
        (outer / "ktisma.toml").write_text("[build]\n")
        (inner / "ktisma.toml").write_text("[build]\n")
        result = resolve_workspace_root(source_dir=deep)
        assert result == outer.resolve()

    def test_outermost_ancestor_wins_across_places(self, tmp_path: Path) -> None:
        outer = tmp_path / "outer"
        inner = outer / "inner"
        (outer / ".config").mkdir(parents=True)
        (outer / ".config" / "ktisma.toml").write_text("[build]\n")
        inner.mkdir()
        (inner / "ktisma.toml").write_text("[build]\n")
        result = resolve_workspace_root(source_dir=inner)
        assert result == outer.resolve()

    def test_two_places_of_the_found_root_are_a_config_error(self, tmp_path: Path) -> None:
        source_dir = tmp_path / "project"
        (source_dir / "config").mkdir(parents=True)
        (source_dir / "ktisma.toml").write_text("[build]\n")
        (source_dir / "config" / "ktisma.toml").write_text("[build]\n")
        with pytest.raises(ConfigError) as exc_info:
            resolve_workspace_root(source_dir=source_dir)
        [diagnostic] = exc_info.value.diagnostics
        assert diagnostic.code == "competing-places"
        assert exc_info.value.exit_code == ExitCode.CONFIG_ERROR

    def test_former_settings_name_is_not_recognized(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A file still named .ktisma.toml does not mark a workspace root."""
        source_dir = tmp_path / "project"
        source_dir.mkdir()
        (source_dir / ".ktisma.toml").write_text("[build]\n")
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == tmp_path.resolve()

    def test_no_config_ancestor_falls_through(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """If no ancestor holds ktisma.toml, fall through to cwd."""
        source_dir = tmp_path / "project" / "src"
        source_dir.mkdir(parents=True)
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == tmp_path.resolve()

    def test_search_starts_at_the_current_folder_without_a_source(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root_dir = tmp_path / "project"
        sub = root_dir / "sub"
        sub.mkdir(parents=True)
        (root_dir / "ktisma.toml").write_text("[build]\n")
        monkeypatch.chdir(sub)
        assert resolve_workspace_root() == root_dir.resolve()


# ---------------------------------------------------------------------------
# 4. CWD fallback
# ---------------------------------------------------------------------------


class TestCwdFallback:
    def test_cwd_when_nothing_provided(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root()
        assert result == tmp_path.resolve()

    def test_cwd_when_source_dir_has_no_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        source_dir = tmp_path / "no_config"
        source_dir.mkdir()
        result = resolve_workspace_root(source_dir=source_dir)
        assert result == tmp_path.resolve()

    def test_cwd_itself_when_the_search_from_the_source_finds_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A configured ancestor of the current folder is not searched once a source is named."""
        configured = tmp_path / "configured"
        cwd = configured / "sub"
        cwd.mkdir(parents=True)
        (configured / "ktisma.toml").write_text("[build]\n")
        source_dir = tmp_path / "elsewhere"
        source_dir.mkdir()
        monkeypatch.chdir(cwd)
        assert resolve_workspace_root(source_dir=source_dir) == cwd.resolve()


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


class TestEdgeCases:
    def test_all_options_provided_cli_wins(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cli_ws = tmp_path / "cli"
        cli_ws.mkdir()
        env_ws = tmp_path / "env"
        env_ws.mkdir()
        source_dir = tmp_path / "src"
        source_dir.mkdir()
        (source_dir / "ktisma.toml").write_text("[build]\n")
        monkeypatch.setenv("KTISMA_ROOT", str(env_ws))

        result = resolve_workspace_root(cli_workspace_root=cli_ws, source_dir=source_dir)
        assert result == cli_ws.resolve()

    def test_result_is_always_absolute(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = resolve_workspace_root()
        assert result.is_absolute()

    def test_symlinked_source_dir_resolved(self, tmp_path: Path) -> None:
        """Symlinks should be resolved to their real path."""
        real_dir = tmp_path / "real_project"
        real_dir.mkdir()
        (real_dir / "ktisma.toml").write_text("[build]\n")
        link = tmp_path / "link_project"
        link.symlink_to(real_dir)
        result = resolve_workspace_root(source_dir=link)
        assert result == real_dir.resolve()
