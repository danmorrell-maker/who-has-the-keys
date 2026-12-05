"""Tiny read-only HTTP helper (GET and GraphQL queries only). Standard library only."""

from __future__ import annotations

import json
import urllib.request


def get_json(url: str, headers: dict[str, str]) -> dict:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def graphql(url: str, query: str, headers: dict[str, str]) -> dict:
    """Send a GraphQL *query*. Mutations are refused so this tool can never change anything."""
    if query.lstrip().lower().startswith("mutation"):
        raise ValueError("Who Has the Keys is read-only and never sends mutations.")
    body = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={**headers, "Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))
