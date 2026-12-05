# Who Has the Keys

**A free, read-only trust check for small organizations.**

Small businesses, nonprofits, clinics and co-ops connect dozens of apps, plugins and AI agents
to their email, files and online store, usually with one click each. Months later, few people can
answer simple questions:

- Which apps and agents can reach our accounts and our customers' data?
- What exactly are they allowed to do?
- Which ones did we stop using but never disconnect?

Who Has the Keys answers those questions in plain language. It **only reads**. It never changes,
disconnects or deletes anything, and it keeps everything on your own computer.

> Status: early working prototype (v0.1). The checks and the scope library are a starting point
> and will grow with community help.

## Try it in 30 seconds (no account needed)

The tool uses only the Python standard library (Python 3.9 or newer).

```bash
git clone https://github.com/danmorrell-maker/who-has-the-keys.git
cd who-has-the-keys
PYTHONPATH=src python3 -m who_has_the_keys demo
```

Or install it:

```bash
pip install .
who-has-the-keys demo
```

The demo runs on made-up sample data in `src/who_has_the_keys/examples/`. A short piece of the
output:

```
10 apps, agents or keys found. 5 need attention now, 2 worth a look, 3 are low risk or fine.

[HIGH] Old Email Tracker  (google)
  What it can do:
    - Full control of Gmail: read, send, delete and change settings  [HIGH]
  * Not used in a long time: Last used 642 days ago, but it still has access.
    What to do: If you no longer use it, disconnect it. You can reconnect later if needed.
```

Add `--json` for machine-readable output. The command exits with code 1 when anything needs
attention now, so you can run it on a schedule.

## What it checks

| Source | What it reads | How |
|---|---|---|
| Google Workspace | Every third-party app each person has connected, with its OAuth scopes, and (optionally) when each app was last used | Admin SDK Directory API `tokens.list`, and Reports API token activity |
| Shopify | The access an app or API token really has, or every installed app | GraphQL Admin API `currentAppInstallation`, or `appInstallations` (see note) |
| Your own list | AI agents, API keys and automations that no admin page shows | A simple JSON file you keep (see `examples/agents.json`) |

For each one it reports, in plain words:

- **Powerful access**, such as "send email as you" or "change your storefront code"
- **Unused access**: not used in 90 days (change with `--stale-days`) but still connected
- **Read and send email together**: the combination that lets a tricked AI agent send mail as you
- **Access it can't explain yet**: scopes not in the library, so you know to look them up
- **Apps not registered with Google**
- **Apps many people connected**, so the team can decide on purpose
- **Old keys and keys with no owner** in your own list

## Using it on your real accounts

You need an access token you create yourself. Put it in an environment variable, never on the
command line and never in a file in this folder.

### Google Workspace (needs a Workspace admin)

```bash
export WHK_GOOGLE_ACCESS_TOKEN=...   # OAuth access token for an admin account
who-has-the-keys google --live --activity
```

Scopes the token needs:

- `https://www.googleapis.com/auth/admin.directory.user.readonly` to list users
- `https://www.googleapis.com/auth/admin.directory.user.security` to read connected apps.
  Google bundles read and delete in this one scope; this tool only ever sends GET requests.
- `https://www.googleapis.com/auth/admin.reports.audit.readonly` for last-use dates (`--activity`)

You can also save the API responses yourself and run `who-has-the-keys google --tokens FILE
--activity-file FILE`.

### Shopify

```bash
export WHK_SHOPIFY_ACCESS_TOKEN=...   # e.g. a custom app or agent token
who-has-the-keys shopify --live --shop yourstore.myshopify.com
```

This shows exactly what that token can do, which is the fastest way to check an AI agent's key.
Listing *every* installed app (`--all-apps`) needs Shopify's protected `read_apps` scope, which
most people won't have. Until then, export the list into the same JSON shape as
`examples/shopify_apps.json`, and optionally add `lastUsed` dates and notes by hand.

### Your AI agents and API keys

```bash
who-has-the-keys inventory my-agents.json
```

Write down each agent or key, what it can reach, who owns it, when it was created and last used.
Never put the secret itself in the file.

## Safety

- Read-only by design: GET requests and GraphQL queries only. The code refuses to send a
  GraphQL mutation.
- No telemetry, no accounts, no server. Findings stay on your machine.
- No secrets in this repository. Sample data is made up.

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Help build the library

The plain-language scope library lives in `src/who_has_the_keys/scopes.py`. Adding a scope is
one line: the scope, a risk level and a short meaning anyone can understand. Pull requests that
add scopes, apps or new sources (Microsoft 365, GitHub, Slack, QuickBooks and others) are very
welcome.

## Roadmap

- Microsoft 365 and GitHub connected-app checks
- A daily "what changed" watch for new permissions and vendor policy changes
- A shared, community-reviewed library of app profiles
- A one-afternoon trust check guide for clinics, libraries and small business helpers

## License

MIT. See [LICENSE](LICENSE).
