import os
import unittest
from unittest import mock

from modules import account_store
from modules.account_store import AccountError, AccountStore, normalize_username
from modules.db_config import get_database_dsn

DSN = os.environ.get("TEST_CODESTUDY_AUTH_DSN")


class ConfigTests(unittest.TestCase):
    def test_env_dsn_and_invalid_kind(self):
        with mock.patch.dict(os.environ, {"CODESTUDY_AUTH_DSN": "x"}):
            self.assertEqual(get_database_dsn("auth"), "x")
        with self.assertRaises(ValueError):
            get_database_dsn("other")

    def test_username_normalization(self):
        self.assertEqual(normalize_username(" Ａlice "), "alice")
        with self.assertRaises(AccountError):
            normalize_username("a b")


@unittest.skipUnless(DSN, "TEST_CODESTUDY_AUTH_DSN is not set")
class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = AccountStore(DSN)
        with self.store._connection() as conn:
            conn.execute("DROP SCHEMA IF EXISTS codestudy_accounts CASCADE")
        account_store._FAILURES.clear()
        self.assertTrue(self.store.initialize("Admin", "adminpass1"))
        self.store.register("Learner", "password1")

    def test_signup_login_and_hash_only(self):
        with self.assertRaises(AccountError):
            self.store.register("LEARNER", "password2")  # normalized duplicate
        self.assertEqual(self.store.authenticate("learner", "password1")["username"], "learner")
        with self.store._connection() as conn:
            stored = conn.execute("SELECT password_hash FROM codestudy_accounts.accounts "
                                  "WHERE username='learner'").fetchone()["password_hash"]
        self.assertTrue(stored.startswith("$argon2id$"))
        with mock.patch.object(account_store, "sleep"):
            self.assertIsNone(self.store.authenticate("learner", "wrong"))

    def test_admin_bootstrap_never_promotes_existing_user(self):
        self.store.initialize("learner", "whatever1")
        self.assertFalse(self.store.get_user("learner")["is_admin"])
        self.assertTrue(self.store.get_user("admin")["is_admin"])

    def test_rate_limit(self):
        with mock.patch.object(account_store, "sleep"):
            for _ in range(5):
                self.store.authenticate("learner", "bad-password")
            with self.assertRaises(AccountError):
                self.store.authenticate("learner", "password1")

    def test_progress_locations_quiz(self):
        s = self.store
        s.set_progress("learner", "python", "u1", "study", True)
        s.set_progress("learner", "python", "u1", "study", False)
        self.assertEqual(s.get_progress("learner"), {("python", "u1", "study"): False})
        s.set_last_location("learner", "sql", "u2", "practice")
        self.assertEqual(s.get_last_locations("learner"), {"sql": {"unit_key": "u2", "room": "practice"}})
        s.save_quiz_attempt("learner", "a1", "python", "u1", 1, 3)
        s.save_quiz_attempt("learner", "a1", "python", "u1", 3, 3)
        history = s.get_quiz_history("learner")
        self.assertEqual([(h["attempt_id"], h["correct"]) for h in history], [("a1", 3)])
        s.save_quiz_attempt("learner", "a2", "all", "global", 2, 5)
        self.assertEqual(len(s.get_quiz_history("learner")), 2)
        with self.assertRaises(AccountError):
            s.set_progress("learner", "all", "global", "study", True)
        with self.assertRaises(AccountError):
            s.set_progress("learner", "bad", "u1", "study", True)

    def test_admin_actions_and_server_side_authorization(self):
        s = self.store
        s.set_progress("learner", "python", "u1", "study", True)
        with self.assertRaises(AccountError):
            s.admin_list_users("learner")
        with self.assertRaises(AccountError):
            s.admin_reset_password("learner", "admin", "newpassword")
        self.assertEqual(s.admin_get_details("admin", "learner")["progress"], {("python", "u1", "study"): True})
        s.admin_reset_password("admin", "learner", "temp-pass-1")
        self.assertTrue(s.authenticate("learner", "temp-pass-1")["must_change_password"])
        with self.assertRaises(AccountError):  # blocked until password change
            s.get_progress("learner")
        s.change_password("learner", "temp-pass-1", "final-pass-1")
        self.assertEqual(len(s.get_progress("learner")), 1)
        s.admin_set_active("admin", "learner", False)
        self.assertIsNone(s.authenticate("learner", "final-pass-1"))
        with self.assertRaises(AccountError):
            s.get_progress("learner")


if __name__ == "__main__":
    unittest.main()
