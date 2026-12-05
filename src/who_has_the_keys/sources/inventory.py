"""A hand-kept list of AI agents, API keys and integrations.

Many keys live in places no admin console shows: an agent's settings page, a
.env file, a no-code automation. Writing them down is the first step. See
examples/agents.json for the format.
"""

from __future__ import annotations

from ..models import Grant
from ..timeutil import parse_time


def grants_from_inventory(data: dict) -> list[Grant]:
    grants = []
    for item in data.get("keys", []):
        grants.append(
            Grant(
                source="inventory",
                app_name=item.get("name", "Unnamed key"),
                app_id=item.get("id", item.get("name", "")),
                scopes=list(item.get("scopes", [])),
                holders=[item["owner"]] if item.get("owner") else [],
                last_used=parse_time(item.get("last_used")),
                granted_at=parse_time(item.get("created")),
                notes=item.get("note", ""),
            )
        )
    return grants
