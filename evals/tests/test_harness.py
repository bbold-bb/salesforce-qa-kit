"""The harness's own rules, run for real in a temporary copy of it, with a stand-in sf command and no org.

Needs `npm install` in templates/qa/playwright/ and evals/ (skipped without them). The list and search helpers also need
Google Chrome: they run against small local pages that behave like the Lightning ones, which checks the helpers' logic,
not Salesforce's screens."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = ROOT / "templates" / "qa" / "playwright"
EVALS = ROOT / "evals"
CHROME = Path("/Applications/Google Chrome.app").exists()
SANDBOX = "00D000000000001AAA"

# Answers the few commands the harness uses, from sf.json, and logs each call.
FAKE_SF = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
here = Path(__file__).resolve().parent
d = json.loads((here / "sf.json").read_text())
args = sys.argv[1:]
with open(here / "calls.log", "a") as f:
    f.write(json.dumps(args) + "\n")
def out(records): print(json.dumps({"status": 0, "result": {"records": records}})); sys.exit(0)
if args[:2] == ["data", "query"]:
    q = args[args.index("-q") + 1]
    if "FROM Organization" in q:
        if d.get("org") is None: sys.exit("No authorization information found")
        out([d["org"]])
    if "FROM FlowInterview" in q:
        if d.get("crashes") == "broken": sys.exit("INVALID_TYPE")
        out(d.get("crashes", []))
    if "FROM Knowledge__kav" in q: out([{"Title": d.get("title", "")}])
    if "FROM User " in q: out([{"Name": "AgentTest Ana P", "Id": "005000000000001AAA"}])
    out([])
print(json.dumps({"status": 0, "result": {"id": "ka0000000000001AAA"}}))
'''

HEAD = """
import { test, expect } from '@playwright/test';
import fs from 'fs';
import path from 'path';
import { openRun, startFlow, step, finishRun, keepEarlierEvidence, Scenario, ScenarioResult, Run } from '../lib/evidence';
import * as sf from '../lib/salesforce';
"""
RUN = HEAD + """
const S: Scenario[] = ['S2', 'S3', 'S4'].map((id) => ({ id, flow: 'F1', title: `Step ${id}`, expected: 'x', evidence: ['video'] }));
const results: ScenarioResult[] = [];
let run: Run;
test.beforeAll(() => {
  run = openRun({ ticket: 'PROJ-21', epicFolder: 'E1', ticketFolder: 'PROJ-21 Demo', round: process.env.QA_ROUND!, specFile: __filename });
  fs.writeFileSync(path.join(run.dir, `run-manifest-A${run.attempt}.json`), '{}');
  if (process.env.DIE) throw new Error('setup failed');
});
test.afterAll(() => { if (run && results.length) finishRun(run, [], results, { changes: [], closedTabs: [] }); });
"""


@unittest.skipUnless((HARNESS / "node_modules").is_dir(), "npm install in templates/qa/playwright first")
class Harness(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.qa = self.tmp / "qa"
        self.pw = self.qa / "playwright"
        shutil.copytree(HARNESS, self.pw, ignore=shutil.ignore_patterns("node_modules", "test-results", "tests", "*.local.json"))
        (self.pw / "tests").mkdir()
        os.symlink(HARNESS / "node_modules", self.pw / "node_modules")
        (self.pw / "test-users.local.json").write_text(json.dumps({"my-partial-sandbox": {"Agent": "AgentTest Ana P"}}))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        (self.bin / "sf").write_text(FAKE_SF)
        (self.bin / "sf").chmod(0o755)
        self.org(org={"Id": SANDBOX, "IsSandbox": True})

    def org(self, **data):
        (self.bin / "sf.json").write_text(json.dumps(data))

    def calls(self):
        f = self.bin / "calls.log"
        return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []

    def play(self, spec, round_="R1", reason="first-run", **env):
        (self.pw / "tests" / "PROJ-21.spec.ts").write_text(spec)
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("QA_", "SF_"))}
        r = subprocess.run(["npx", "playwright", "test"], cwd=self.pw, capture_output=True, text=True, timeout=180,
                           env={**clean, "PATH": f"{self.bin}:{os.environ['PATH']}", "QA_ROUND": round_, "QA_REASON": reason,
                                "QA_VIDEO": "0", **env})
        return r.returncode, r.stdout + r.stderr

    def store(self):
        return json.loads(next((self.qa / "evidence").rglob("results.json")).read_text())

    def passed(self):
        return {r["id"]: r.get("passed") for r in self.store()["results"]}

    # --- Steps ---
    def flow(self, first, users="[]"):
        return RUN + f"""
