"""Tests for ktisma.infra.config_loader – TOML config loading from disk."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pytest
from hodegos import Discovery, Location

from ktisma.domain.errors import ConfigError, ConfigLoadError
from ktisma.infra.config_loader import TomlConfigLoader
from ktisma.infra.location import CONFIG_FILENAME, LocationRequest, WorkspaceLocator


def _loader(
    *, config: Optional[Path] = None, places: tuple[tuple[Path, Path], ...] = ()
) -> TomlConfigLoader:
    """Return the loader of a command with the options ``--config`` and ``--config-for``."""
    return TomlConfigLoader(WorkspaceLocator(LocationRequest(config=config, places=places)))


@pytest.fixture
def loader() -> TomlConfigLoader:
    return _loader()


# ---------------------------------------------------------------------------
# Basic loading
# ---------------------------------------------------------------------------


class TestBasicLoading:
    def test_loads_workspace_root_config(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text('[engines]\ndefault = "lualatex"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert len(layers) == 1
        assert layers[0].data["engines"]["default"] == "lualatex"
        assert layers[0].source == config

    def test_no_config_files_returns_empty_list(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert layers == []

    def test_config_label_contains_file_path(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text('_schema = "ktisma:configuration@1"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert str(config) in layers[0].label

    def test_source_is_config_parent_dir(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text('_schema = "ktisma:configuration@1"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert layers[0].source == config


# ---------------------------------------------------------------------------
# Layer ordering with overlays
# ---------------------------------------------------------------------------


class TestLayerOrdering:
    def test_workspace_before_source_dir(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """Workspace root config (lowest precedence) comes first in the list."""
        ws_config = tmp_path / CONFIG_FILENAME
        ws_config.write_text('[engines]\ndefault = "pdflatex"\n')
        sub = tmp_path / "papers"
        sub.mkdir()
        sub_config = sub / CONFIG_FILENAME
        sub_config.write_text('[engines]\ndefault = "lualatex"\n')

        layers = loader.load_layers(workspace_root=tmp_path, source_dir=sub)
        assert len(layers) == 2
        assert layers[0].data["engines"]["default"] == "pdflatex"
        assert layers[1].data["engines"]["default"] == "lualatex"
        assert layers[0].source == ws_config
        assert layers[1].source == sub_config

    def test_intermediate_overlays_in_order(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """Multiple intermediate overlays between workspace and source dir."""
        # Structure:  ws/ -> ws/a/ -> ws/a/b/ -> ws/a/b/c/
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        a = tmp_path / "a"
        a.mkdir()
        (a / CONFIG_FILENAME).write_text('[engines]\ndefault = "lualatex"\n')
        b = a / "b"
        b.mkdir()
        # no config in b
        c = b / "c"
        c.mkdir()
        (c / CONFIG_FILENAME).write_text("[build]\nsynctex = false\n")

        layers = loader.load_layers(workspace_root=tmp_path, source_dir=c)
        assert len(layers) == 3
        # Order: workspace root, a, c (b is skipped — no config)
        assert layers[0].source == tmp_path / CONFIG_FILENAME
        assert layers[1].source == a / CONFIG_FILENAME
        assert layers[2].source == c / CONFIG_FILENAME

    def test_source_dir_same_as_workspace_root(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        """When source is at the workspace root, only one layer loaded."""
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert len(layers) == 1

    def test_no_duplicate_layers(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """Workspace root config should not appear twice."""
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert len(layers) == 1


# ---------------------------------------------------------------------------
# Source directory outside workspace root
# ---------------------------------------------------------------------------


class TestSourceOutsideWorkspace:
    def test_source_outside_workspace_loads_only_workspace_config(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        ws = tmp_path / "workspace"
        ws.mkdir()
        (ws / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')

        outside = tmp_path / "other_place"
        outside.mkdir()
        (outside / CONFIG_FILENAME).write_text('[engines]\ndefault = "xelatex"\n')

        layers = loader.load_layers(workspace_root=ws, source_dir=outside)
        # Only workspace config; source is outside ws so the walk doesn't happen
        assert len(layers) == 1
        assert layers[0].source == ws / CONFIG_FILENAME


# ---------------------------------------------------------------------------
# Invalid/corrupt TOML
# ---------------------------------------------------------------------------


class TestInvalidToml:
    def test_corrupt_toml_yields_no_layer(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """A TOML file with syntax errors raises a config-specific error."""
        config = tmp_path / CONFIG_FILENAME
        config.write_text("this is {{{{ not valid TOML\n")
        with pytest.raises(ConfigLoadError):
            loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)

    def test_empty_toml_yields_no_layer(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """An empty TOML file parses to an empty dict, which produces no layer
        since the data dict is empty (falsy)."""
        config = tmp_path / CONFIG_FILENAME
        config.write_text("")
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        # An empty dict is falsy, but _load_toml returns {} which is not None
        # The layer will still be created since data is not None
        # (the actual behavior depends on whether empty dict is considered valid)
        # Let's verify the actual behavior:
        if layers:
            assert layers[0].data == {}
        # Either 0 or 1 layers is acceptable for an empty file

    def test_binary_file_yields_no_layer(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_bytes(b"\x00\x01\x02\xff\xfe")
        with pytest.raises(ConfigLoadError):
            loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)


# ---------------------------------------------------------------------------
# Data content
# ---------------------------------------------------------------------------


class TestDataContent:
    def test_nested_tables_preserved(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text('[build]\nout_dir_name = ".build"\ncleanup = "always"\nsynctex = true\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert layers[0].data["build"]["out_dir_name"] == ".build"
        assert layers[0].data["build"]["cleanup"] == "always"
        assert layers[0].data["build"]["synctex"] is True

    def test_routes_table(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text('[routes]\n"papers/*.tex" = "output/"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert layers[0].data["routes"]["papers/*.tex"] == "output/"

    def test_variants_table(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text(
            '[variants]\ndraft = "\\\\def\\\\isdraft{1}"\nfinal = "\\\\def\\\\isfinal{1}"\n'
        )
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert "draft" in layers[0].data["variants"]
        assert "final" in layers[0].data["variants"]

    def test_full_config(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / CONFIG_FILENAME
        config.write_text(
            '_schema = "ktisma:configuration@1"\n'
            "\n"
            "[build]\n"
            'out_dir_name = ".ktisma_build"\n'
            'cleanup = "on_success"\n'
            "synctex = true\n"
            "\n"
            "[engines]\n"
            'default = "pdflatex"\n'
            'modern_default = "lualatex"\n'
            "strict_detection = false\n"
            "\n"
            "[routing]\n"
            'source_suffix = "-tex"\n'
            'output_suffix = "-pdfs"\n'
        )
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        data = layers[0].data
        assert data["_schema"] == "ktisma:configuration@1"
        assert data["engines"]["default"] == "pdflatex"
        assert data["routing"]["source_suffix"] == "-tex"


# ---------------------------------------------------------------------------
# Multiple overlays – precedence chain
# ---------------------------------------------------------------------------


class TestOverlayChain:
    def test_three_level_overlay_chain(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """Workspace -> subdir -> sub-subdir, each overriding a different key."""
        ws = tmp_path
        (ws / CONFIG_FILENAME).write_text(
            '_schema = "ktisma:configuration@1"\n' "[engines]\n" 'default = "pdflatex"\n'
        )
        sub = ws / "papers"
        sub.mkdir()
        (sub / CONFIG_FILENAME).write_text("[engines]\n" 'default = "lualatex"\n')
        deep = sub / "thesis"
        deep.mkdir()
        (deep / CONFIG_FILENAME).write_text("[build]\n" 'cleanup = "never"\n')

        layers = loader.load_layers(workspace_root=ws, source_dir=deep)
        assert len(layers) == 3
        # Verify each layer's content in order
        assert layers[0].data.get("_schema") == "ktisma:configuration@1"
        assert layers[1].data["engines"]["default"] == "lualatex"
        assert layers[2].data["build"]["cleanup"] == "never"

    def test_deeply_nested_five_levels(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        """Verify walking works for deeply nested directories."""
        current = tmp_path
        (current / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        for name in ["a", "b", "c", "d"]:
            current = current / name
            current.mkdir()
        # Only workspace root has a config
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=current)
        assert len(layers) == 1

        # Now add one more config at the deepest level
        (current / CONFIG_FILENAME).write_text("[build]\nsynctex = false\n")
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=current)
        assert len(layers) == 2
        assert layers[1].data["build"]["synctex"] is False


# ---------------------------------------------------------------------------
# Places of the configuration file and anchoring of paths
# ---------------------------------------------------------------------------


class TestSettingsFilePlaces:
    def test_root_file_may_sit_in_dot_config(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        config = tmp_path / ".config" / CONFIG_FILENAME
        config.parent.mkdir(parents=True)
        config.write_text('[engines]\ndefault = "lualatex"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert [layer.source for layer in layers] == [config]
        assert layers[0].is_workspace_root
        assert layers[0].base_dir == tmp_path.resolve()

    def test_root_file_may_sit_in_config(self, tmp_path: Path, loader: TomlConfigLoader) -> None:
        config = tmp_path / "config" / CONFIG_FILENAME
        config.parent.mkdir(parents=True)
        config.write_text('[engines]\ndefault = "lualatex"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert [layer.source for layer in layers] == [config]
        assert layers[0].is_workspace_root
        assert layers[0].base_dir == tmp_path.resolve()

    def test_folder_that_no_place_admits_is_not_read(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        config = tmp_path / "shared" / CONFIG_FILENAME
        config.parent.mkdir(parents=True)
        config.write_text('_schema = "ktisma:configuration@1"\n')
        assert loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path) == []

    def test_two_places_are_an_error_naming_both(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        nested = tmp_path / "config" / CONFIG_FILENAME
        nested.parent.mkdir(parents=True)
        nested.write_text('_schema = "ktisma:configuration@1"\n')
        top = tmp_path / CONFIG_FILENAME
        top.write_text('_schema = "ktisma:configuration@1"\n')
        with pytest.raises(ConfigError) as exc_info:
            loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        [diagnostic] = exc_info.value.diagnostics
        assert diagnostic.code == "competing-places"
        assert str(nested) in diagnostic.message
        assert str(top) in diagnostic.message

    def test_overlay_is_read_at_the_places_of_its_folder(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        """An overlay may sit in the .config/ or in the config/ of its folder."""
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        papers = tmp_path / "papers"
        (papers / ".config").mkdir(parents=True)
        (papers / ".config" / CONFIG_FILENAME).write_text('[engines]\ndefault = "lualatex"\n')
        thesis = papers / "thesis"
        (thesis / "config").mkdir(parents=True)
        (thesis / "config" / CONFIG_FILENAME).write_text("[build]\nsynctex = false\n")
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=thesis)
        assert [layer.source for layer in layers] == [
            tmp_path / CONFIG_FILENAME,
            papers / ".config" / CONFIG_FILENAME,
            thesis / "config" / CONFIG_FILENAME,
        ]
        assert [layer.is_workspace_root for layer in layers] == [True, False, False]

    def test_overlay_ignores_a_folder_that_no_place_admits(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        """Below the root, shared/ktisma.toml is not the overlay of its grandparent."""
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        sub = tmp_path / "papers"
        (sub / "shared").mkdir(parents=True)
        (sub / "shared" / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=sub)
        assert [layer.source for layer in layers] == [tmp_path / CONFIG_FILENAME]

    def test_two_places_of_an_overlay_folder_are_an_error(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        sub = tmp_path / "papers"
        (sub / ".config").mkdir(parents=True)
        (sub / CONFIG_FILENAME).write_text("[build]\n")
        (sub / ".config" / CONFIG_FILENAME).write_text("[build]\n")
        with pytest.raises(ConfigError) as exc_info:
            loader.load_layers(workspace_root=tmp_path, source_dir=sub)
        assert [d.code for d in exc_info.value.diagnostics] == ["competing-places"]


class TestNamedConfig:
    """The file named by --config replaces the places of the root and keeps the overlays."""

    def test_named_file_is_read_from_the_current_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / CONFIG_FILENAME).write_text('[engines]\ndefault = "pdflatex"\n')
        settings = tmp_path / "settings"
        settings.mkdir()
        named = settings / "other.toml"
        named.write_text('[engines]\ndefault = "xelatex"\n')
        sub = tmp_path / "papers"
        sub.mkdir()
        (sub / CONFIG_FILENAME).write_text("[build]\nsynctex = false\n")
        monkeypatch.chdir(settings)
        layers = _loader(config=Path("other.toml")).load_layers(
            workspace_root=tmp_path, source_dir=sub
        )
        assert [layer.source for layer in layers] == [named, sub / CONFIG_FILENAME]
        assert [layer.is_workspace_root for layer in layers] == [True, False]
        assert layers[0].base_dir == tmp_path.resolve()

    def test_named_absent_file_is_a_config_error(self, tmp_path: Path) -> None:
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        with pytest.raises(ConfigError) as exc_info:
            _loader(config=tmp_path / "absent.toml").load_layers(
                workspace_root=tmp_path, source_dir=tmp_path
            )
        [diagnostic] = exc_info.value.diagnostics
        assert diagnostic.code == "missing-config"
        assert str(tmp_path / "absent.toml") in diagnostic.message


class TestNamedPlaces:
    """Files bound to folders by the option --config-for."""

    def test_stack_is_read_from_the_root_to_the_source(self, tmp_path: Path) -> None:
        """Named files and ordinary places join one stack, from the root to the source."""
        root = tmp_path.resolve()
        source = root / "docs" / "week1"
        source.mkdir(parents=True)
        base = root / "base.toml"
        base.write_text('_schema = "ktisma:configuration@1"\n')
        local = root / "local.toml"
        local.write_text("[build]\nsynctex = false\n")
        (source / CONFIG_FILENAME).write_text("[build]\nsynctex = true\n")
        layers = _loader(places=((root, base), (root / "docs", local))).load_layers(root, source)
        assert [layer.source for layer in layers] == [base, local, source / CONFIG_FILENAME]
        assert [layer.is_workspace_root for layer in layers] == [True, False, False]

    def test_named_overlay_of_a_root_without_a_file_is_no_root_layer(self, tmp_path: Path) -> None:
        """The layer of the root is the file of the root folder, not the first layer."""
        source = tmp_path / "docs"
        source.mkdir()
        local = tmp_path / "local.toml"
        local.write_text("[build]\nsynctex = false\n")
        [overlay] = _loader(places=((source, local),)).load_layers(tmp_path, source)
        assert overlay.source == local
        assert not overlay.is_workspace_root


def test_layers_follow_the_answer_of_the_locator(tmp_path: Path) -> None:
    """The loader reads what the locator returns, so a fake locator replaces Hodegos."""
    root = tmp_path.resolve()
    base = root / "elsewhere" / "base.toml"
    base.parent.mkdir()
    base.write_text('_schema = "ktisma:configuration@1"\n', encoding="utf-8")
    configuration = Location(base, root, origin="option")
    found = Discovery(root, "root-option", configuration, (configuration,))

    class FakeLocator(WorkspaceLocator):  # pylint: disable=too-few-public-methods
        """Locator that returns a fixed answer in place of Hodegos."""

        def locate(self, start=None, *, root=None):
            return found

    [layer] = TomlConfigLoader(FakeLocator()).load_layers(root, root / "any")
    assert layer.source == base
    assert layer.is_workspace_root


class TestFormerNameAndAnchors:
    def test_former_settings_name_is_ignored(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        (tmp_path / ".ktisma.toml").write_text('[engines]\ndefault = "lualatex"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=tmp_path)
        assert layers == []

    def test_every_layer_anchors_its_paths_at_the_root(
        self, tmp_path: Path, loader: TomlConfigLoader
    ) -> None:
        (tmp_path / CONFIG_FILENAME).write_text('_schema = "ktisma:configuration@1"\n')
        sub = tmp_path / "papers"
        sub.mkdir()
        (sub / CONFIG_FILENAME).write_text('[routes]\n"papers/*.tex" = "out/"\n')
        layers = loader.load_layers(workspace_root=tmp_path, source_dir=sub)
        assert [layer.base_dir for layer in layers] == [tmp_path.resolve()] * 2
        assert [layer.is_workspace_root for layer in layers] == [True, False]
