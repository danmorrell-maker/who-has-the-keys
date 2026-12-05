"""Plain data types shared by every source."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Grant:
    """One app, integration or AI agent that holds access to something you own."""

    source: str                      # "google", "shopify" or "inventory"
    app_name: str
    app_id: str                      # OAuth client id, Shopify app id, or a label
    scopes: list[str] = field(default_factory=list)
    holders: list[str] = field(default_factory=list)   # people or accounts who granted it
    last_used: Optional[datetime] = None
    granted_at: Optional[datetime] = None
    notes: str = ""
    unregistered: bool = False      # Google: app is not registered with Google


@dataclass
class Finding:
    """A plain-language observation about one grant."""

    level: str        # "high", "medium", "low" or "info"
    title: str
    detail: str
    advice: str


@dataclass
class GrantReport:
    grant: Grant
    findings: list[Finding]
    plain_scopes: list[tuple[str, str, str]]   # (scope, level, meaning)

    @property
    def level(self) -> str:
        order = ["high", "medium", "low", "info"]
        levels = [f.level for f in self.findings] or ["info"]
        return min(levels, key=order.index)
