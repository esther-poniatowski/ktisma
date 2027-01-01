"""Tests for the CLI adapter argument parsing and dispatch."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ktisma.adapters.bootstrap import LocationRequest
from ktisma.adapters.cli import _build_parser, main
from ktisma.domain.exit_codes import ExitCode

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _StubResult:
    """Minimal stub satisfying the interface of BuildResult and friends."""

    def __init__(self, exit_code: int = 0) -> None:
        self.exit_code = exit_code
        self.diagnostics: list = []
        self.engine = None
        self.route = None
        self.build_plan = None
        self.backend_result = None
        self.produced_paths: list = []
        self.removed_dirs: list = []
        self.checks: list = []
        self.results: list = []
        self.reports: list = []
        self.record_digest = None
        self.texmf_root = None
        self.receipt = None
        self.declared_dependencies: tuple = ()
        self.resolved_entrypoints: dict = {}
        self.reference = "fixture:fixture.sty"
        self.path = None


class _StubDecision:
    """Minimal stub for EngineDecision / RouteDecision."""

    def __init__(self) -> None:
        self.diagnostics: list = []
        self.engine = "pdflatex"
        self.evidence: list = []
        self.ambiguous = False
        self.destination = Path("/tmp/out")
        self.matched_rule = None
        self.fallback = True

    def to_dict(self, *args, **kwargs) -> dict:
        return {"engine": self.engine}


# ---------------------------------------------------------------------------
# No subcommand -> error
# ---------------------------------------------------------------------------


def test_no_subcommand_returns_config_error():
    code = main([])
    assert code == ExitCode.CONFIG_ERROR


# ---------------------------------------------------------------------------
# --help exits with 0 (argparse raises SystemExit)
# ---------------------------------------------------------------------------


def test_help_flag_exits_zero():
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0


# ---------------------------------------------------------------------------
# build subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.build")
def test_build_subcommand_parses_source(mock_build):
    mock_build.return_value = _StubResult()
    code = main(["build", "main.tex"])
    assert code == ExitCode.SUCCESS
    call_kwargs = mock_build.call_args
    assert call_kwargs[1]["source_file"] == Path("main.tex")


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_engine_override(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--engine", "xelatex"])
    request = mock_build.call_args[1]["request"]
    assert request.engine_override == "xelatex"


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_watch_flag(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--watch"])
    request = mock_build.call_args[1]["request"]
    assert request.watch is True


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_dry_run(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--dry-run"])
    request = mock_build.call_args[1]["request"]
    assert request.dry_run is True


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_variant(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--variant", "print"])
    request = mock_build.call_args[1]["request"]
    assert request.variant == "print"


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_variant_payload(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--variant-payload", "\\def\\mode{print}"])
    request = mock_build.call_args[1]["request"]
    assert request.variant_payload == "\\def\\mode{print}"


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_output_dir(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--output-dir", "/tmp/out"])
    request = mock_build.call_args[1]["request"]
    assert request.output_dir_override is not None


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_output_path(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--output", "/tmp/out/custom.pdf"])
    request = mock_build.call_args[1]["request"]
    assert request.output_path_override == Path("/tmp/out/custom.pdf").resolve()


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_cleanup(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--cleanup", "on_success"])
    request = mock_build.call_args[1]["request"]
    assert request.cleanup_override == "on_success"


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_json_format(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--format", "json"])
    request = mock_build.call_args[1]["request"]
    assert request.json_output is True


@patch("ktisma.adapters.bootstrap.build")
def test_build_with_root(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "--root", "/home/user/project"])
    call_kwargs = mock_build.call_args[1]
    assert call_kwargs["location"].root == Path("/home/user/project")


@pytest.mark.parametrize(
    ("command", "bootstrap_name"),
    [("install", "tex_install"), ("check", "tex_check"), ("inspect", "tex_inspect")],
)
def test_tex_subcommands_dispatch(command, bootstrap_name):
    with patch(f"ktisma.adapters.bootstrap.{bootstrap_name}") as mock_fn:
        mock_fn.return_value = _StubResult()

        code = main(["tex", command, "--root", "/tmp/workspace", "--format", "json"])

    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args.args == (LocationRequest(root=Path("/tmp/workspace")),)


@patch("ktisma.adapters.bootstrap.tex_resolve")
def test_tex_resolve_prints_only_the_selected_path(mock_fn, capsys):
    result = _StubResult()
    result.path = Path("/tmp/snapshot/fixture.sty")
    mock_fn.return_value = result

    code = main(
        [
            "tex",
            "resolve",
            "fixture:fixture.sty",
            "--root",
            "/tmp/workspace",
        ]
    )

    assert code == ExitCode.SUCCESS
    assert capsys.readouterr().out == "/tmp/snapshot/fixture.sty\n"
    assert mock_fn.call_args.args == (
        "fixture:fixture.sty",
        LocationRequest(root=Path("/tmp/workspace")),
    )


@patch("ktisma.adapters.bootstrap.tex_resolve")
def test_tex_resolve_json_reports_the_resolution(mock_fn, capsys):
    result = _StubResult()
    result.path = Path("/tmp/snapshot/fixture.sty")
    result.record_digest = "record-digest"
    mock_fn.return_value = result

    code = main(["tex", "resolve", "fixture:fixture.sty", "--format", "json"])
    payload = json.loads(capsys.readouterr().out)

    assert code == ExitCode.SUCCESS
    assert payload == {
        "diagnostics": [],
        "exit_code": 0,
        "path": "/tmp/snapshot/fixture.sty",
        "record_digest": "record-digest",
        "reference": "fixture:fixture.sty",
    }


# ---------------------------------------------------------------------------
# inspect engine subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.inspect_engine_cmd")
def test_inspect_engine_parses_args(mock_fn):
    mock_fn.return_value = _StubDecision()
    code = main(["inspect", "engine", "main.tex"])
    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args[1]["source_file"] == Path("main.tex")


@patch("ktisma.adapters.bootstrap.inspect_engine_cmd")
def test_inspect_engine_with_override(mock_fn):
    mock_fn.return_value = _StubDecision()
    main(["inspect", "engine", "main.tex", "--engine", "lualatex"])
    request = mock_fn.call_args[1]["request"]
    assert request.engine_override == "lualatex"


@patch("ktisma.adapters.bootstrap.inspect_engine_cmd")
def test_inspect_engine_json(mock_fn):
    mock_fn.return_value = _StubDecision()
    main(["inspect", "engine", "main.tex", "--format", "json"])
    request = mock_fn.call_args[1]["request"]
    assert request.json_output is True


# ---------------------------------------------------------------------------
# inspect route subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.inspect_route_cmd")
def test_inspect_route_parses_args(mock_fn):
    mock_fn.return_value = _StubDecision()
    code = main(["inspect", "route", "main.tex"])
    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args[1]["source_file"] == Path("main.tex")


@patch("ktisma.adapters.bootstrap.inspect_route_cmd")
def test_inspect_route_with_output_dir(mock_fn):
    mock_fn.return_value = _StubDecision()
    main(["inspect", "route", "main.tex", "--output-dir", "/tmp/pdf"])
    request = mock_fn.call_args[1]["request"]
    assert request.output_dir_override is not None


@patch("ktisma.adapters.bootstrap.inspect_route_cmd")
def test_inspect_route_with_output_path(mock_fn):
    mock_fn.return_value = _StubDecision()
    main(["inspect", "route", "main.tex", "--output", "/tmp/custom.pdf"])
    request = mock_fn.call_args[1]["request"]
    assert request.output_path_override == Path("/tmp/custom.pdf").resolve()


# ---------------------------------------------------------------------------
# clean subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.clean")
def test_clean_parses_target(mock_fn):
    mock_fn.return_value = _StubResult()
    code = main(["clean", "main.tex"])
    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args[1]["target"] == Path("main.tex")


@patch("ktisma.adapters.bootstrap.clean")
def test_clean_with_root(mock_fn):
    mock_fn.return_value = _StubResult()
    main(["clean", "main.tex", "--root", "/home/user/project"])
    assert mock_fn.call_args[1]["location"].root == Path("/home/user/project")


# ---------------------------------------------------------------------------
# check-log subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.check_log")
def test_check_log_parses_paths_and_channels(mock_fn):
    mock_fn.return_value = _StubResult()

    code = main(
        [
            "check-log",
            "tex",
            "poster",
            "--build-dir",
            "work",
            "--channel",
            "layout,fit",
            "--channel",
            "banner",
        ]
    )

    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args.kwargs == {
        "source_dir": Path("tex"),
        "build_dir_name": "work",
        "stem": "poster",
        "channels": ("layout", "fit", "banner"),
    }


def test_check_log_cli_reports_planted_failure(tmp_path, capsys):
    log = tmp_path / ".ktisma_build" / "poster" / "poster.log"
    log.parent.mkdir(parents=True)
    log.write_text(
        "Overfull \\hbox (1.0pt too wide)\nOutput written on poster.pdf (1 page).\n",
        encoding="utf-8",
    )

    code = main(["check-log", str(tmp_path), "--channel", "layout"])

    captured = capsys.readouterr()
    assert code == ExitCode.COMPILATION_FAILURE
    assert "FAIL  1 x overfull hbox" in captured.out
    assert "BASELINE VIOLATED." in captured.out


def test_check_log_cli_reads_log_that_is_not_valid_utf8(tmp_path, capsys):
    log = tmp_path / ".ktisma_build" / "poster.log"
    log.parent.mkdir(parents=True)
    log.write_bytes(
        b"Overfull \\hbox (1.0pt too wide)\n\\T1/cmr/m/n/10 \xe9t\xe9\n"
        b"Output written on caf\xc3\n\xa9.pdf (1 page).\n"
    )

    code = main(["check-log", str(tmp_path)])

    captured = capsys.readouterr()
    assert code == ExitCode.COMPILATION_FAILURE
    assert "FAIL  1 x overfull hbox" in captured.out
    assert "ok    Output written on caf�" in captured.out


def test_check_log_cli_returns_contract_error_for_missing_source(tmp_path, capsys):
    code = main(["check-log", str(tmp_path / "missing")])

    captured = capsys.readouterr()
    assert code == ExitCode.CONFIG_ERROR
    assert "missing-source-dir" in captured.err


def test_check_log_cli_returns_failure_for_missing_build_directory(tmp_path, capsys):
    code = main(["check-log", str(tmp_path)])

    captured = capsys.readouterr()
    assert code == ExitCode.COMPILATION_FAILURE
    assert "missing-build-dir" in captured.err


def test_check_log_cli_returns_failure_for_missing_selected_log(tmp_path, capsys):
    (tmp_path / ".ktisma_build").mkdir()

    code = main(["check-log", str(tmp_path), "poster"])

    captured = capsys.readouterr()
    assert code == ExitCode.COMPILATION_FAILURE
    assert "missing-log" in captured.err


def test_check_log_cli_returns_success_for_clean_log(tmp_path, capsys):
    log = tmp_path / ".ktisma_build" / "poster.log"
    log.parent.mkdir(parents=True)
    log.write_text("Output written on poster.pdf (1 page).\n", encoding="utf-8")

    code = main(["check-log", str(tmp_path)])

    captured = capsys.readouterr()
    assert code == ExitCode.SUCCESS
    assert "zero baseline holds." in captured.out


# ---------------------------------------------------------------------------
# doctor subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.doctor")
def test_doctor_runs(mock_fn):
    mock_fn.return_value = _StubResult()
    code = main(["doctor"])
    assert code == ExitCode.SUCCESS


@patch("ktisma.adapters.bootstrap.doctor")
def test_doctor_with_json(mock_fn):
    result = _StubResult()
    result.checks = []
    mock_fn.return_value = result
    code = main(["doctor", "--format", "json"])
    assert code == ExitCode.SUCCESS


# ---------------------------------------------------------------------------
# batch subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.batch")
def test_batch_parses_source_dir(mock_fn):
    mock_fn.return_value = _StubResult()
    code = main(["batch", "/tmp/texfiles"])
    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args[1]["source_dir"] == Path("/tmp/texfiles")


@patch("ktisma.adapters.bootstrap.batch")
def test_batch_with_engine_and_watch(mock_fn):
    mock_fn.return_value = _StubResult()
    main(["batch", "/tmp/texfiles", "--engine", "xelatex", "--watch"])
    request = mock_fn.call_args[1]["request"]
    assert request.engine_override == "xelatex"
    assert request.watch is True


# ---------------------------------------------------------------------------
# variants subcommand
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.variants")
def test_variants_parses_source(mock_fn):
    mock_fn.return_value = _StubResult()
    code = main(["variants", "main.tex"])
    assert code == ExitCode.SUCCESS
    assert mock_fn.call_args[1]["source_file"] == Path("main.tex")


@patch("ktisma.adapters.bootstrap.variants")
def test_variants_with_engine_and_json(mock_fn):
    mock_fn.return_value = _StubResult()
    main(["variants", "main.tex", "--engine", "lualatex", "--format", "json"])
    request = mock_fn.call_args[1]["request"]
    assert request.engine_override == "lualatex"
    assert request.json_output is True


# ---------------------------------------------------------------------------
# Reserved short options: -v is --version, --verbose has no short form
# ---------------------------------------------------------------------------


@patch("ktisma.adapters.bootstrap.build")
def test_verbose_flag_accepted(mock_build):
    mock_build.return_value = _StubResult()
    code = main(["--verbose", "build", "main.tex"])
    assert code == ExitCode.SUCCESS


@pytest.mark.parametrize("flag", ["-v", "--version"])
def test_version_flag_prints_the_version(flag, capsys):
    from ktisma import __version__

    with pytest.raises(SystemExit) as exc_info:
        main([flag])
    assert exc_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"ktisma {__version__}"


@patch("ktisma.adapters.bootstrap.build")
def test_short_output_option(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "-o", "/tmp/out/doc.pdf"])
    request = mock_build.call_args[1]["request"]
    assert request.output_path_override == Path("/tmp/out/doc.pdf").resolve()


# ---------------------------------------------------------------------------
# Root and format options; the retired names are rejected
# ---------------------------------------------------------------------------

# Every command taking --root, as the arguments that precede the option.
_ROOT_COMMANDS = [
    ["build", "main.tex"],
    ["inspect", "engine", "main.tex"],
    ["inspect", "route", "main.tex"],
    ["clean", "main.tex"],
    ["doctor"],
    ["batch", "/tmp/texfiles"],
    ["variants", "main.tex"],
    ["init"],
    ["tex", "install"],
    ["tex", "check"],
    ["tex", "inspect"],
    ["tex", "resolve", "fixture:fixture.sty"],
]

# Every command taking --format.
_FORMAT_COMMANDS = [
    ["build", "main.tex"],
    ["inspect", "engine", "main.tex"],
    ["inspect", "route", "main.tex"],
    ["doctor"],
    ["batch", "/tmp/texfiles"],
    ["variants", "main.tex"],
    ["tex", "install"],
    ["tex", "check"],
    ["tex", "inspect"],
    ["tex", "resolve", "fixture:fixture.sty"],
]


@pytest.mark.parametrize("command", _ROOT_COMMANDS, ids=" ".join)
@pytest.mark.parametrize("flag", ["-r", "--root"])
def test_root_option_sets_the_workspace_root(command, flag):
    args = _build_parser().parse_args([*command, flag, "/tmp/workspace"])
    assert args.workspace_root == Path("/tmp/workspace")


@pytest.mark.parametrize("command", _FORMAT_COMMANDS, ids=" ".join)
def test_format_defaults_to_text_and_selects_json(command):
    parser = _build_parser()
    assert parser.parse_args(command).format == "text"
    assert parser.parse_args([*command, "--format", "json"]).format == "json"


@pytest.mark.parametrize("command", _ROOT_COMMANDS, ids=" ".join)
def test_retired_workspace_root_option_is_rejected(command, capsys):
    with pytest.raises(SystemExit) as exc_info:
        main([*command, "--workspace-root", "/tmp/workspace"])
    assert exc_info.value.code == ExitCode.CONFIG_ERROR
    assert "unrecognized arguments: --workspace-root" in capsys.readouterr().err


@pytest.mark.parametrize("command", _FORMAT_COMMANDS, ids=" ".join)
def test_retired_json_option_is_rejected(command, capsys):
    with pytest.raises(SystemExit) as exc_info:
        main([*command, "--json"])
    assert exc_info.value.code == ExitCode.CONFIG_ERROR
    assert "unrecognized arguments: --json" in capsys.readouterr().err


@pytest.mark.parametrize("command", [["build", "--help"], ["tex", "check", "--help"]])
def test_help_lists_only_the_current_names(command, capsys):
    with pytest.raises(SystemExit):
        main(command)
    out = capsys.readouterr().out
    assert "-r" in out and "--root PATH" in out
    assert "--format {text,json}" in out
    assert "--workspace-root" not in out
    assert "--json" not in out


@patch("ktisma.adapters.bootstrap.build")
def test_former_root_variable_is_ignored_without_warning(mock_build, capsys, monkeypatch):
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    monkeypatch.setenv("KTISMA_WORKSPACE_ROOT", "/tmp/workspace")
    mock_build.return_value = _StubResult()
    main(["build", "main.tex"])
    assert mock_build.call_args[1]["location"].root is None
    assert "KTISMA_WORKSPACE_ROOT" not in capsys.readouterr().err


# ---------------------------------------------------------------------------
# init: the wrapper script is overwritten only with --force
# ---------------------------------------------------------------------------


def test_init_creates_the_wrapper(tmp_path, capsys):
    code = main(["init", "--root", str(tmp_path)])
    assert code == ExitCode.SUCCESS
    assert (tmp_path / "scripts" / "ktisma").is_file()
    assert "KTISMA_ROOT" in (tmp_path / "scripts" / "ktisma").read_text()


def test_init_refuses_to_overwrite_an_existing_wrapper(tmp_path, capsys):
    wrapper = tmp_path / "scripts" / "ktisma"
    wrapper.parent.mkdir()
    wrapper.write_text("edited by the researcher\n")
    code = main(["init", "--root", str(tmp_path)])
    assert code == ExitCode.CONFIG_ERROR
    err = capsys.readouterr().err
    assert str(wrapper) in err
    assert "--force" in err
    assert wrapper.read_text() == "edited by the researcher\n"


def test_init_force_overwrites_an_existing_wrapper(tmp_path, capsys):
    wrapper = tmp_path / "scripts" / "ktisma"
    wrapper.parent.mkdir()
    wrapper.write_text("edited by the researcher\n")
    code = main(["init", "--root", str(tmp_path), "--force"])
    assert code == ExitCode.SUCCESS
    assert "KTISMA_ROOT" in wrapper.read_text()


def test_retired_schema_key_exits_with_status_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "ktisma.toml").write_text("schema_version = 2\n", encoding="utf-8")

    status = main(["doctor", "--root", str(tmp_path)])

    captured = capsys.readouterr()
    assert status == ExitCode.CONFIG_ERROR
    assert '_schema = "ktisma:configuration@2"' in captured.err + captured.out


# ---------------------------------------------------------------------------
# Errors that stop a command before its result
# ---------------------------------------------------------------------------


@pytest.fixture(name="source")
def fixture_source(tmp_path: Path) -> Path:
    source = tmp_path / "a.tex"
    source.write_text(
        "\\documentclass{article}\n\\begin{document}\nA\n\\end{document}\n", encoding="utf-8"
    )
    return source


def test_error_without_diagnostic_prints_its_message(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status = main(
        ["build", str(source), "--root", str(source.parent), "--variant", "absent", "--dry-run"]
    )

    captured = capsys.readouterr()
    assert status == ExitCode.CONFIG_ERROR
    assert captured.out == ""
    assert captured.err.startswith("error: [config-error] Unknown variant 'absent'")


def test_error_without_diagnostic_prints_a_json_document(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    command = ["build", str(source), "--root", str(source.parent), "--variant", "absent"]
    status = main([*command, "--dry-run", "--format", "json"])

    captured = capsys.readouterr()
    document = json.loads(captured.out)
    assert status == document["exit_code"] == ExitCode.CONFIG_ERROR
    assert [d["code"] for d in document["diagnostics"]] == ["config-error"]
    assert "Unknown variant 'absent'" in document["diagnostics"][0]["message"]
    assert captured.err == ""


def test_unreadable_configuration_prints_its_message(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (source.parent / "ktisma.toml").write_text("_schema = \n", encoding="utf-8")

    status = main(["inspect", "engine", str(source), "--root", str(source.parent)])

    assert status == ExitCode.CONFIG_ERROR
    assert "Failed to load configuration from" in capsys.readouterr().err


def test_error_with_diagnostics_prints_them_alone(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (source.parent / "ktisma.toml").write_text("schema_version = 2\n", encoding="utf-8")

    status = main(
        ["inspect", "engine", str(source), "--root", str(source.parent), "--format", "json"]
    )

    document = json.loads(capsys.readouterr().out)
    assert status == ExitCode.CONFIG_ERROR
    assert document["diagnostics"]
    assert "config-error" not in [d["code"] for d in document["diagnostics"]]


@pytest.mark.parametrize(
    "error, message", [(OSError("disk full"), "disk full"), (KeyError(), "KeyError")]
)
@patch("ktisma.adapters.bootstrap.build")
def test_unforeseen_error_prints_a_json_document(
    mock_build: MagicMock, error: Exception, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    mock_build.side_effect = error

    status = main(["build", "a.tex", "--format", "json"])

    document = json.loads(capsys.readouterr().out)
    assert status == ExitCode.INTERNAL_ERROR
    assert [(d["code"], d["message"]) for d in document["diagnostics"]] == [
        ("internal-error", message)
    ]


# ---------------------------------------------------------------------------
# --config: the configuration file of the workspace root, located with Hodegos
# ---------------------------------------------------------------------------

# Every command taking --root also takes --config and --config-for.
_CONFIG_COMMANDS = _ROOT_COMMANDS

_VALID = '_schema = "ktisma:configuration@1"\n'
"""Configuration that `ktisma inspect engine` reads with no error."""
_INVALID = "schema_version = 2\n"
"""Configuration that every command rejects, with exit status 2."""


@pytest.mark.parametrize("command", _CONFIG_COMMANDS, ids=" ".join)
@pytest.mark.parametrize("flag", ["-c", "--config"])
def test_config_option_names_the_configuration_file(command, flag):
    args = _build_parser().parse_args([*command, flag, "settings/ktisma.toml"])
    assert args.config == Path("settings/ktisma.toml")


@patch("ktisma.adapters.bootstrap.build")
def test_build_passes_the_named_config(mock_build):
    mock_build.return_value = _StubResult()
    main(["build", "main.tex", "-c", "settings/ktisma.toml"])
    assert mock_build.call_args[1]["location"].config == Path("settings/ktisma.toml")


# ---------------------------------------------------------------------------
# --config-for: a configuration file bound to one folder
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("command", _CONFIG_COMMANDS, ids=" ".join)
def test_config_for_pairs_each_folder_with_its_file(command):
    """Each occurrence of --config-for keeps its folder beside its file."""
    args = _build_parser().parse_args(
        [*command, "--config-for", ".", "base.toml", "--config-for", "docs", "local.toml"]
    )
    assert [list(pair) for pair in args.config_for] == [
        [Path("."), Path("base.toml")],
        [Path("docs"), Path("local.toml")],
    ]


def test_config_for_takes_a_folder_and_a_file(capsys):
    """An occurrence of --config-for without its file is a usage error."""
    with pytest.raises(SystemExit) as caught:
        main(["inspect", "engine", "main.tex", "--config-for", "."])
    assert caught.value.code == ExitCode.CONFIG_ERROR
    assert "argument --config-for: expected 2 arguments" in capsys.readouterr().err


def test_path_options_expand_the_home_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A tilde that the shell leaves after --option= names the home folder in every path option."""
    monkeypatch.setenv("HOME", str(tmp_path))
    args = _build_parser().parse_args(
        ["build", "main.tex", "--root=~/ws", "--config=~/base.toml"]
        + ["--config-for", "~/ws/docs", "~/local.toml"]
    )
    assert args.workspace_root == tmp_path / "ws"
    assert args.config == tmp_path / "base.toml"
    assert list(args.config_for[0]) == [tmp_path / "ws" / "docs", tmp_path / "local.toml"]


