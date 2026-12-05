"""Shopify: apps installed on your store and the access they were granted.

Uses the GraphQL Admin API with queries only (never mutations):

* currentAppInstallation { accessScopes } shows exactly what the token you
  supply can do. Point it at the token an AI agent or integration uses to see
  what that key really unlocks. Works with any token.
* appInstallations lists every app on the store with its scopes. Shopify only
  allows this for apps approved for the protected read_apps scope, so most
  people will use an exported JSON file in the same shape instead.
"""

from __future__ import annotations

from ..http import graphql
from ..models import Grant
from ..timeutil import parse_time

API_VERSION = "2025-10"

CURRENT_QUERY = """
query {
  shop { myshopifyDomain }
  currentAppInstallation { app { id title } accessScopes { handle } }
}
"""

ALL_APPS_QUERY = """
query {
  appInstallations(first: 100) {
    nodes { app { id title } accessScopes { handle } }
  }
}
"""


def _grant_from_node(node: dict, shop: str) -> Grant:
    app = node.get("app") or {}
    scopes = [s.get("handle") for s in node.get("accessScopes", []) or [] if s.get("handle")]
    return Grant(
        source="shopify",
        app_name=app.get("title") or app.get("id") or "Unknown app",
        app_id=app.get("id") or "",
        scopes=scopes,
        holders=[shop] if shop else [],
        last_used=parse_time(node.get("lastUsed")),
        notes=node.get("note", ""),
    )


def grants_from_export(data: dict) -> list[Grant]:
    """Accept either an appInstallations or a currentAppInstallation response.

    Optional extras per node, for exported files: "lastUsed" (ISO date you
    last used the app) and "note".
    """
    payload = data.get("data", data)
    shop = (payload.get("shop") or {}).get("myshopifyDomain", "")
    nodes = []
    if payload.get("appInstallations"):
        nodes = payload["appInstallations"].get("nodes", [])
    elif payload.get("currentAppInstallation"):
        nodes = [payload["currentAppInstallation"]]
    return [_grant_from_node(n, shop) for n in nodes]


def fetch(shop_domain: str, access_token: str, all_apps: bool = False) -> dict:
    url = f"https://{shop_domain}/admin/api/{API_VERSION}/graphql.json"
    headers = {"X-Shopify-Access-Token": access_token}
    data = graphql(url, CURRENT_QUERY, headers)
    if all_apps:
        extra = graphql(url, ALL_APPS_QUERY, headers)
        if extra.get("errors"):
            raise RuntimeError(
                "Shopify refused appInstallations. It needs the protected read_apps scope. "
                "Use --file with an export instead."
            )
        data.setdefault("data", {})["appInstallations"] = extra["data"]["appInstallations"]
    return data
