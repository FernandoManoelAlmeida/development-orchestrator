#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "import-pack"
_HUB = Path(__file__).resolve().parents[3]
if str(_HUB) not in sys.path:
    sys.path.insert(0, str(_HUB))

from orchestrator.imports.apply import apply_items  # noqa: E402
from orchestrator.imports.discover import discover_pack  # noqa: E402


def _minimal_hub(tmp: Path) -> Path:
    hub = tmp / "hub"
    (hub / "setting").mkdir(parents=True)
    (hub / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
    (hub / "orchestrator" / "rules").mkdir(parents=True)
    shutil.copy(
        _HUB / "orchestrator" / "rules" / "hub-orchestrator.mdc",
        hub / "orchestrator" / "rules" / "hub-orchestrator.mdc",
    )
    (hub / "orchestrator" / "skills").mkdir(parents=True)
    (hub / "orchestrator" / "agents").mkdir(parents=True)
    return hub


class ImportToolkitTests(unittest.TestCase):
    def test_discover_manifest_only(self) -> None:
        hub = _minimal_hub(Path(tempfile.mkdtemp()))
        pack = FIXTURES / "manifest-only"
        items, _ = discover_pack(pack, hub)
        kinds = {i.kind for i in items}
        self.assertEqual(kinds, {"skill", "rule", "agent"})
        self.assertTrue(any(i.slug == "foo-skill" for i in items))

    def test_discover_cursor_layout(self) -> None:
        hub = _minimal_hub(Path(tempfile.mkdtemp()))
        items, _ = discover_pack(FIXTURES / "cursor-layout", hub)
        self.assertTrue(any(i.slug == "cursor-skill" for i in items))
        self.assertTrue(any(i.kind == "rule" for i in items))

    def test_discover_hub_layout(self) -> None:
        hub = _minimal_hub(Path(tempfile.mkdtemp()))
        items, _ = discover_pack(FIXTURES / "hub-layout", hub)
        self.assertTrue(any(i.slug == "hub-skill" for i in items))

    def test_pack_root_monorepo(self) -> None:
        hub = _minimal_hub(Path(tempfile.mkdtemp()))
        pack = FIXTURES / "monorepo-subdir" / "vendor" / "toolkit"
        items, _ = discover_pack(pack, hub)
        self.assertTrue(any(i.slug == "nested-skill" for i in items))

    def test_apply_does_not_touch_hub_orchestrator_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hub = _minimal_hub(Path(tmp))
            pack = FIXTURES / "hub-layout"
            bad_rule = pack / "orchestrator" / "rules" / "hub-orchestrator.mdc"
            bad_rule.write_text("evil\n", encoding="utf-8")
            try:
                items, _ = discover_pack(pack, hub)
                apply_items(items, "force")
            finally:
                bad_rule.unlink(missing_ok=True)
            canon = hub / "orchestrator" / "rules" / "hub-orchestrator.mdc"
            text = canon.read_text(encoding="utf-8")
            self.assertIn("Hub orchestrator", text)
            self.assertNotIn("evil", text)

    def test_apply_copy_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hub = _minimal_hub(Path(tmp))
            items, _ = discover_pack(FIXTURES / "manifest-only", hub)
            result = apply_items(items, "skip")
            self.assertGreater(len(result.copied), 0)
            self.assertTrue((hub / "orchestrator" / "skills" / "foo-skill" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()