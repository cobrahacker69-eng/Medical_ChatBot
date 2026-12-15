"""No network or credentials needed for the inspection path."""
import io
import os
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from tests import hosted_accounts as hosted


class Inspection(TestCase):
    def test_count_only_and_redaction(self):
        settings = dict(MEDINSIGHT_TEST_ACCOUNTS="approved", MEDINSIGHT_CLEANUP_CHECK="1",
                        SUPABASE_URL="https://example.invalid", SUPABASE_PUBLISHABLE_KEY="fixture")
        output = io.StringIO()
        with (patch.dict(os.environ, settings, clear=True), redirect_stdout(output),
              patch.object(hosted, "getpass", side_effect=["a@example.invalid", "hidden-input", "b@example.invalid", "hidden-input"]),
              patch.object(hosted, "Supabase") as provider, patch.object(hosted, "profile"),
              patch.object(hosted, "engine"), patch.object(hosted, "History") as history,
              patch.object(hosted, "simplefilter")):
            provider.return_value.call.return_value = dict(access_token="hidden-session")
            provider.return_value.verified.side_effect = [
                dict(uid=owner, access_token="hidden-session") for owner in ("A", "B")]
            history.return_value.list_owned.side_effect = [
                [SimpleNamespace(title="Synthetic isolation check")], []]
            hosted.run()
        self.assertIn("Matching temporary threads: 1", output.getvalue())
        self.assertIn("Matching temporary threads: 0", output.getvalue())
        self.assertNotIn("hidden-", output.getvalue())
        history.return_value.create.assert_not_called()
        history.return_value.delete.assert_not_called()

    def test_password_diagnostic_redaction(self):
        settings = dict(MEDINSIGHT_TEST_ACCOUNTS="approved", MEDINSIGHT_CLEANUP_CHECK="1",
                        SUPABASE_URL="https://fixture.supabase.co", SUPABASE_PUBLISHABLE_KEY="sb_publishable_fixture")
        for code, expected in [("invalid_credentials", "invalid_credentials"),
                               ("email_not_confirmed", "email_not_confirmed"),
                               ("hidden-secret", "provider_rejected")]:
            output = io.StringIO()
            with (patch.dict(os.environ, settings, clear=True), redirect_stdout(output),
                  patch.object(hosted, "getpass", side_effect=["hidden@example.invalid", "hidden-password"]),
                  patch("auth_provider.HTTPSConnection") as conn, patch.object(hosted, "engine"),
                  patch.object(hosted, "profile") as profile, patch.object(hosted, "simplefilter")):
                response = conn.return_value.getresponse.return_value
                response.status = 400
                response.read.return_value = ('{"error_code":"%s","msg":"hidden-message"}' % code).encode()
                with self.assertRaises(hosted.AuthError):
                    hosted.run()
                profile.assert_not_called()
            self.assertIn("A password grant failed - HTTP 400 - " + expected, output.getvalue())
            self.assertNotIn("hidden-", output.getvalue())
            self.assertNotIn("hidden@", output.getvalue())