test('F1', async () => {{
  const r = startFlow(run, S, 'F1', results);
  await step(r.S2, async () => {{ {first} }});
  await step(r.S3, async () => {{ expect(1).toBe(1); }});
}});"""

    def test_soft_failure_fails_its_step_only(self):
        code, _ = self.play(self.flow("expect.soft(1, 'first soft').toBe(2); expect.soft(3, 'second soft').toBe(4);"))
        self.assertNotEqual(code, 0)
        self.assertEqual(self.passed(), {"S2": False, "S3": True, "S4": None})
        s2 = self.store()["results"][0]
        self.assertTrue(s2["failedAt"])
        self.assertEqual(len(s2["seen"]), 2, s2["seen"])
        self.assertIn("first soft", s2["seen"][0])

    def test_hard_failure_stops_the_flow_and_lists_soft_ones_too(self):
        self.play(self.flow("expect.soft(1, 'soft one').toBe(2); throw new Error('hard one');"))
        self.assertEqual(self.passed(), {"S2": False, "S3": None, "S4": None})
        seen = self.store()["results"][0]["seen"]
        self.assertIn("hard one", seen[0])
        self.assertIn("soft one", seen[1])

    def test_passing_run_ends_with_the_email_line(self):
        code, out = self.play(self.flow("expect(1).toBe(1);"))
        self.assertEqual(code, 0, out)
        self.assertIn("CHECK EMAIL before the next run", out)

    # A step that signs someone in: recordSignIn isn't exported, so the sign-in list is stood in for.
    def crash_spec(self, body):
        lib = self.pw / "lib" / "salesforce.ts"
        lib.write_text((HARNESS / "lib" / "salesforce.ts").read_text() + "\nexport const fakeSignIn = (u: string) => { signIns.push(u); };\n")
        return self.flow(f"sf.fakeSignIn('AgentTest Ana P'); {body}")

    CRASH = [{"InterviewLabel": "Escalate a case", "CreatedBy": {"Name": "AgentTest Ana P"}, "Error": "No access\nmore"}]

    def test_flow_crash_fails_a_step_that_looked_right(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, crashes=self.CRASH)
        self.play(self.crash_spec("expect(1).toBe(1);"))
        self.assertEqual(self.passed(), {"S2": False, "S3": None, "S4": None})
        self.assertIn("STOP, flow error: 1 during S2", self.store()["results"][0]["seen"][0])
        soql = [c[c.index("-q") + 1] for c in self.calls() if "-q" in c and "FlowInterview" in c[c.index("-q") + 1]]
        self.assertRegex(soql[0], r"CreatedDate >= \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ AND CreatedBy.Name IN \('AgentTest Ana P'\)")

    def test_flow_crash_leaves_the_steps_own_error(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, crashes=self.CRASH)
        _, out = self.play(self.crash_spec("throw new Error('own error');"))
        s2 = self.store()["results"][0]
        self.assertIn("own error", s2["seen"][0])
        self.assertIn("STOP, flow error", s2["seen"][1])
        self.assertIn("STOP, flow error", s2["flowCrash"])
        self.assertIn("STOP, flow error", out)

    def test_rehearsal_never_says_keep_going_after_a_flow_crash(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, crashes=self.CRASH)
        for body in ("expect(1).toBe(1);", "throw new Error('own error');"):
            _, out = self.play(self.crash_spec(body), round_="R0", reason="rehearsal")
            self.assertIn("STOP, flow error", out)
            self.assertNotIn("KEEP GOING", out)

    def test_rehearsal_keeps_going_after_an_ordinary_failure(self):
        _, out = self.play(self.flow("throw new Error('own error');"), round_="R0", reason="rehearsal")
        self.assertIn("KEEP GOING", out)

    def test_flow_check_that_cannot_run_says_so_once(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, crashes="broken")
        code, out = self.play(self.crash_spec("expect(1).toBe(1);") .replace("expect(1).toBe(1); });\n});", "sf.fakeSignIn('AgentTest Ana P'); });\n});"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("Couldn't check for flow errors"), 1)

    # --- Attempts ---
    def test_attempt_after_a_failed_setup(self):
        ok = self.flow("expect(1).toBe(1);")
        self.play(ok, DIE="1")
        self.assertEqual([p.name for p in (self.qa / "evidence").rglob("run-manifest-*")], ["run-manifest-A1.json"])
        code, out = self.play(ok, reason="script-fix")
        self.assertEqual(code, 0, out)
        self.assertEqual([a["attempt"] for a in self.store()["attempts"]], [2])
        self.play(ok, reason="script-fix", DIE="1")   # A3 leaves a manifest only
        self.play(ok, reason="flaky")
        self.assertEqual([a["attempt"] for a in self.store()["attempts"]], [2, 4])

    def test_descriptive_files_move_aside(self):
        self.play(RUN + """
