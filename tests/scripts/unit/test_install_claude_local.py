"""Unit tests for install_claude_local (mocked Claude CLI)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from conftest import icl


def _write_catalog(
    root: Path,
    *,
    name: str = "ai-plugins",
    plugins: list[str] | None = None,
) -> Path:
    catalog_dir = root / ".claude-plugin"
    catalog_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "name": name,
        "plugins": [
            {"name": plugin, "source": f"./plugins/{plugin}"}
            for plugin in (plugins if plugins is not None else ["foo", "bar"])
        ],
    }
    (catalog_dir / "marketplace.json").write_text(json.dumps(payload), encoding="utf-8")
    return root


class FakeClaude:
    def __init__(
        self,
        *,
        marketplaces: list[dict] | dict | None = None,
        plugins: list[dict] | dict | str | None = None,
        fail_specs: frozenset[str] | None = None,
    ) -> None:
        self.marketplaces = [] if marketplaces is None else marketplaces
        self.plugins = [] if plugins is None else plugins
        self.fail_specs = fail_specs or frozenset()
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> str:
        self.calls.append(args)
        if args[:3] == ["plugin", "marketplace", "list"]:
            return (
                self.marketplaces
                if isinstance(self.marketplaces, str)
                else json.dumps(self.marketplaces)
            )
        if args[:2] == ["plugin", "list"] and "--json" in args:
            return (
                self.plugins
                if isinstance(self.plugins, str)
                else json.dumps(self.plugins)
            )
        if args[:3] == ["plugin", "marketplace", "remove"]:
            name = args[3]
            if isinstance(self.marketplaces, list):
                self.marketplaces = [
                    entry for entry in self.marketplaces if entry.get("name") != name
                ]
            self.plugins = []
            return ""
        spec = args[2] if len(args) > 2 else ""
        if spec in self.fail_specs:
            raise icl.ClaudeCommandError(args, 1, f"failed {spec}")
        return "ok"

    def command_heads(self) -> list[tuple[str, ...]]:
        heads: list[tuple[str, ...]] = []
        for args in self.calls:
            if args[:3] == ["plugin", "marketplace", "list"]:
                heads.append(("marketplace", "list"))
            elif args[:3] == ["plugin", "marketplace", "remove"]:
                heads.append(("marketplace", "remove", args[3]))
            elif args[:3] == ["plugin", "marketplace", "add"]:
                heads.append(("marketplace", "add", args[3]))
            elif args[:2] == ["plugin", "list"]:
                heads.append(("plugin", "list"))
            elif args[:2] == ["plugin", "install"]:
                heads.append(("plugin", "install", args[2]))
            elif args[:2] == ["plugin", "update"]:
                heads.append(("plugin", "update", args[2]))
        return heads


def test_github_marketplace_is_removed_then_added(tmp_path: Path):
    root = _write_catalog(tmp_path)
    fake = FakeClaude(
        marketplaces=[
            {"name": "ai-plugins", "source": "github", "repo": "org/ai-plugins"}
        ]
    )
    assert icl.main(repo_root=root, run=fake) == 0
    assert fake.command_heads() == [
        ("marketplace", "list"),
        ("marketplace", "remove", "ai-plugins"),
        ("marketplace", "add", str(root)),
        ("plugin", "list"),
        ("plugin", "install", "foo@ai-plugins"),
        ("plugin", "install", "bar@ai-plugins"),
    ]


def test_local_same_path_skips_marketplace(tmp_path: Path):
    root = _write_catalog(tmp_path)
    fake = FakeClaude(
        marketplaces=[
            {
                "name": "ai-plugins",
                "source": "directory",
                "path": str(root),
            }
        ]
    )
    assert icl.main(repo_root=root, run=fake) == 0
    heads = fake.command_heads()
    assert ("marketplace", "remove", "ai-plugins") not in heads
    assert not any(h[:2] == ("marketplace", "add") for h in heads)
    assert ("plugin", "install", "foo@ai-plugins") in heads


def test_local_different_path_is_replaced(tmp_path: Path):
    root = _write_catalog(tmp_path)
    other = tmp_path / "other-clone"
    other.mkdir()
    fake = FakeClaude(
        marketplaces=[{"name": "ai-plugins", "source": "path", "path": str(other)}]
    )
    assert icl.main(repo_root=root, run=fake) == 0
    assert fake.command_heads()[1:3] == [
        ("marketplace", "remove", "ai-plugins"),
        ("marketplace", "add", str(root)),
    ]


def test_missing_marketplace_adds_only(tmp_path: Path):
    root = _write_catalog(tmp_path)
    fake = FakeClaude(marketplaces=[])
    assert icl.main(repo_root=root, run=fake) == 0
    heads = fake.command_heads()
    assert ("marketplace", "remove", "ai-plugins") not in heads
    assert ("marketplace", "add", str(root)) in heads


def test_installed_plugin_is_updated(tmp_path: Path):
    root = _write_catalog(tmp_path, plugins=["foo"])
    fake = FakeClaude(
        marketplaces=[{"name": "ai-plugins", "source": "directory", "path": str(root)}],
        plugins=[{"name": "foo", "marketplace": "ai-plugins"}],
    )
    assert icl.main(repo_root=root, run=fake) == 0
    assert ("plugin", "update", "foo@ai-plugins") in fake.command_heads()
    assert not any(h[:2] == ("plugin", "install") for h in fake.command_heads())


def test_missing_plugin_is_installed(tmp_path: Path):
    root = _write_catalog(tmp_path, plugins=["foo"])
    fake = FakeClaude(
        marketplaces=[{"name": "ai-plugins", "source": "directory", "path": str(root)}],
        plugins=[],
    )
    assert icl.main(repo_root=root, run=fake) == 0
    assert ("plugin", "install", "foo@ai-plugins") in fake.command_heads()


def test_catalog_names_come_from_marketplace_json(tmp_path: Path):
    root = _write_catalog(tmp_path, name="local-market", plugins=["alpha"])
    fake = FakeClaude()
    assert icl.main(repo_root=root, run=fake) == 0
    assert ("plugin", "install", "alpha@local-market") in fake.command_heads()
    assert not any("foo@" in h[-1] for h in fake.command_heads() if h[0] == "plugin")


def test_plugin_install_failure_continues_and_exits_1(tmp_path: Path, capsys):
    root = _write_catalog(tmp_path, plugins=["foo", "bar"])
    fake = FakeClaude(fail_specs=frozenset({"foo@ai-plugins"}))
    assert icl.main(repo_root=root, run=fake) == 1
    heads = fake.command_heads()
    assert ("plugin", "install", "foo@ai-plugins") in heads
    assert ("plugin", "install", "bar@ai-plugins") in heads
    assert "failed plugins: foo" in capsys.readouterr().err


def test_marketplace_kind_github_source_is_remote(tmp_path: Path):
    assert icl.marketplace_kind({"name": "x", "source": "github"}, tmp_path) == "remote"


def test_marketplace_kind_git_url_is_remote(tmp_path: Path):
    entry = {"name": "x", "source": "git", "url": "https://github.com/org/repo.git"}
    assert icl.marketplace_kind(entry, tmp_path) == "remote"


def test_marketplace_kind_none_is_missing(tmp_path: Path):
    assert icl.marketplace_kind(None, tmp_path) == "missing"


def test_parse_wrapped_payload():
    wrapped = icl.parse_list_payload(
        json.dumps({"marketplaces": [{"name": "ai-plugins", "source": "github"}]}),
        "marketplaces",
    )
    assert wrapped[0]["name"] == "ai-plugins"


def test_parse_keyed_payload():
    keyed = icl.parse_list_payload(
        json.dumps({"foo@ai-plugins": {"version": "1.0.0"}}),
        "plugins",
        "installed",
    )
    assert keyed == [{"version": "1.0.0", "_key": "foo@ai-plugins"}]


def test_keyed_payload_entry_counts_as_installed():
    keyed = icl.parse_list_payload(
        json.dumps({"foo@ai-plugins": {"version": "1.0.0"}}),
        "plugins",
        "installed",
    )
    assert icl.plugin_is_installed(keyed, "foo", "ai-plugins")


def test_parse_blank_output_is_empty():
    fake = FakeClaude(plugins="  \n")
    raw = fake(["plugin", "list", "--json"])
    assert icl.parse_list_payload(raw, "plugins", "installed") == []


def test_extract_json_skips_non_json_preamble():
    raw = 'warning: update available\n{"plugins": [{"name": "foo"}]}'
    assert icl.parse_list_payload(raw, "plugins") == [{"name": "foo"}]


def test_extract_json_skips_preamble_before_array():
    raw = 'notice\n[{"name": "foo"}]'
    assert icl.parse_list_payload(raw, "plugins") == [{"name": "foo"}]


def test_extract_json_without_json_raises():
    # Characterization only: main() does not catch this JSONDecodeError.
    with pytest.raises(json.JSONDecodeError, match="no JSON in claude output"):
        icl.parse_list_payload("plain text, nothing structured", "plugins")


def test_entries_from_list_of_strings_skips_blanks():
    entries = icl._entries_from(["foo", "  ", "bar"], ())
    assert [e["name"] for e in entries] == ["foo", "bar"]


@pytest.mark.parametrize("payload", ["text", 5, None, True])
def test_entries_from_non_list_non_dict_is_empty(payload):
    assert icl._entries_from(payload, ()) == []


def test_entries_from_keyed_dict_list_values():
    entries = icl._entries_from(
        {"a": [{"name": "n1"}], "b": ["n2"], "c": [], "d": [5]}, ()
    )
    assert entries == [
        {"name": "n1", "_key": "a"},
        {"name": "n2", "_key": "b"},
    ]


def test_entries_from_keyed_dict_scalar_values():
    entries = icl._entries_from({"a": True, "b": "text", "c": 5, "d": False}, ())
    assert entries == [
        {"name": "a", "_key": "a"},
        {"name": "b", "_key": "b"},
    ]


def test_entries_from_skips_dollar_prefixed_keys():
    entries = icl._entries_from({"$schema": {"x": 1}, "foo": {"v": 1}}, ())
    assert entries == [{"v": 1, "_key": "foo"}]


def test_nested_source_object_is_remote(tmp_path: Path):
    entry = icl._normalize_entry(
        {"name": "ai-plugins", "source": {"source": "github", "repo": "org/repo"}}
    )
    assert icl.marketplace_kind(entry, tmp_path) == "remote"


def test_load_catalog_missing_file(tmp_path: Path):
    with pytest.raises(SystemExit, match="missing marketplace catalog"):
        icl.load_catalog(tmp_path)


def test_run_claude_missing_binary(monkeypatch):
    monkeypatch.setattr(icl.shutil, "which", lambda _name: None)
    with pytest.raises(SystemExit, match="claude not found on PATH"):
        icl.run_claude(["plugin", "list", "--json"])


def test_run_claude_success_returns_stdout(monkeypatch):
    seen: dict = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return SimpleNamespace(returncode=0, stdout="out", stderr="warn")

    monkeypatch.setattr(icl.shutil, "which", lambda _name: "/bin/claude")
    monkeypatch.setattr(icl.subprocess, "run", fake_run)
    assert icl.run_claude(["plugin", "list"]) == "out"
    assert seen["cmd"] == ["/bin/claude", "plugin", "list"]


def test_run_claude_failure_raises_with_stderr(monkeypatch):
    monkeypatch.setattr(icl.shutil, "which", lambda _name: "/bin/claude")
    monkeypatch.setattr(
        icl.subprocess,
        "run",
        lambda *_a, **_k: SimpleNamespace(returncode=2, stdout="out", stderr="boom"),
    )
    with pytest.raises(icl.ClaudeCommandError) as excinfo:
        icl.run_claude(["plugin", "list"])
    assert excinfo.value.returncode == 2
    assert excinfo.value.stderr == "boom"
    assert "exit 2" in str(excinfo.value)


def test_run_claude_failure_falls_back_to_stdout(monkeypatch):
    monkeypatch.setattr(icl.shutil, "which", lambda _name: "/bin/claude")
    monkeypatch.setattr(
        icl.subprocess,
        "run",
        lambda *_a, **_k: SimpleNamespace(
            returncode=1, stdout="from stdout", stderr=""
        ),
    )
    with pytest.raises(icl.ClaudeCommandError) as excinfo:
        icl.run_claude(["plugin", "list"])
    assert excinfo.value.stderr == "from stdout"


def _write_raw_catalog(root: Path, payload: object) -> None:
    catalog_dir = root / ".claude-plugin"
    catalog_dir.mkdir(parents=True, exist_ok=True)
    (catalog_dir / "marketplace.json").write_text(json.dumps(payload), encoding="utf-8")


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"plugins": [{"name": "foo"}]}, "missing marketplace name"),
        ({"name": "  ", "plugins": [{"name": "foo"}]}, "missing marketplace name"),
        ({"name": "m"}, "no plugins listed"),
        ({"name": "m", "plugins": []}, "no plugins listed"),
        ({"name": "m", "plugins": ["foo"]}, "invalid plugin entry"),
        ({"name": "m", "plugins": [{"source": "./x"}]}, "plugin missing name"),
        ({"name": "m", "plugins": [{"name": " "}]}, "plugin missing name"),
    ],
)
def test_load_catalog_invalid_payload_exits(tmp_path: Path, payload, message):
    _write_raw_catalog(tmp_path, payload)
    with pytest.raises(SystemExit, match=message):
        icl.load_catalog(tmp_path)


def test_main_malformed_catalog_json_exits_1(tmp_path: Path, capsys):
    catalog_dir = tmp_path / ".claude-plugin"
    catalog_dir.mkdir()
    (catalog_dir / "marketplace.json").write_text("{not json", encoding="utf-8")
    fake = FakeClaude()
    assert icl.main(repo_root=tmp_path, run=fake) == 1
    assert "install_claude_local:" in capsys.readouterr().err
    assert fake.calls == []


@pytest.mark.parametrize(
    "failing_head", [["plugin", "marketplace", "list"], ["plugin", "list"]]
)
def test_main_listing_command_failure_exits_1(tmp_path: Path, capsys, failing_head):
    root = _write_catalog(tmp_path)
    inner = FakeClaude(
        marketplaces=[{"name": "ai-plugins", "source": "directory", "path": str(root)}]
    )

    def run(args: list[str]) -> str:
        if args[: len(failing_head)] == failing_head:
            raise icl.ClaudeCommandError(args, 3, "list broke")
        return inner(args)

    assert icl.main(repo_root=root, run=run) == 1
    err = capsys.readouterr().err
    assert "list broke" in err
    assert "failed plugins" not in err
    assert not any(
        h[0] == "plugin" and h[1] == "install" for h in inner.command_heads()
    )


def test_normalize_entry_nested_source_without_inner_source_drops_source():
    entry = icl._normalize_entry({"name": "m", "source": {"path": "/some/dir"}})
    assert entry == {"name": "m", "path": "/some/dir"}


def test_nested_directory_source_matching_repo_is_local(tmp_path: Path):
    entry = icl._normalize_entry({"name": "m", "source": {"path": str(tmp_path)}})
    assert icl.marketplace_kind(entry, tmp_path) == "local"


def test_nested_directory_source_other_path_is_remote(tmp_path: Path):
    other = tmp_path / "other"
    other.mkdir()
    entry = icl._normalize_entry({"name": "m", "source": {"path": str(other)}})
    assert icl.marketplace_kind(entry, tmp_path) == "remote"


def test_is_remote_url_scp_style():
    assert icl._is_remote_url("git@github.com:o/r.git") is True


def test_marketplace_kind_scp_url_is_remote(tmp_path: Path):
    entry = {"name": "m", "url": "git@github.com:o/r.git"}
    assert icl.marketplace_kind(entry, tmp_path) == "remote"


def test_marketplace_kind_scheme_less_host_url_defaults_remote(tmp_path: Path):
    entry = {"name": "m", "url": "github.com/x"}
    assert icl.marketplace_kind(entry, tmp_path) == "remote"


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "foo@market"},
        {"plugin": "foo", "marketplaceName": "market"},
        {"name": "foo", "sourceMarketplace": "market"},
        {"name": "foo", "marketplace": "market"},
        {"_key": "foo@market"},
        {"_key": "foo@market:user"},
        {"id": "foo@market:project"},
    ],
)
def test_plugin_is_installed_recognized_forms(entry):
    assert icl.plugin_is_installed([entry], "foo", "market") is True


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "foo", "marketplace": "other"},
        {"name": "bar", "marketplace": "market"},
        {"_key": "foo@other:user"},
        {"name": "foo"},
    ],
)
def test_plugin_is_installed_rejects_other_entries(entry):
    assert icl.plugin_is_installed([entry], "foo", "market") is False
