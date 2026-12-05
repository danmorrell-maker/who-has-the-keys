"""Google Workspace: third-party apps people in your organization have connected.

Reads two Admin SDK endpoints, both with GET only:

* Directory API tokens.list
  GET https://admin.googleapis.com/admin/directory/v1/users/{userKey}/tokens
  Returns each OAuth app a user has granted, with its client id and scopes.
* Reports API token activity (optional, for "when was this last used?")
  GET https://admin.googleapis.com/admin/reports/v1/activity/users/all/applications/token
"""

from __future__ import annotations

import urllib.parse
from datetime import datetime
from typing import Iterable, Optional

from ..http import get_json
from ..models import Grant
from ..timeutil import parse_time

DIRECTORY = "https://admin.googleapis.com/admin/directory/v1"
REPORTS = "https://admin.googleapis.com/admin/reports/v1"


def grants_from_tokens(tokens_by_user: dict[str, dict]) -> list[Grant]:
    """Merge tokens.list responses (one per user) into one Grant per app."""
    merged: dict[str, Grant] = {}
    for user, response in tokens_by_user.items():
        for item in response.get("items", []) or []:
            client_id = item.get("clientId", "unknown")
            grant = merged.get(client_id)
            if grant is None:
                grant = Grant(
                    source="google",
                    app_name=item.get("displayText") or client_id,
                    app_id=client_id,
                )
                grant.unregistered = bool(item.get("anonymous"))
                merged[client_id] = grant
            for scope in item.get("scopes", []) or []:
                if scope not in grant.scopes:
                    grant.scopes.append(scope)
            if user not in grant.holders:
                grant.holders.append(user)
    return list(merged.values())


def last_used_from_activity(activity: dict) -> dict[str, datetime]:
    """Map client id -> most recent time the app used or was granted access."""
    latest: dict[str, datetime] = {}
    for item in activity.get("items", []) or []:
        when = parse_time((item.get("id") or {}).get("time"))
        if when is None:
            continue
        for event in item.get("events", []) or []:
            params = {p.get("name"): p.get("value") for p in event.get("parameters", []) or []}
            client_id = params.get("client_id")
            if client_id and (client_id not in latest or when > latest[client_id]):
                latest[client_id] = when
    return latest


def apply_activity(grants: Iterable[Grant], activity: Optional[dict]) -> None:
    if not activity:
        return
    latest = last_used_from_activity(activity)
    for grant in grants:
        if grant.app_id in latest:
            grant.last_used = latest[grant.app_id]


# ---- live mode (read-only) -------------------------------------------------

def _headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}


def fetch_users(access_token: str, customer: str = "my_customer") -> list[str]:
    users: list[str] = []
    page = None
    while True:
        query = {"customer": customer, "maxResults": "200"}
        if page:
            query["pageToken"] = page
        data = get_json(f"{DIRECTORY}/users?{urllib.parse.urlencode(query)}", _headers(access_token))
        users += [u["primaryEmail"] for u in data.get("users", []) if u.get("primaryEmail")]
        page = data.get("nextPageToken")
        if not page:
            return users


def fetch_tokens(access_token: str, users: Iterable[str]) -> dict[str, dict]:
    out = {}
    for user in users:
        url = f"{DIRECTORY}/users/{urllib.parse.quote(user)}/tokens"
        out[user] = get_json(url, _headers(access_token))
    return out


def fetch_activity(access_token: str, max_pages: int = 5) -> dict:
    items: list = []
    page = None
    for _ in range(max_pages):
        query = {"maxResults": "1000"}
        if page:
            query["pageToken"] = page
        url = f"{REPORTS}/activity/users/all/applications/token?{urllib.parse.urlencode(query)}"
        data = get_json(url, _headers(access_token))
        items += data.get("items", []) or []
        page = data.get("nextPageToken")
        if not page:
            break
    return {"items": items}