test('keep', async () => {
  const shots = path.join(run.dir, 'screenshots');
  for (const f of ['S1', 'S1a', 'S1-billing-agent', 'S10', 'S10-other']) fs.writeFileSync(path.join(shots, `PROJ-21-${f}.png`), '');
  keepEarlierEvidence({ ...run, attempt: 2 }, 'S1');
  expect(fs.readdirSync(shots).sort()).toEqual(['PROJ-21-S10-other.png', 'PROJ-21-S10.png']);
  expect(fs.readdirSync(path.join(run.dir, 'attempts', 'A1', 'screenshots'))).toHaveLength(3);
  fs.writeFileSync(path.join(run.dir, 'ok'), '');
});""")
        self.assertTrue(list((self.qa / "evidence").rglob("ok")))

    # --- The org guard ---
    def stopped(self, words):
        code, out = self.play(self.flow("expect(1).toBe(1);"))
        self.assertNotEqual(code, 0)
        self.assertIn(words, out)
        self.assertFalse((self.qa / "evidence").exists(), "nothing ran")
        self.assertEqual(len([c for c in self.calls() if c[0] != "data" or "Organization" not in c[3]]), 0, self.calls())

    def test_production_stops(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": False})
        self.stopped("isn't a sandbox or scratch org")

    def test_production_stops_even_when_listed(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": False, "OrganizationType": "Enterprise Edition"})
        (self.qa / "allowed-orgs.json").write_text(json.dumps({"my-partial-sandbox": SANDBOX}))
        self.stopped("isn't a sandbox or scratch org")

    def test_developer_edition_only_when_listed(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": False, "OrganizationType": "Developer Edition"})
        self.stopped("list it with its org ID")
        (self.qa / "allowed-orgs.json").write_text(json.dumps({"my-partial-sandbox": SANDBOX}))
        code, out = self.play(self.flow("expect(1).toBe(1);"))
        self.assertEqual(code, 0, out)

    def test_unreadable_org_stops(self):
        self.org(org=None)
        self.stopped("Couldn't read my-partial-sandbox")

    def test_changed_org_stops(self):
        (self.qa / "allowed-orgs.json").write_text(json.dumps({"my-partial-sandbox": "00D000000000002AAA"}))
        self.stopped("points at org")

    def test_unlisted_alias_stops_before_asking_any_org(self):
        (self.qa / "allowed-orgs.json").write_text(json.dumps({"other": SANDBOX}))
        self.stopped("isn't in allowed-orgs.json")
        self.assertEqual(self.calls(), [])

    def test_listed_org_runs(self):
        (self.qa / "allowed-orgs.json").write_text(json.dumps({"my-partial-sandbox": SANDBOX[:15]}))
        code, out = self.play(self.flow("expect(1).toBe(1);"))
        self.assertEqual(code, 0, out)

    # --- API helpers ---
    def test_article_helpers(self):
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, title="Holiday hours")
        code, out = self.play(HEAD + """
