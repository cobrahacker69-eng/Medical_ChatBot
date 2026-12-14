import io
import unittest

from werkzeug.datastructures import MultiDict

from app import app
from tests import form_client
from symptom_processing import MAX_SYMPTOM_LENGTH


class FlaskTests(unittest.TestCase):
    def setUp(self):
        self.client = form_client(app)

    def assert_dashboard_error(self, response, status):
        self.assertEqual(response.status_code, status)
        html = response.get_data(as_text=True)
        self.assertIn('role="alert"', html)
        self.assertEqual(html.count("data-text="), 6)
        self.assertEqual(html.count('class="activity-item"'), 3)
        self.assertIn("not clinically validated", html)
        return html

    def test_existing_pages(self):
        for path in ["/", "/assessment", "/emergency", "/reports", "/settings"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "text/html")

    def test_static_assets(self):
        for path, mime, marker in [("/style.css", "text/css", b":root"), ("/script.js", "text/javascript", b"DOMContentLoaded")]:
            with self.subTest(path=path):
                response = self.client.get(path)
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, mime)
                    self.assertIn(marker, response.data)
                finally:
                    response.close()

    def test_asset_links_preserved(self):
        html = self.client.get("/assessment").get_data(as_text=True)
        self.assertIn('href="/style.css"', html)
        self.assertIn('src="/script.js"', html)

    def test_valid_submission(self):
        response = self.client.post("/analyze", data={"symptoms": "vomiting and diarrhoea"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Vomiting and diarrhea", response.get_data(as_text=True))

    def test_missing_empty_and_punctuation_only(self):
        for data in [{}, {"symptoms": ""}, {"symptoms": " \n\t "}, {"symptoms": "!?!..."}, {"symptoms": "123"}]:
            with self.subTest(data=data):
                self.assert_dashboard_error(self.client.post("/analyze", data=data), 400)

    def test_character_limit(self):
        self.assert_dashboard_error(self.client.post("/analyze", data={"symptoms": "x" * (MAX_SYMPTOM_LENGTH + 1)}), 400)
        self.assertEqual(self.client.post("/analyze", data={"symptoms": "x" * MAX_SYMPTOM_LENGTH}).status_code, 200)

    def test_limit_applied_before_stripping(self):
        self.assert_dashboard_error(self.client.post("/analyze", data={"symptoms": " " * MAX_SYMPTOM_LENGTH + "cough"}), 400)

    def test_request_size_limit(self):
        self.assert_dashboard_error(self.client.post("/analyze", data={"symptoms": "x" * (65 * 1024)}), 413)

    def test_duplicate_field_is_rejected(self):
        data = MultiDict([("symptoms", "no chest pain"), ("symptoms", "chest pain")])
        self.assert_dashboard_error(self.client.post("/analyze", data=data), 400)

    def test_json_and_other_formats_rejected(self):
        for kwargs in [{"json": {"symptoms": "chest pain"}}, {"data": "chest pain", "content_type": "text/plain"}]:
            with self.subTest(kwargs=kwargs):
                self.assert_dashboard_error(self.client.post("/analyze", **kwargs), 415)

    def test_file_upload_rejected(self):
        response = self.client.post("/analyze", data={"symptoms": "cough", "file": (io.BytesIO(b"synthetic"), "sample.txt")})
        self.assert_dashboard_error(response, 400)

    def test_malformed_multipart(self):
        response = self.client.post("/analyze", data=b"not a multipart body", content_type="multipart/form-data; boundary=missing")
        self.assert_dashboard_error(response, 400)

    def test_control_characters(self):
        for text in ["chest\x00pain", "chest\u200bpain", "chest\x1bpain"]:
            with self.subTest(text=text):
                self.assert_dashboard_error(self.client.post("/analyze", data={"symptoms": text}), 400)

    def test_whitespace_and_punctuation_emergency(self):
        html = self.client.post("/analyze", data={"symptoms": "CHEST\n\t PAIN!!!"}).get_data(as_text=True)
        self.assertIn("Emergency support recommended", html)

    def test_safety_cannot_be_disabled_by_form(self):
        html = self.client.post("/analyze", data={"symptoms": "chest pain", "emergency": "false"}).get_data(as_text=True)
        self.assertIn("Emergency support recommended", html)

    def test_emergency_page_has_no_routine_distractions(self):
        html = self.client.post("/analyze", data={"symptoms": "headache with chest pain"}).get_data(as_text=True)
        for forbidden in ["Migraine", "Tension headache", "<h3>Follow-up questions</h3>", "<h3>Educational context"]:
            self.assertNotIn(forbidden, html)
        self.assertIn("Contact local emergency services now", html)
        self.assertLess(html.index("Contact local emergency services now"), html.index('<blockquote'))

    def test_input_escaping(self):
        payload = '<script>alert(1)</script> {{7*7}} fever cough'
        html = self.client.post("/analyze", data={"symptoms": payload}).get_data(as_text=True)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("{{7*7}}", html)

    def test_neutral_unknown_result(self):
        html = self.client.post("/analyze", data={"symptoms": "unusual sensation"}).get_data(as_text=True)
        self.assertIn("risk-undetermined", html)
        self.assertIn("Urgency undetermined", html)
        self.assertIn("Uncertainty and limitations", html)

    def test_demo_labels_and_settings(self):
        home = self.client.get("/assessment").get_data(as_text=True)
        self.assertIn("Sample activity", home)
        self.assertNotIn("2 min ago", home)
        self.assertNotIn("System online", home)
        self.assertNotIn(">Safe<", home)
        self.assertLess(home.index('id="medical-limitations"'), home.index('<form'))
        reports = self.client.get("/reports").get_data(as_text=True)
        self.assertIn("hardcoded demonstration data", reports)
        self.assertNotIn(">68%<", reports)
        settings = self.client.get("/settings").get_data(as_text=True)
        self.assertIn("cannot be disabled", settings)
        self.assertNotIn('role="switch"', settings)
        self.assertNotIn("toggle-button", settings)

    def test_private_paths_not_exposed(self):
        for path in ["/app.py", "/.git/config", "/../app.py"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)


if __name__ == "__main__":
    unittest.main()
