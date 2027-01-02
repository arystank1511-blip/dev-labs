import unittest
from dashboard import html
class DashboardTest(unittest.TestCase):
    def test_escapes_dynamic_values_and_labels_unknown(self):
        r=dict(coverage=dict(as_of="now",counts={"success":1},slots=[dict(slot_id="s",local="<script>",status="success",attempts=1,start_delay_seconds=None)]),
            effects=dict(slots=[dict(slot_id="s",due_count=None,recorded_count=0)]),
            triage=dict(issues=[dict(slot_id="s",kind="<unsafe>")]))
        rendered=html(r)
        self.assertIn("&lt;script&gt;",rendered)
        self.assertNotIn("<script>",rendered)
        self.assertIn("Unknown",rendered)
        self.assertIn("&lt;unsafe&gt;",rendered)
