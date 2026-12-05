"""Tests for the read-only automation safety status plugin."""
import unittest
from unittest.mock import patch

from plugins import automation_safety_status as status


class AutomationSafetyStatusTests(unittest.TestCase):
    def test_reports_pending_confirmation_and_recent_undo(self):
        with patch("core.confirm.pending_title", return_value="Restart computer"), \
             patch("core.undo.history", return_value=["Moved report", "Changed volume"]):
            report = status.build_report()

        self.assertIn("Waiting for user confirmation: Restart computer", report)
        self.assertIn("No action is performed until the user confirms", report)
        self.assertIn("1. Moved report", report)
        self.assertIn("2. Changed volume", report)
        self.assertIn("did not execute, confirm, cancel, or undo", report)

    def test_reports_empty_safety_state(self):
        with patch("core.confirm.pending_title", return_value=""), \
             patch("core.undo.history", return_value=[]):
            report = status.build_report()

        self.assertIn("No action is currently waiting", report)
        self.assertIn("No reversible actions are currently available", report)

    def test_limits_visible_undo_entries(self):
        entries = [f"Action {n}" for n in range(12)]
        with patch("core.confirm.pending_title", return_value=""), \
             patch("core.undo.history", return_value=entries):
            report = status.build_report()

        self.assertIn("5. Action 4", report)
        self.assertIn("7 older undo entries", report)
        self.assertNotIn("6. Action 5", report)


if __name__ == "__main__":
    unittest.main()
