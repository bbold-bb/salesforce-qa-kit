"""QA runs in sandboxes and scratch orgs, and in a Developer Edition org that allowed-orgs.json lists. build_check.py and test_users.py ask here before they do anything; Playwright
runs ask playwright/lib/orgGuard.ts, which applies the same rule.

Optional: allowed-orgs.json next to this file, { "<sf CLI alias>": "<org ID>" }, names the only orgs QA may run in. With it,
an alias that isn't listed stops, and so does one that now points at another org. A sandbox refresh changes the org ID, so
update the file after one. A Developer Edition org reads as not a sandbox, so it runs only when it's listed.
"""
import json, os, subprocess
from pathlib import Path

ALLOWED = Path(__file__).resolve().parent / "allowed-orgs.json"


class NotAllowed(Exception):
    """The org isn't one QA may run in. Its message is the whole output."""


def check(alias, org_id, is_sandbox, production=False, allowed_file=ALLOWED, org_type=None):
    """Stops unless the org is a sandbox (or, with production=True, unless it isn't one) and matches the list, if any. A
    Developer Edition org has to be on the list."""
    if production:
        if is_sandbox is not False:
            raise NotAllowed(f"{alias} is a sandbox, so leave out --production. Nothing ran.")
        return
    developer = is_sandbox is False and org_type == "Developer Edition"
    if is_sandbox is not True and not developer:
        raise NotAllowed(f"{alias} isn't a sandbox or scratch org, and QA never runs in production. Nothing ran.")
    if not Path(allowed_file).exists():
        if developer:
            raise NotAllowed(f"{alias} is a Developer Edition org. To run QA there, list it with its org ID ({org_id}) in {Path(allowed_file).name}. Nothing ran.")
        return
    try:
        allowed = json.loads(Path(allowed_file).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise NotAllowed(f"{Path(allowed_file).name} can't be read: {e}. Nothing ran.")
    name = Path(allowed_file).name
    if not isinstance(allowed, dict) or not isinstance(allowed.get(alias), str):
        raise NotAllowed(f"{alias} isn't in {name}, the list of orgs QA may run in. Nothing ran.")
    # The first 15 characters are the ID; the last three only check it.
    if allowed[alias][:15] != org_id[:15]:
        raise NotAllowed(f"{alias} points at org {org_id}, not the one in {name} ({allowed[alias]}). If the sandbox was refreshed, update the file. Nothing ran.")


def require_sandbox(alias, production=False):
    """Reads the org through the sf CLI and checks it. Stops too when the org can't be read."""
    env = {**os.environ, "FORCE_COLOR": "0", "NO_COLOR": "1", "SF_DISABLE_COLORS": "true"}
    try:
        out = subprocess.run(["sf", "data", "query", "-q", "SELECT Id, IsSandbox, OrganizationType FROM Organization", "-o", alias, "--json"],
                             capture_output=True, text=True, env=env).stdout
        org = json.loads(out)["result"]["records"][0]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise NotAllowed(f"Couldn't read {alias} to check it's a sandbox. Is it signed in (sf org display -o {alias})? Nothing ran.")
    check(alias, org["Id"], org["IsSandbox"], production, org_type=org.get("OrganizationType"))
