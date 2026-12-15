import os
from unittest import TestCase
from unittest.mock import patch

import verify_access


class StartupTests(TestCase):
    def setUp(self):
        self.settings = dict(DATABASE_URL="postgresql://medinsight_runtime.demo:fixture@aws-0-test.pooler.supabase.com:5432/postgres",
                             SUPABASE_URL="https://demo.supabase.co", PGSSLROOTCERT="missing-test-ca",
                             SUPABASE_PUBLISHABLE_KEY="sb_publishable_fixture")
        self.enterContext(patch.dict(os.environ, self.settings, clear=True))

    def test_runtime_only(self):
        os.environ["MIGRATION_DATABASE_URL"] = "fixture"
        with self.assertRaisesRegex(SystemExit, "runtime shell"):
            verify_access.main()

    def test_sanitized_checks(self):
        for key, message in [("SUPABASE_URL","HTTPS"), ("DATABASE_URL","restricted"),
                             ("SUPABASE_PUBLISHABLE_KEY","publishable")]:
            with patch.dict(os.environ, {key:"bad-private-input"}):
                with self.assertRaisesRegex(SystemExit, message) as caught:
                    verify_access.main()
                self.assertNotIn("bad-private-input", str(caught.exception))

    def test_missing_certificate(self):
        with self.assertRaisesRegex(SystemExit, "CA certificate"):
            verify_access.main()

    def test_matching_pooler(self):
        url = self.settings["DATABASE_URL"]
        project = self.settings["SUPABASE_URL"]
        verify_access.validate_runtime_uri(url.replace("fixture","a%40b%25"), project)
        for original, replacement in (("demo","other"),("5432","6543"),("fixture","bad%"),
                                      ("medinsight_runtime","postgres"),("supabase.com","example.org")):
            with self.assertRaises(SystemExit):
                verify_access.validate_runtime_uri(url.replace(original,replacement),project)
