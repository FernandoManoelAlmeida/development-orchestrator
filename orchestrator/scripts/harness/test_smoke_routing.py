#!/usr/bin/env python3
"""Tests for foreign-adapter smoke checks and bootstrap.bat."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import smoke_routing

ROOT = Path(__file__).resolve().parents[3]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _load_bootstrap():
    return _load_module(
        "hub_bootstrap",
        ROOT / "orchestrator" / "scripts" / "bootstrap.py",
    )


class ForeignAdapterTests(unittest.TestCase):
    def test_empty_foreign_folder_warns(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / ".claude").mkdir()
            errors: list[str] = []
            warnings: list[str] = []
            smoke_routing.check_host_adapter(
                root,
                {"ide": "cursor", "adapter": []},
                errors,
                warnings,
            )
            self.assertEqual(errors, [])
            self.assertTrue(any("empty adapter folder" in item for item in warnings))

    def test_foreign_folder_with_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            claude = root / ".claude"
            claude.mkdir()
            (claude / "settings.json").write_text("{}\n", encoding="utf-8")
            errors: list[str] = []
            warnings: list[str] = []
            smoke_routing.check_host_adapter(
                root,
                {"ide": "cursor", "adapter": []},
                errors,
                warnings,
            )
            self.assertTrue(any("adapter of another host still present" in item for item in errors))


class CursorSandboxClaudeTests(unittest.TestCase):
    def test_empty_claude_kept_on_cursor(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / ".claude"
            path.mkdir()
            self.assertTrue(bootstrap.keep_empty_cursor_sandbox_dir("cursor", ".claude", path))

    def test_claude_with_file_not_kept(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / ".claude"
            path.mkdir()
            (path / "settings.json").write_text("{}\n", encoding="utf-8")
            self.assertFalse(bootstrap.keep_empty_cursor_sandbox_dir("cursor", ".claude", path))


class ClonePathTests(unittest.TestCase):
    def test_relative_escape_rejected(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            with self.assertRaises(ValueError):
                bootstrap.confined_clone_path(root, "../outside")

    def test_absolute_path_rejected(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            with self.assertRaises(ValueError):
                bootstrap.confined_clone_path(root, "/tmp/abs")

    def test_repos_path_accepted(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            got = bootstrap.confined_clone_path(root, "repos/child")
            self.assertEqual(got, (root / "repos" / "child").resolve())

    def test_sync_repos_skips_escape_path(self) -> None:
        sync = _load_module(
            "hub_sync_repos",
            ROOT / "orchestrator" / "scripts" / "sync_repos" / "sync_repos.py",
        )
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self.assertIsNone(sync._confined_manifest_path(root, "../outside"))
            self.assertIsNone(sync._confined_manifest_path(root, "/tmp/abs"))
            got = sync._confined_manifest_path(root, "repos/child")
            self.assertEqual(got, (root / "repos" / "child").resolve())


class JsonSkipWriteTests(unittest.TestCase):
    def test_write_json_skips_identical_payload(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "host.json"
            data = {"ide": "cursor"}
            bootstrap.write_json(path, data)
            first = path.stat().st_mtime_ns
            bootstrap.write_json(path, data)
            self.assertEqual(path.stat().st_mtime_ns, first)


class BootstrapBatTests(unittest.TestCase):
    def test_bat_has_no_heredoc(self) -> None:
        text = (ROOT / "orchestrator" / "scripts" / "bootstrap.bat").read_text(encoding="utf-8")
        self.assertNotIn("<<", text)
        self.assertIn("bootstrap.py", text)

    def test_linked_full_hooks_fail_closed(self) -> None:
        import json

        path = ROOT / "orchestrator" / "hosts" / "hooks" / "linked_full.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        hook = data["hooks"]["beforeShellExecution"][0]
        self.assertTrue(hook.get("failClosed"))


if __name__ == "__main__":
    unittest.main()
