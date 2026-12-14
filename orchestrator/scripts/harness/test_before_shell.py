#!/usr/bin/env python3
"""Tests for before_shell force-push and clone-path policy."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import before_shell


def _hub(tmp: Path, repos: list[dict]) -> Path:
    (tmp / "AGENTS.md").write_text("# hub\n", encoding="utf-8")
    setting = tmp / "setting"
    setting.mkdir()
    (setting / "repos.manifest.json").write_text(
        json.dumps({"repos": repos}, indent=2) + "\n",
        encoding="utf-8",
    )
    (setting / "routing.json").write_text(
        json.dumps({"children": [], "proxy_groups": [], "hub_owned_repos": []}) + "\n",
        encoding="utf-8",
    )
    return tmp


class ForcePushTests(unittest.TestCase):
    def test_plain_force_denied(self) -> None:
        result = before_shell.evaluate("git push --force origin master", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_env_prefix_force_denied(self) -> None:
        result = before_shell.evaluate("FOO=1 git push --force", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_git_config_flag_force_denied(self) -> None:
        result = before_shell.evaluate("git -c foo=bar push --force", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_force_with_lease_denied(self) -> None:
        result = before_shell.evaluate("git push --force-with-lease", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_normal_push_allowed(self) -> None:
        result = before_shell.evaluate("git push origin master", "/tmp")
        self.assertEqual(result["permission"], "allow")

    def test_plus_refspec_denied(self) -> None:
        result = before_shell.evaluate("git push +HEAD:master", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_command_git_force_denied(self) -> None:
        result = before_shell.evaluate("command git push --force", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_git_exe_force_denied(self) -> None:
        result = before_shell.evaluate("git.exe push --force", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_path_git_force_denied(self) -> None:
        result = before_shell.evaluate("/usr/bin/git push --force", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_force_if_includes_with_force_denied(self) -> None:
        result = before_shell.evaluate("git push --force --force-if-includes", "/tmp")
        self.assertEqual(result["permission"], "ask")

    def test_force_if_includes_alone_allowed(self) -> None:
        result = before_shell.evaluate("git push --force-if-includes", "/tmp")
        self.assertEqual(result["permission"], "allow")


class ClonePathTests(unittest.TestCase):
    def test_git_add_manifest_path_denied(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _hub(
                Path(raw),
                [
                    {
                        "id": "content-repo",
                        "url": "https://example.invalid/content.git",
                        "path": "repos/conteudo",
                        "description": "content",
                    }
                ],
            )
            result = before_shell.evaluate("git add repos/conteudo/file.md", str(root))
            self.assertEqual(result["permission"], "deny")

    def test_git_add_id_folder_not_enough_when_path_differs(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _hub(
                Path(raw),
                [
                    {
                        "id": "content-repo",
                        "url": "https://example.invalid/content.git",
                        "path": "repos/conteudo",
                        "description": "content",
                    }
                ],
            )
            result = before_shell.evaluate("git add repos/content-repo/file.md", str(root))
            self.assertEqual(result["permission"], "allow")

    def test_empty_manifest_git_add_repos_denied(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _hub(Path(raw), [])
            result = before_shell.evaluate("git add repos/", str(root))
            self.assertEqual(result["permission"], "deny")

    def test_empty_manifest_git_add_dot_denied(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _hub(Path(raw), [])
            result = before_shell.evaluate("git add .", str(root))
            self.assertEqual(result["permission"], "deny")

    def test_empty_manifest_git_add_setting_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _hub(Path(raw), [])
            result = before_shell.evaluate("git add setting/README.md", str(root))
            self.assertEqual(result["permission"], "allow")


class FailClosedTests(unittest.TestCase):
    def _run_main(self, stdin: str) -> tuple[int, dict]:
        stdout = io.StringIO()
        with patch("sys.stdin", io.StringIO(stdin)), patch("sys.stdout", stdout):
            code = before_shell.main()
        payload = json.loads(stdout.getvalue())
        return code, payload

    def test_invalid_json_denies_and_exits_2(self) -> None:
        code, payload = self._run_main("{not json")
        self.assertEqual(code, 2)
        self.assertEqual(payload["permission"], "deny")

    def test_empty_stdin_denies_and_exits_2(self) -> None:
        code, payload = self._run_main("")
        self.assertEqual(code, 2)
        self.assertEqual(payload["permission"], "deny")

    def test_non_object_json_denies_and_exits_2(self) -> None:
        code, payload = self._run_main("[]")
        self.assertEqual(code, 2)
        self.assertEqual(payload["permission"], "deny")

    def test_evaluate_error_denies_and_exits_2(self) -> None:
        with patch.object(before_shell, "evaluate", side_effect=RuntimeError("boom")):
            code, payload = self._run_main(
                json.dumps({"command": "echo ok", "cwd": "/tmp"})
            )
        self.assertEqual(code, 2)
        self.assertEqual(payload["permission"], "deny")

    def test_normal_command_allows_and_exits_0(self) -> None:
        code, payload = self._run_main(
            json.dumps({"command": "git push origin master", "cwd": "/tmp"})
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["permission"], "allow")


if __name__ == "__main__":
    unittest.main()