def test_config_for_selects_the_workspace_and_an_overlay_within_boundaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Named files configure the root and an overlay, and a nested boundary keeps its own file."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    for folder in ("project/docs", "project/nested", "settings"):
        Path(folder).mkdir(parents=True)
    Path("settings/base.toml").write_text(
        _VALID + '[engines]\ndefault = "xelatex"\n', encoding="utf-8"
    )
    Path("settings/local.toml").write_text('[engines]\ndefault = "lualatex"\n', encoding="utf-8")
    Path("project/nested/ktisma.toml").write_text(_VALID + "root = true\n", encoding="utf-8")
    options = ["--config-for", "project", "settings/base.toml"]
    options += ["--config-for", "project/docs", "settings/local.toml"]
    for folder, engine in [
        ("project", "xelatex"),
        ("project/docs", "lualatex"),
        ("project/nested", "pdflatex"),
    ]:
        source = Path(folder) / "main.tex"
        source.write_text("\\documentclass{article}\n", encoding="utf-8")
        assert main(["inspect", "engine", str(source), *options, "--format", "json"]) == 0
        assert json.loads(capsys.readouterr().out)["engine"] == engine


def test_config_for_names_a_boundary_and_detects_a_crossed_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A named file that sets root = true makes its folder a boundary."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    Path("nested").mkdir()
    Path("nested/main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    Path("settings.toml").write_text(_VALID + "root = true\n", encoding="utf-8")
    command = ["inspect", "engine", "nested/main.tex", "--config-for", "nested", "settings.toml"]
    assert main(command) == ExitCode.SUCCESS
    assert main([*command, "--root", "."]) == ExitCode.CONFIG_ERROR
    assert "crossed-boundary" in capsys.readouterr().err


def test_config_for_reports_a_competing_file(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A named file competes with a file at another place of its folder."""
    (source.parent / "ktisma.toml").write_text(_VALID, encoding="utf-8")
    named = source.parent / "other.toml"
    named.write_text(_VALID, encoding="utf-8")
    status = main(
        ["inspect", "engine", str(source), "--config-for", str(source.parent), str(named)]
    )
    assert status == ExitCode.CONFIG_ERROR
    assert "competing-places" in capsys.readouterr().err


def test_config_for_rejects_a_missing_file_outside_the_search(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A named file that does not exist stops the command, even outside the search."""
    status = main(["inspect", "engine", str(source), "--config-for", "other", "absent.toml"])
    assert status == ExitCode.CONFIG_ERROR
    assert "missing-config" in capsys.readouterr().err


def test_config_for_with_config_is_an_invalid_request(
    source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The options --config and --config-for exclude each other."""
    named = source.parent / "other.toml"
    named.write_text(_VALID, encoding="utf-8")
    status = main(
        ["inspect", "engine", str(source), "--config", str(named)]
        + ["--config-for", str(source.parent), str(named)]
    )
    assert status == ExitCode.CONFIG_ERROR
    assert "invalid-request" in capsys.readouterr().err


def test_named_overlay_of_a_root_without_a_file_needs_no_schema_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Only the file of the root declares `_schema`, so an overlay of a bare root may omit it."""
    monkeypatch.chdir(tmp_path)
    Path("docs").mkdir()
    Path("docs/main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    Path("local.toml").write_text('[engines]\ndefault = "lualatex"\n', encoding="utf-8")
    command = ["inspect", "engine", "docs/main.tex", "--root", "."]
    status = main([*command, "--config-for", "docs", "local.toml", "--format", "json"])
    assert status == ExitCode.SUCCESS
    assert json.loads(capsys.readouterr().out)["engine"] == "lualatex"


def test_config_selects_the_root_file_among_competing_places(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The file named by --config replaces the places of the root in the search of the root too."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    Path("config").mkdir()
    Path("ktisma.toml").write_text(_VALID, encoding="utf-8")
    Path("config/ktisma.toml").write_text(_VALID, encoding="utf-8")
    Path("main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    assert main(["inspect", "engine", "main.tex"]) == ExitCode.CONFIG_ERROR
    assert main(["inspect", "engine", "main.tex", "--config", "ktisma.toml"]) == ExitCode.SUCCESS


def test_doctor_reports_a_root_selected_through_a_named_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    Path("settings").mkdir()
    Path("settings/base.toml").write_text(_VALID, encoding="utf-8")
    main(["doctor", "--config-for", ".", "settings/base.toml", "--format", "json"])
    [message] = [
        diagnostic["message"]
        for diagnostic in json.loads(capsys.readouterr().out)["diagnostics"]
        if diagnostic["code"] == "workspace-root"
    ]
    assert "outermost folder" in message
    assert "named by --config-for" in message
    assert str(tmp_path / "settings" / "base.toml") in message


def test_init_takes_its_root_from_a_named_place_and_writes_no_option(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The location options select the root of init; the wrapper carries none of them."""
    monkeypatch.delenv("KTISMA_ROOT", raising=False)
    (tmp_path / "settings").mkdir()
    (tmp_path / "settings" / "base.toml").write_text(_VALID, encoding="utf-8")
    (tmp_path / "notes").mkdir()
    monkeypatch.chdir(tmp_path / "notes")
    code = main(["init", "--config-for", str(tmp_path), str(tmp_path / "settings/base.toml")])
    assert code == ExitCode.SUCCESS
    wrapper = (tmp_path / "scripts" / "ktisma").read_text()
    assert "--config" not in wrapper
    assert not (tmp_path / "notes" / "scripts").exists()


def test_named_config_is_read_from_the_current_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "workspace"
    (root / "settings").mkdir(parents=True)
    (root / "ktisma.toml").write_text(_INVALID, encoding="utf-8")
    (root / "settings" / "other.toml").write_text(_VALID, encoding="utf-8")
    source = root / "main.tex"
    source.write_text("\\documentclass{article}\n", encoding="utf-8")
    inspect = ["inspect", "engine", str(source), "--root", str(root)]

    assert main(inspect) == ExitCode.CONFIG_ERROR
    monkeypatch.chdir(root / "settings")
    assert main([*inspect, "--config", "other.toml"]) == ExitCode.SUCCESS
    monkeypatch.chdir(tmp_path)
    assert main([*inspect, "--config", "other.toml"]) == ExitCode.CONFIG_ERROR


def test_two_places_of_the_root_exit_with_status_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config").mkdir()
    (tmp_path / "ktisma.toml").write_text(_VALID, encoding="utf-8")
    (tmp_path / ".config" / "ktisma.toml").write_text(_VALID, encoding="utf-8")

    status = main(["doctor", "--root", str(tmp_path)])

    err = capsys.readouterr().err
    assert status == ExitCode.CONFIG_ERROR
    assert "competing-places" in err
    assert str(tmp_path / ".config" / "ktisma.toml") in err


def test_root_variable_reaches_hodegos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "ktisma.toml").write_text(_INVALID, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("KTISMA_ROOT", str(root))

    assert main(["doctor"]) == ExitCode.CONFIG_ERROR
    monkeypatch.delenv("KTISMA_ROOT")
    assert main(["doctor"]) != ExitCode.CONFIG_ERROR
