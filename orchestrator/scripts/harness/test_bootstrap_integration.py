#!/usr/bin/env python3
"""Integration tests for bootstrap host adapter in a temp hub."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _root_doc_stubs(root: Path) -> list[str]:
    """Docs copied into temp hubs; instances may use FILL-SETTING or PREENCHER-SETTING."""
    names = ["AGENTS.md", "README.md"]
    if (root / "FILL-SETTING.md").is_file():
        names.append("FILL-SETTING.md")
    elif (root / "PREENCHER-SETTING.md").is_file():
        names.append("PREENCHER-SETTING.md")
    return names


def _load_bootstrap():
    path = ROOT / "orchestrator" / "scripts" / "bootstrap.py"
    spec = importlib.util.spec_from_file_location("hub_bootstrap_int", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["hub_bootstrap_int"] = module
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(
    os.environ.get("HUB_BOOTSTRAP_INTEGRATION") == "1",
    "set HUB_BOOTSTRAP_INTEGRATION=1 to create .cursor in a temp hub (blocked in some sandboxes)",
)
class BootstrapIntegrationTests(unittest.TestCase):
    def test_apply_host_cursor_in_temp_hub(self) -> None:
        bootstrap = _load_bootstrap()
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            for name in _root_doc_stubs(ROOT):
                shutil.copy2(ROOT / name, tmp / name)
            shutil.copytree(ROOT / "setting", tmp / "setting")
            shutil.copytree(ROOT / "orchestrator", tmp / "orchestrator")
            (tmp / "repos").mkdir(exist_ok=True)

            env_save = dict(os.environ)
            os.environ["CURSOR_AGENT"] = "1"
            try:
                bootstrap.apply_language_flags(tmp, bootstrap.parse_args([]))
                bootstrap.apply_init(tmp)
                bootstrap.apply_host(tmp)
            finally:
                os.environ.clear()
                os.environ.update(env_save)

            host_path = tmp / "setting" / "host.json"
            self.assertTrue(host_path.is_file())
            host = json.loads(host_path.read_text(encoding="utf-8"))
            self.assertEqual(host.get("ide"), "cursor")

            self.assertTrue((tmp / ".cursor" / "hooks.json").is_file())
            caveman = tmp / ".cursor" / "skills" / "generic" / "caveman" / "SKILL.md"
            self.assertTrue(caveman.is_file())
            canonical = tmp / "orchestrator" / "skills" / "generic" / "caveman" / "SKILL.md"
            self.assertEqual(caveman.resolve(), canonical.resolve())


if __name__ == "__main__":
    unittest.main()