test('articles', () => {
  sf.createArticle({ Title: 'QA PROJ-21 R1 S3 Demo' }, { categories: { group: 'Topics', names: ['Billing'] } });
  sf.updateRecord('Case', '500000000000001AAA', { Subject: "It's" });
  expect(() => sf.archiveTestArticle('ka0')).toThrow(/left alone/);
});""")
        self.assertEqual(code, 0, out)
        said = [" ".join(c) for c in self.calls()]
        self.assertTrue(any("DataCategoryGroupName='Topics' DataCategoryName='Billing'" in c for c in said), said)
        self.assertEqual(sum('"publishStatus":"Online"' in c for c in said), 1)
        self.assertFalse(any("Archived" in c for c in said))
        self.assertTrue(any(r"Subject='It\'s'" in c for c in said))
        self.org(org={"Id": SANDBOX, "IsSandbox": True}, title="QA PROJ-21 R1 S3 Demo")
        code, out = self.play(HEAD + "test('archive', () => { sf.archiveTestArticle('ka0'); });")
        self.assertEqual(code, 0, out)
        self.assertTrue(any('"publishStatus":"Archived"' in " ".join(c) for c in self.calls()))

    # --- Screen helpers, on local pages ---
    @unittest.skipUnless(CHROME, "needs Google Chrome")
    def test_list_and_search_helpers(self):
        code, out = self.play(HEAD + r"""
// A list of `total` rows that draws 20 more each time its last row is scrolled to. The newest record is last.
const list = (total: number, more = '') => `<button>Select list display</button>${more}
  <div style="height:200px;overflow:auto" id="s"><table role="grid" aria-label="All Open Cases"><tbody id="b"></tbody></table></div>
  <script>let n=0;const b=document.getElementById('b'),s=document.getElementById('s');
  function add(){for(let i=0;i<20&&n<${total};i++,n++){const r=b.insertRow();r.insertCell().textContent='Row '+(n+1)+'.';r.style.height='30px'}}
  add();s.onscroll=()=>{if(s.scrollTop+s.clientHeight>=s.scrollHeight-5)add()}</script>`;
