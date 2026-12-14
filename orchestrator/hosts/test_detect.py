#!/usr/bin/env python3
"""Tests for host registry detection."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.hosts.detect import (  # noqa: E402
    detect_host,
    foreign_adapter_paths,
    load_registry,
)


class HostDetectTests(unittest.TestCase):
    def setUp(self) -> None:
        self._env = dict(os.environ)

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self._env)

    def test_cursor_agent_detected(self) -> None:
        os.environ.clear()
        os.environ["CURSOR_AGENT"] = "1"
        reg = load_registry()
        hid, ai = detect_host(reg)
        self.assertEqual(hid, "cursor")
        self.assertEqual(ai, "cursor-agent")

    def test_unknown_when_no_signals(self) -> None:
        os.environ.clear()
        reg = load_registry()
        hid, ai = detect_host(reg)
        self.assertEqual(hid, "unknown")
        self.assertEqual(ai, "unknown")

    def test_foreign_paths_excludes_active_keep(self) -> None:
        reg = load_registry()
        foreign = foreign_adapter_paths(reg, "cursor")
        self.assertIn("CLAUDE.md", foreign)
        self.assertNotIn(".cursor", foreign)


if __name__ == "__main__":
    unittest.main()