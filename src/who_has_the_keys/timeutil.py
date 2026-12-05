from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def parse_time(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO 8601 date or timestamp into an aware UTC datetime."""
    if not value:
        return None
    text = value.strip().replace("Z", "+00:00")
    if len(text) == 10:
        text += "T00:00:00+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