const serve = async (page: any, html: (load: number) => string) => {
  let load = 0;
  await page.route('**/*', (r: any) => r.fulfill({ contentType: 'text/html', body: html(++load) }));
  await page.goto('http://list.test/');
  return () => load;
};
test('draws every row', async ({ page }) => {
  await serve(page, () => list(55));
  const g = sf.listGrid(page, 'All Open Cases');
  expect(await g.getByRole('row').count()).toBe(20);
  await sf.drawAllRows(g);
  expect(await g.getByRole('row').count()).toBe(55);
});
test('waits for rows that arrive slowly', async ({ page }) => {
  // Only the heading at first; a row 4 s later, then another 8 s after that, behind a spinner.
  await serve(page, () => `<table role="grid" aria-label="All Open Cases"><tbody id="b"><tr><th>Subject</th></tr></tbody></table>
    <div class="slds-spinner" id="w" style="display:none">Loading</div>
    <script>const add=(t)=>{document.getElementById('b').insertRow().insertCell().textContent=t},w=document.getElementById('w');
    setTimeout(()=>{add('Row 1.');w.style.display='block'},4000);setTimeout(()=>{add('Row 2.');w.style.display='none'},12000)</script>`);
  const g = sf.listGrid(page, 'All Open Cases');
  await sf.drawAllRows(g);
  expect(await g.getByRole('row').count()).toBe(3);
});
test('finds a late record, sorted last, by reloading', async ({ page }) => {
  const loads = await serve(page, (n) => list(n < 3 ? 44 : 45));
  await sf.listWithRow(page, 'All Open Cases', 'Row 45.');
  expect(loads()).toBe(3);
});
test('waits for a record to go', async ({ page }) => {
  const loads = await serve(page, (n) => list(n < 2 ? 45 : 44));
  await sf.listWithRow(page, 'All Open Cases', 'Row 45.', true);
  expect(loads()).toBe(3); // gone on the second load, and again on the third
});
test('switches a split view drawn as a grid, with a related list open', async ({ page }) => {
  await serve(page, () => `<table role="grid" aria-label="Contacts"><tr><td>x</td></tr></table>
    <button onclick="document.getElementById('m').hidden=false">Select list display</button>
    <div role="menu" id="m" hidden><div role="menuitemradio" onclick="document.getElementById('g').setAttribute('aria-label','All Open Cases')">Table</div></div>
    <table role="grid" id="g" aria-label="Select an item from this list to open it."><tr><td>y</td></tr></table>`);
  await sf.tableView(page, 'All Open Cases');
  await expect(sf.listGrid(page, 'All Open Cases')).toBeVisible();
});
test('searches in the dialog only', async ({ page }) => {
  await serve(page, () => `<input type="search" id="side" aria-label="Search articles">
    <button onclick="document.getElementById('d').hidden=false">Search</button>
    <div role="dialog" aria-label="Search..." id="d" hidden><input type="search" id="top" aria-label="Search Knowledge and more"></div>`);
  await sf.globalSearch(page, 'hello');
  await expect(page.locator('#top')).toHaveValue('hello');
  await expect(page.locator('#side')).toHaveValue('');
});
test('searches again on the same page, reopening a dialog that closed', async ({ page }) => {
  // Once a search has run, the button is named for it, and the next dialog closes by itself the first time.
  await serve(page, () => `<button id="b">Search</button><div role="dialog" aria-label="Search..." id="d" hidden><input type="search" id="top"></div>
    <script>let ran=0,shut=0;const d=document.getElementById('d'),b=document.getElementById('b'),t=document.getElementById('top');
    b.onclick=()=>{d.hidden=false;if(ran&&!shut){shut=1;d.hidden=true}};
    t.onkeydown=(e)=>{if(e.key==='Enter'){ran++;b.textContent='Search: '+t.value;d.hidden=true}}</script>`);
  await sf.globalSearch(page, 'one');
  await sf.globalSearch(page, 'two');
  await expect(page.locator('#b')).toHaveText('Search: two');
});""")
        self.assertEqual(code, 0, out)

    @unittest.skipUnless((EVALS / "node_modules").is_dir(), "npm install in evals first")
    def test_types(self):
        shutil.copy(HARNESS / "tests" / "example.spec.ts", self.pw / "tests")
        shutil.copy(HARNESS / "templates" / "story.spec.ts", self.pw / "tests")
        (self.pw / "tsconfig.json").write_text(json.dumps({
            "compilerOptions": {"strict": True, "noEmit": True, "target": "ES2022", "module": "commonjs", "moduleResolution": "node",
                                "esModuleInterop": True, "skipLibCheck": True, "types": ["node"],
                                "typeRoots": [str(EVALS / "node_modules" / "@types")]},
            "include": ["lib/*.ts", "tests/*.ts", "playwright.config.ts"]}))
        r = subprocess.run([str(EVALS / "node_modules" / ".bin" / "tsc"), "-p", "tsconfig.json"], cwd=self.pw, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
