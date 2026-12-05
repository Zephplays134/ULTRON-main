"""Tests for the read-only ULTRON subsystem readiness checks."""
import unittest
from unittest.mock import patch

from core import subsystem_health as health


class SubsystemHealthTests(unittest.TestCase):
    def test_reports_all_seven_systems(self):
        with patch.object(health, "_module_available", return_value=True), \
             patch.object(health, "_memory_store_status", return_value=("OK", "Memory store is valid.")), \
             patch.object(health, "_platform_status", return_value=("OK", "Windows capabilities available.")):
            report = health.collect_subsystem_health()

        self.assertEqual(report["overall"], "READY")
        self.assertEqual(len(report["checks"]), 7)
        self.assertEqual(
            {item["name"] for item in report["checks"]},
            {"AI brain", "Voice system", "Memory system", "Automation",
             "Windows / desktop integration", "Error recovery", "Desktop dashboard"},
        )

    def test_missing_components_are_reported_without_crashing(self):
        with patch.object(health, "_module_available", return_value=False), \
             patch.object(health, "_memory_store_status", return_value=("WARN", "Memory store is invalid.")), \
             patch.object(health, "_platform_status", return_value=("UNAVAILABLE", "Platform check unavailable.")):
            report = health.collect_subsystem_health()

        self.assertEqual(report["overall"], "ATTENTION")
        self.assertGreater(report["attention_count"], 0)
        self.assertEqual(report["unavailable_count"], 1)

    def test_formatted_report_does_not_claim_to_show_secrets(self):
        rendered = health.format_subsystem_health({
            "overall": "READY",
            "checks": [{"name": "AI brain", "status": "OK", "detail": "Modules present."}],
        })
        self.assertIn("API keys", rendered)
        self.assertIn("memory contents", rendered)
        self.assertNotIn("sk-", rendered)


if __name__ == "__main__":
    unittest.main()
