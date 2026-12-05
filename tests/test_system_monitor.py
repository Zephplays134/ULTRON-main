"""Read-only telemetry tests. Run: python -m unittest discover -s tests -p test_system_monitor.py -v."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from actions import system_monitor as monitor


class SystemStatusTests(unittest.TestCase):
    @patch.object(monitor, "_battery_snapshot", return_value={
        "battery_percent": 74.0, "battery_plugged": True, "battery_seconds_left": None
    })
    @patch.object(monitor, "_network_snapshot", return_value={
        "network_sent_mb": 12.0, "network_received_mb": 34.0
    })
    @patch.object(monitor, "_disk_snapshot", return_value={
        "disk_percent": 61.0, "disk_used_gb": 100.0, "disk_total_gb": 160.0
    })
    @patch.object(monitor, "_get_gpu_usage", return_value=25.0)
    @patch.object(monitor, "_get_cpu_temp", return_value=55.5)
    @patch.object(monitor.psutil, "pids", return_value=[1, 2, 3])
    @patch.object(monitor.psutil, "boot_time", return_value=1000.0)
    @patch.object(monitor.psutil, "virtual_memory", return_value=SimpleNamespace(
        percent=50.0, used=4 * 1024**3, total=8 * 1024**3
    ))
    @patch.object(monitor.psutil, "cpu_percent", return_value=12.34)
    @patch.object(monitor.time, "time", return_value=4600.0)
    def test_status_includes_extended_read_only_metrics(self, *_mocks):
        status = monitor.get_system_status()
        self.assertEqual(status["cpu_percent"], 12.3)
        self.assertEqual(status["ram_percent"], 50.0)
        self.assertEqual(status["disk_percent"], 61.0)
        self.assertEqual(status["network_received_mb"], 34.0)
        self.assertEqual(status["battery_percent"], 74.0)
        self.assertEqual(status["battery_plugged"], True)
        self.assertEqual(status["gpu_percent"], 25.0)
        self.assertEqual(status["uptime"], "1h 0m")
        self.assertEqual(status["process_count"], 3)

    def test_unavailable_hardware_metrics_are_reported_as_none(self):
        with patch.object(monitor.psutil, "disk_usage", side_effect=OSError("no drive")), \\
             patch.object(monitor.psutil, "net_io_counters", return_value=None), \\
             patch.object(monitor.psutil, "sensors_battery", return_value=None):
            self.assertEqual(monitor._disk_snapshot(), {
                "disk_percent": None, "disk_used_gb": None, "disk_total_gb": None
            })
            self.assertEqual(monitor._network_snapshot(), {
                "network_sent_mb": None, "network_received_mb": None
            })
            self.assertEqual(monitor._battery_snapshot(), {
                "battery_percent": None, "battery_plugged": None,
                "battery_seconds_left": None
            })

    @patch.object(monitor, "_disk_snapshot", return_value={
        "disk_percent": 97.0, "disk_used_gb": 97.0, "disk_total_gb": 100.0
    })
    @patch.object(monitor, "_get_gpu_usage", return_value=-1.0)
    @patch.object(monitor, "_get_cpu_temp", return_value=-1.0)
    @patch.object(monitor.psutil, "virtual_memory", return_value=SimpleNamespace(percent=20.0))
    @patch.object(monitor.psutil, "cpu_percent", return_value=5.0)
    @patch.object(monitor.time, "monotonic", return_value=1000.0)
    def test_full_disk_alert_is_read_only(self, *_mocks):
        alert = monitor.SystemMonitor().check()
        self.assertIn("System drive is 97% full", alert)
        self.assertIn("do not delete anything", alert)


if __name__ == "__main__":
    unittest.main()
