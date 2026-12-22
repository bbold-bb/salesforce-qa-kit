import fs from 'fs';
import path from 'path';
import { ALLOWED_ORGS_FILE, ORG_ALIAS } from './config';
import { query } from './salesforce';

// Playwright's first global setup (playwright.config.ts), before the test users, the lock and any spec: the org is a
// sandbox or a scratch org, or nothing runs. QA signs in with Login As and creates records, so an alias that points at
// production stops here, and so does an org that can't be read. ../../org_guard.py applies the same rule to the Python
// scripts. With allowed-orgs.json in the qa folder, the alias must also be in it, under this org's ID.
// A Developer Edition org reads as not a sandbox, though it can't be a company's production org, so one runs only when it's
// on that list.
export default async function orgGuard() {
  const stop = (why: string) => new Error(`${why} Nothing ran.`);
  const name = path.basename(ALLOWED_ORGS_FILE);
  let allowed: Record<string, string> | undefined;
  if (fs.existsSync(ALLOWED_ORGS_FILE)) {
    try { allowed = JSON.parse(fs.readFileSync(ALLOWED_ORGS_FILE, 'utf8')); } catch (e) { throw stop(`${name} can't be read: ${(e as Error).message}.`); }
    if (typeof allowed?.[ORG_ALIAS] !== 'string') throw stop(`${ORG_ALIAS} isn't in ${name}, the list of orgs QA may run in.`);
  }
  let org: Record<string, any> | undefined;
  try {
    org = query('SELECT Id, IsSandbox, OrganizationType FROM Organization')[0];
  } catch (e) {
    throw stop(`Couldn't read ${ORG_ALIAS} to check it's a sandbox: ${(e as Error).message.split('\n')[0]}.`);
  }
  if (org?.IsSandbox !== true && org?.OrganizationType !== 'Developer Edition') throw stop(`${ORG_ALIAS} isn't a sandbox or scratch org, and QA never runs in production.`);
  if (org.IsSandbox !== true && !allowed) throw stop(`${ORG_ALIAS} is a Developer Edition org. To run QA there, list it with its org ID (${org.Id}) in ${name}.`);
  // The first 15 characters are the ID; the last three only check it.
  if (allowed && allowed[ORG_ALIAS].slice(0, 15) !== String(org.Id).slice(0, 15)) {
    throw stop(`${ORG_ALIAS} points at org ${org.Id}, not the one in ${name} (${allowed[ORG_ALIAS]}). If the sandbox was refreshed, update the file.`);
  }
}
