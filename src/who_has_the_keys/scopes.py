"""Plain-language meanings and risk levels for common access scopes.

This table is the start of a shared, community-maintained library. Add a
scope by adding one line; keep the meaning short and free of jargon.
"""

from __future__ import annotations

# scope -> (level, plain meaning)
GOOGLE_SCOPES: dict[str, tuple[str, str]] = {
    "https://mail.google.com/": ("high", "Full control of Gmail: read, send, delete and change settings"),
    "https://www.googleapis.com/auth/gmail.modify": ("high", "Read, change and move all your email"),
    "https://www.googleapis.com/auth/gmail.send": ("high", "Send email as you"),
    "https://www.googleapis.com/auth/gmail.compose": ("high", "Write and send email as you"),
    "https://www.googleapis.com/auth/gmail.readonly": ("medium", "Read all your email"),
    "https://www.googleapis.com/auth/gmail.metadata": ("medium", "See who you email and when, and subject lines"),
    "https://www.googleapis.com/auth/gmail.settings.basic": ("high", "Change mail settings such as filters and forwarding"),
    "https://www.googleapis.com/auth/drive": ("high", "See, edit and delete all your Google Drive files"),
    "https://www.googleapis.com/auth/drive.readonly": ("medium", "See and download all your Google Drive files"),
    "https://www.googleapis.com/auth/drive.file": ("low", "Only files you open or create with this app"),
    "https://www.googleapis.com/auth/spreadsheets": ("high", "See, edit and delete all your Google Sheets"),
    "https://www.googleapis.com/auth/documents": ("high", "See, edit and delete all your Google Docs"),
    "https://www.googleapis.com/auth/calendar": ("medium", "See and change all your calendars"),
    "https://www.googleapis.com/auth/calendar.readonly": ("low", "See your calendars"),
    "https://www.googleapis.com/auth/calendar.events": ("medium", "See and change events on your calendars"),
    "https://www.googleapis.com/auth/contacts": ("medium", "See and change your contacts"),
    "https://www.googleapis.com/auth/contacts.readonly": ("medium", "See your contacts"),
    "https://www.googleapis.com/auth/cloud-platform": ("high", "Broad access to your Google Cloud resources"),
    "https://www.googleapis.com/auth/admin.directory.user": ("high", "Manage the user accounts in your organization"),
    "https://www.googleapis.com/auth/admin.directory.user.readonly": ("medium", "See all user accounts in your organization"),
    "openid": ("low", "Confirm who you are when you sign in"),
    "email": ("low", "See your email address"),
    "profile": ("low", "See your name and profile picture"),
    "https://www.googleapis.com/auth/userinfo.email": ("low", "See your email address"),
    "https://www.googleapis.com/auth/userinfo.profile": ("low", "See your name and profile picture"),
}

# Shopify: write_ scopes also grant read access to the same data.
SHOPIFY_SCOPES: dict[str, tuple[str, str]] = {
    "read_customers": ("medium", "See your customers' names, emails, phone numbers and addresses"),
    "write_customers": ("high", "Change or delete your customer records"),
    "read_orders": ("medium", "See your orders, including customer details"),
    "write_orders": ("high", "Change, cancel or refund orders"),
    "read_all_orders": ("medium", "See your full order history, not just recent orders"),
    "read_products": ("low", "See your products"),
    "write_products": ("medium", "Change or delete your products and prices"),
    "write_themes": ("high", "Change your storefront code, which can affect every visitor"),
    "read_themes": ("low", "See your storefront theme"),
    "write_script_tags": ("high", "Add scripts that run on your storefront"),
    "write_discounts": ("medium", "Create or change discounts"),
    "write_price_rules": ("medium", "Create or change price rules"),
    "read_inventory": ("low", "See your stock levels"),
    "write_inventory": ("medium", "Change your stock levels"),
    "write_fulfillments": ("medium", "Mark orders as shipped and change fulfillment details"),
    "write_content": ("medium", "Change your pages and blog posts"),
    "read_analytics": ("low", "See your store reports"),
    "write_files": ("medium", "Upload and change files in your store"),
    "read_users": ("medium", "See your staff accounts"),
}

FALLBACK = {
    "google": ("unknown", "Not in the library yet. Look this one up before trusting it."),
    "shopify": ("unknown", "Not in the library yet. Look this one up before trusting it."),
    "inventory": ("unknown", "Not in the library yet. Look this one up before trusting it."),
}


def explain(source: str, scope: str) -> tuple[str, str]:
    """Return (level, plain meaning) for a scope."""
    if source == "google":
        hit = GOOGLE_SCOPES.get(scope)
    elif source == "shopify":
        hit = SHOPIFY_SCOPES.get(scope)
    else:
        hit = GOOGLE_SCOPES.get(scope) or SHOPIFY_SCOPES.get(scope)
    if hit:
        return hit
    if source == "shopify" and scope.startswith("write_"):
        return ("medium", f"Change {scope[6:].replace('_', ' ')} data")
    if source == "shopify" and scope.startswith("read_"):
        return ("low", f"See {scope[5:].replace('_', ' ')} data")
    return FALLBACK.get(source, FALLBACK["inventory"])
