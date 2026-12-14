#!/usr/bin/env python3
"""Tests for validate_setting.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
if str(HARNESS) not in sys.path:
    sys.path.insert(0, str(HARNESS))

import validate_setting  # noqa: E402


def _minimal_hub(tmp: Path) -> None:
    (tmp / "AGENTS.md").write_text("# hub\n", encoding="utf-8")
    setting = tmp / "setting"
    setting.mkdir()
    (setting / "init.json").write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "started": False,
                "tutorial": "pending",
                "first_repo": False,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (setting / "language.json").write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "chat": "en-US",
                "template": "en-US",
                "asked": False,
                "repos": {},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (setting / "repos.manifest.json").write_text(
        json.dumps({"schemaVersion": 1, "repos": []}) + "\n", encoding="utf-8"
    )
    (setting / "routing.json").write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "children": [],
                "proxy_groups": [],
                "hub_owned_repos": [],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (setting / "ROUTING.md").write_text("# Routing\n", encoding="utf-8")


class ValidateSettingTests(unittest.TestCase):
    def test_template_mode_ok_on_skeleton(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            errors, warnings = validate_setting.run_validate(root, instance_mode=False)
            self.assertEqual(errors, [])

    def test_manifest_duplicate_id_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            manifest = {
                "repos": [
                    {"id": "a", "url": "https://example.com/a.git", "path": "repos/a"},
                    {"id": "a", "url": "https://example.com/a2.git", "path": "repos/a2"},
                ]
            }
            (root / "setting" / "repos.manifest.json").write_text(
                json.dumps(manifest) + "\n", encoding="utf-8"
            )
            errors, _ = validate_setting.run_validate(root, instance_mode=False)
            self.assertTrue(any("duplicate id" in e for e in errors))

    def test_routing_child_not_in_manifest_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            (root / "setting" / "repos.manifest.json").write_text(
                json.dumps({"repos": [{"id": "svc", "url": "u", "path": "repos/svc"}]}) + "\n",
                encoding="utf-8",
            )
            (root / "setting" / "routing.json").write_text(
                json.dumps(
                    {
                        "children": [{"id": "other", "in_manifest": True}],
                        "proxy_groups": [],
                        "hub_owned_repos": [],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            errors, _ = validate_setting.run_validate(root, instance_mode=False)
            self.assertTrue(any("not in repos.manifest" in e for e in errors))

    def test_invalid_tutorial_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            (root / "setting" / "init.json").write_text(
                json.dumps({"started": False, "tutorial": "bogus", "first_repo": False}) + "\n",
                encoding="utf-8",
            )
            errors, _ = validate_setting.run_validate(root, instance_mode=False)
            self.assertTrue(any("tutorial must be" in e for e in errors))

    def test_routing_md_warns_unknown_repo_in_instance_mode(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            (root / "setting" / "ROUTING.md").write_text(
                "| Goal | Repo | Notes |\n|------|------|-------|\n"
                "| API | `repos/unknown-id` | test |\n",
                encoding="utf-8",
            )
            _, warnings = validate_setting.run_validate(root, instance_mode=True)
            self.assertTrue(any("routing.md" in w for w in warnings))

    def test_main_template_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _minimal_hub(root)
            code = validate_setting.main(["--root", str(root)])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()