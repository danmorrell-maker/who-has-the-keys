"""Command line interface: `who-has-the-keys` or `python -m who_has_the_keys`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .report import to_json, to_text
from .risk import check_all
from .sources import google, inventory, shopify
from .timeutil import parse_time

EXAMPLES = Path(__file__).resolve().parent / "examples"


def _load(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Set the {name} environment variable first. Never paste tokens into the command line.")
    return value


def collect(args) -> list:
    grants = []
    if args.command == "demo":
        tokens = _load(EXAMPLES / "google_tokens.json")
        g = google.grants_from_tokens(tokens["users"])
        google.apply_activity(g, _load(EXAMPLES / "google_token_activity.json"))
        grants += g
        grants += shopify.grants_from_export(_load(EXAMPLES / "shopify_apps.json"))
        grants += inventory.grants_from_inventory(_load(EXAMPLES / "agents.json"))
    elif args.command == "google":
        if args.live:
            token = _env("WHK_GOOGLE_ACCESS_TOKEN")
            users = args.users.split(",") if args.users else google.fetch_users(token)
            tokens = google.fetch_tokens(token, users)
            activity = google.fetch_activity(token) if args.activity else None
        else:
            if not args.tokens:
                sys.exit("Give --tokens FILE, or --live.")
            data = _load(args.tokens)
            tokens = data.get("users", data)
            activity = _load(args.activity_file) if args.activity_file else None
        g = google.grants_from_tokens(tokens)
        google.apply_activity(g, activity)
        grants += g
    elif args.command == "shopify":
        if args.live:
            if not args.shop:
                sys.exit("Give --shop yourstore.myshopify.com with --live.")
            data = shopify.fetch(args.shop, _env("WHK_SHOPIFY_ACCESS_TOKEN"), all_apps=args.all_apps)
        else:
            if not args.file:
                sys.exit("Give --file FILE, or --live.")
            data = _load(args.file)
        grants += shopify.grants_from_export(data)
    elif args.command == "inventory":
        grants += inventory.grants_from_inventory(_load(args.file))
    return grants


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="who-has-the-keys",
        description="Read-only check of which apps, AI agents and keys can reach your accounts.",
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--json", action="store_true", help="print JSON instead of a text report")
    p.add_argument("--stale-days", type=int, default=90, help="flag access unused this long (default 90)")
    p.add_argument("--as-of", help="pretend today is this date (YYYY-MM-DD); useful for tests")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="run on the bundled sample data, no account needed")

    g = sub.add_parser("google", help="Google Workspace apps (Admin SDK tokens API)")
    g.add_argument("--tokens", help="JSON file of tokens.list responses keyed by user")
    g.add_argument("--activity-file", help="optional Reports API token activity JSON")
    g.add_argument("--live", action="store_true", help="call the Admin SDK (needs WHK_GOOGLE_ACCESS_TOKEN)")
    g.add_argument("--users", help="comma-separated users to check in live mode (default: all)")
    g.add_argument("--activity", action="store_true", help="in live mode, also read last-use activity")

    s = sub.add_parser("shopify", help="Shopify app installations and access scopes")
    s.add_argument("--file", help="JSON export of appInstallations or currentAppInstallation")
    s.add_argument("--live", action="store_true", help="query the store (needs WHK_SHOPIFY_ACCESS_TOKEN)")
    s.add_argument("--shop", help="yourstore.myshopify.com")
    s.add_argument("--all-apps", action="store_true", help="also list every app (needs read_apps scope)")

    i = sub.add_parser("inventory", help="your hand-kept list of AI agents and API keys")
    i.add_argument("file")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    grants = collect(args)
    reports = check_all(grants, now=parse_time(args.as_of), stale_days=args.stale_days)
    sys.stdout.write(to_json(reports) if args.json else to_text(reports))
    return 1 if any(r.level == "high" for r in reports) else 0
