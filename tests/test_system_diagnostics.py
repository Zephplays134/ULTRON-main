"""Tests for the read-only ULTRON diagnostics engine."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core import system_diagnostics as diagnostics


class DiagnosticsTests(unittest.TestCase):
    @patch.object(diagnostics, "_CORE_MODULES", ())
    @patch.object(diagnostics.psutil, "boot_time", return_value=1000.0)
    @patch.object(diagnostics.psutil, "sensors_battery", return_value=None)
    @patch.object(diagnostics.psutil, "net_if_stats", return_value={
        "adapter": SimpleNamespace(isup=True)
    })
    @patch.object(diagnostics.psutil, "disk_usage", return_value=SimpleNamespace(
        percent=50.0, free=50 * 1024**3, total=100 * 1024**3
    ))
    @patch.object(diagnostics.psutil, "virtual_memory", return_value=SimpleNamespace(
        percent=40.0, available=6 * 1024**3, total=10 * 1024**3
    ))
    @patch.object(diagnostics.psutil, "cpu_percent", return_value=12.0)
    @patch.object(diagnostics.psutil, "cpu_count", return_value=8)
    def test_collects_read_only_health_snapshot(self, *_mocks):
        with patch("core.subsystem_health.collect_subsystem_health", return_value={"checks": []}):
            report = diagnostics.collect_diagnostics()
        self.assertEqual(report["overall"], "HEALTHY")
        labels = {item["label"] for item in report["checks"]}
        self.assertIn("Processor", labels)
        self.assertIn("Memory", labels)
        self.assertIn("System storage", labels)
        self.assertIn("Network adapters", labels)
        self.assertIn("Battery", labels)

    @patch.object(diagnostics, "_CORE_MODULES", ())
    @patch.object(diagnostics.psutil, "boot_time", return_value=None)
    @patch.object(diagnostics.psutil, "sensors_battery", return_value=None)
    @patch.object(diagnostics.psutil, "net_if_stats", return_value={})
    @patch.object(diagnostics.psutil, "disk_usage", return_value=SimpleNamespace(
        percent=97.0, free=3 * 1024**3, total=100 * 1024**3
    ))
    @patch.object(diagnostics.psutil, "virtual_memory", return_value=SimpleNamespace(
        percent=92.0, available=1 * 1024**3, total=10 * 1024**3
    ))
    @patch.object(diagnostics.psutil, "cpu_percent", return_value=20.0)
    @patch.object(diagnostics.psutil, "cpu_count", return_value=4)
    def test_flags_low_resources_without_mutating_system(self, *_mocks):
        with patch("core.subsystem_health.collect_subsystem_health", return_value={"checks": []}):
            report = diagnostics.collect_diagnostics()
        self.assertEqual(report["overall"], "ATTENTION")
        warnings = [item for item in report["checks"] if item["status"] == "WARN"]
        self.assertTrue(any(item["label"] == "System storage" for item in warnings))
        self.assertTrue(any(item["label"] == "Memory" for item in warnings))
        self.assertIn("No files were changed", diagnostics.format_report(report))

    def test_report_discloses_read_only_scope(self):
        rendered = diagnostics.format_report({
            "overall": "HEALTHY",
            "generated_at": "2026-12-05T12:00:00-05:00",
            "checks": [],
        })
        self.assertIn("read-only checks only", rendered)
        self.assertIn("does not prove internet access", rendered)


if __name__ == "__main__":
    unittest.main()
