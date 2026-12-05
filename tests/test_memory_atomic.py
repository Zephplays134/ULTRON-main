"""Regression tests for atomic long-term memory writes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from memory import memory_manager


class AtomicMemoryWriteTests(unittest.TestCase):
    def test_write_replaces_complete_json_store(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "long_term.json"
            with patch.object(memory_manager, "MEMORY_PATH", target):
                with memory_manager._lock:
                    memory_manager._write_memory({"notes": {"topic": {"value": "saved"}}})
                self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["notes"]["topic"]["value"], "saved")
                self.assertFalse(target.with_name(target.name + ".tmp").exists())

    def test_failed_replace_preserves_previous_memory_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "long_term.json"
            target.write_text('{"notes": {"topic": {"value": "original"}}}', encoding="utf-8")
            with patch.object(memory_manager, "MEMORY_PATH", target), \
                 patch.object(memory_manager.os, "replace", side_effect=PermissionError("locked")), \
                 patch.object(memory_manager.time, "sleep"):
                with self.assertRaises(PermissionError):
                    with memory_manager._lock:
                        memory_manager._write_memory({"notes": {"topic": {"value": "replacement"}}})
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["notes"]["topic"]["value"], "original")
            self.assertFalse(target.with_name(target.name + ".tmp").exists())


if __name__ == "__main__":
    unittest.main()
