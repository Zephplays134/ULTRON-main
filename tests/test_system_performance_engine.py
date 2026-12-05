"""Regression tests for ULTRON's read-only performance analyzer."""
import unittest

from core.performance_engine import analyze_performance, format_performance_report


class PerformanceEngineTests(unittest.TestCase):
    def test_finds_cpu_as_primary_pressure(self):
        report = analyze_performance({
            "cpu_percent": 96, "ram_percent": 40, "disk_percent": 50,
            "gpu_percent": 20, "cpu_temp_c": 55,
        })
        self.assertEqual(report["overall"], "CRITICAL")
        self.assertEqual(report["primary_bottleneck"], "CPU")
        self.assertTrue(any("CPU is busy" in item for item in report["recommendations"]))

    def test_disk_pressure_is_reported_without_deleting_files(self):
        report = analyze_performance({
            "cpu_percent": 20, "ram_percent": 35, "disk_percent": 99,
        })
        self.assertEqual(report["primary_bottleneck"], "System drive")
        self.assertTrue(any("will not delete anything" in item for item in report["recommendations"]))
        self.assertIn("no processes were stopped", report["safety"])

    def test_gpu_load_alone_is_not_misclassified_as_system_failure(self):
        report = analyze_performance({
            "cpu_percent": 25, "ram_percent": 30, "disk_percent": 40,
            "gpu_percent": 99,
        })
        self.assertEqual(report["overall"], "NORMAL")
        self.assertIsNone(report["primary_bottleneck"])

    def test_missing_telemetry_is_handled(self):
        report = analyze_performance({})
        self.assertEqual(report["overall"], "LIMITED DATA")
        self.assertIsNone(report["pressure_index"])
        self.assertEqual(report["available_metrics"], 0)

    def test_report_is_hud_friendly(self):
        report = analyze_performance({"cpu_percent": 10, "ram_percent": 20})
        text = format_performance_report(report)
        self.assertIn("ULTRON PERFORMANCE CENTER", text)
        self.assertIn("Recommended next steps:", text)
        self.assertIn("Analysis only", text)

    def test_invalid_snapshot_is_rejected(self):
        with self.assertRaises(TypeError):
            analyze_performance(None)


if __name__ == "__main__":
    unittest.main()
