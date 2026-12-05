import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from who_has_the_keys import cli  # noqa: E402
from who_has_the_keys.http import graphql  # noqa: E402
from who_has_the_keys.models import Grant  # noqa: E402
from who_has_the_keys.risk import check  # noqa: E402
from who_has_the_keys.scopes import explain  # noqa: E402
from who_has_the_keys.sources import google, inventory, shopify  # noqa: E402
from who_has_the_keys.timeutil import parse_time  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "src" / "who_has_the_keys" / "examples"
NOW = parse_time("2026-12-05")


def load(name):
    return json.loads((EX / name).read_text())


class GoogleTests(unittest.TestCase):
    def setUp(self):
        self.grants = google.grants_from_tokens(load("google_tokens.json")["users"])
        google.apply_activity(self.grants, load("google_token_activity.json"))
        self.by_name = {g.app_name: g for g in self.grants}

    def test_merges_same_app_across_users(self):
        sched = self.by_name["Meeting Scheduler"]
        self.assertEqual(len(sched.holders), 3)
        self.assertEqual(len(self.grants), 4)

    def test_last_used_from_activity(self):
        self.assertEqual(self.by_name["Old Email Tracker"].last_used, parse_time("2025-03-02T15:04:00Z"))

    def test_stale_full_gmail_is_high(self):
        report = check(self.by_name["Old Email Tracker"], now=NOW)
        self.assertEqual(report.level, "high")
        titles = [f.title for f in report.findings]
        self.assertIn("Not used in a long time", titles)
        self.assertIn("Powerful access", titles)

    def test_read_and_send_mail_flagged(self):
        report = check(self.by_name["Inbox Helper AI"], now=NOW)
        self.assertIn("Can both read and send your email", [f.title for f in report.findings])

    def test_unregistered_app_flagged(self):
        report = check(self.by_name["Inbox Helper AI"], now=NOW)
        self.assertIn("App not registered with Google", [f.title for f in report.findings])

    def test_unknown_scope_flagged(self):
        report = check(self.by_name["Quick PDF Signer"], now=NOW)
        self.assertIn("Access we can't explain yet", [f.title for f in report.findings])

    def test_shared_app_flagged(self):
        report = check(self.by_name["Meeting Scheduler"], now=NOW)
        self.assertIn("Connected by many people", [f.title for f in report.findings])


class ShopifyTests(unittest.TestCase):
    def test_parses_app_installations(self):
        grants = shopify.grants_from_export(load("shopify_apps.json"))
        self.assertEqual([g.app_name for g in grants], ["Upsell Widget", "Shipping Labels", "Review Requests"])
        self.assertEqual(grants[0].holders, ["example-store.myshopify.com"])

    def test_parses_current_installation(self):
        data = {"data": {"shop": {"myshopifyDomain": "s.myshopify.com"},
                         "currentAppInstallation": {"app": {"id": "gid://shopify/App/9", "title": "My Agent"},
                                                    "accessScopes": [{"handle": "write_orders"}]}}}
        grants = shopify.grants_from_export(data)
        self.assertEqual(grants[0].scopes, ["write_orders"])
        self.assertEqual(check(grants[0], now=NOW).level, "high")

    def test_stale_storefront_app_is_high(self):
        upsell = shopify.grants_from_export(load("shopify_apps.json"))[0]
        self.assertEqual(check(upsell, now=NOW).level, "high")

    def test_unlisted_scope_gets_generic_meaning(self):
        self.assertEqual(explain("shopify", "write_gift_cards")[0], "medium")
        self.assertEqual(explain("shopify", "read_locations")[0], "low")


class InventoryTests(unittest.TestCase):
    def test_old_key_and_missing_owner(self):
        grants = {g.app_id: g for g in inventory.grants_from_inventory(load("agents.json"))}
        orders = [f.title for f in check(grants["agent-orders"], now=NOW).findings]
        self.assertIn("Old key", orders)
        books = [f.title for f in check(grants["svc-bookkeeping"], now=NOW).findings]
        self.assertIn("No owner", books)
        self.assertIn("Not used in a long time", books)

    def test_low_risk_agent_stays_calm(self):
        grants = {g.app_id: g for g in inventory.grants_from_inventory(load("agents.json"))}
        self.assertIn(check(grants["agent-newsletter"], now=NOW).level, ("low", "info"))


class SafetyTests(unittest.TestCase):
    def test_graphql_refuses_mutations(self):
        with self.assertRaises(ValueError):
            graphql("https://example.invalid", "mutation { appUninstall { id } }", {})

    def test_unknown_last_use_is_info_only(self):
        g = Grant(source="google", app_name="x", app_id="x", scopes=["openid"])
        self.assertEqual(check(g, now=NOW).level, "info")


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(args))
        return code, buf.getvalue()

    def test_demo_text(self):
        code, out = self.run_cli("--as-of", "2026-12-05", "demo")
        self.assertEqual(code, 1)  # high findings exist
        self.assertIn("Start here:", out)
        self.assertIn("Old Email Tracker", out)
        self.assertIn("This tool only reads.", out)

    def test_demo_json(self):
        code, out = self.run_cli("--json", "--as-of", "2026-12-05", "demo")
        data = json.loads(out)
        self.assertEqual(len(data), 10)
        self.assertEqual(data[0]["level"], "high")

    def test_google_file_mode(self):
        code, out = self.run_cli("--as-of", "2026-12-05", "google", "--tokens", str(EX / "google_tokens.json"),
                                 "--activity-file", str(EX / "google_token_activity.json"))
        self.assertIn("Meeting Scheduler", out)


if __name__ == "__main__":
    unittest.main()
