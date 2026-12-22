# Salesforce QA Kit

A kit for running QA on a Salesforce build with Claude Code. For each build ticket, Claude Code checks the org's metadata against the build spec, drafts the QA Test Steps from the story for a person to approve, writes a Playwright script that clicks through those steps as the right test user, rehearses it until it passes, records screenshots and videos as evidence, and drafts the Jira results for a person to approve.

It's for Salesforce teams: architects, business analysts, admins and QA. Copy it into your own project and set your own names.

**New here?** The [Salesforce QA Kit guide](https://claude.ai/artifact/LCFgFkCgyiF1hr2sEFqEpq) explains how the process works, how to set it up with one line, and what's changed in the kit.

**Status: draft.** The harness helpers and the process were built for Service Cloud projects. The test user script and the example spec have run in a scratch org, and the list, search, record and Knowledge helpers in a Developer Edition org. The helpers for a manager monitoring a chat and the check of who is signed in (`confirmSignedInAs`) haven't been rehearsed from this kit yet, and nobody has followed the setup guide end to end. Fix what you find and send it back as a pull request.

## What QA answers

Every build ticket gets a QA sub-task. QA answers two questions for each one:

| Question | Evidence | How |
| --- | --- | --- |
| Was it built as specified? | A build check: one row per component by metadata type and API name, with what the ticket specifies and what the org has | Claude Code reads the org's metadata, read-only, and compares it exactly |
| Does it behave right? | The evidence each step is tagged for: a query, a screenshot, or a video | Playwright clicks through each flow as the persona's test user |

People approve at four points: the Test Steps before any script, the storyboard before recording, the videos before evidence is shared, and the exact Jira text before it's written. [docs/how-test-steps-flow.md](docs/how-test-steps-flow.md) shows who does what.

## What runs on your computer, and what it touches

Everything runs locally. Nothing is installed in the org, no script holds a password, and evidence reaches the shared folder only after review. Follow the numbers for the order things happen.

![On your computer, Claude Code runs the Salesforce CLI and Playwright with Chrome. Numbered steps 1 to 7 run from reading the story in Jira, through the build check, sign-in, the test run in the sandbox and saving evidence, to publishing evidence to Google Drive and writing Testing Feedback to Jira. The approver approves in chat at four gates.](docs/images/data-flow.svg)

1. **Claude reads the story** and its QA sub-task from Jira, through the Atlassian connector.
2. **The build check.** Claude runs the Salesforce CLI to read the org's metadata and query its records. Read-only.
3. **Sign-in.** The CLI hands Playwright a one-time sign-in link, so no password is stored anywhere.
4. **The test run.** Claude starts Playwright, which drives Chrome through the sandbox, uses Login As to become the persona's test user, and creates the scenario's named test records.
5. **Evidence saved locally:** videos, screenshots and the run summary, for the approver to review.
6. **Publish.** After the review, `publish.sh` copies the round's final evidence to the shared Drive folder.
7. **Testing Feedback.** After the approver approves the exact text, Claude writes it to Jira, with links to the Drive folder.

The approver works with Claude in chat: the Test Steps before step 2, the storyboard before step 4 is recorded, the videos after step 5, and the Jira text before step 7.

## What's in the kit

| Item | What it's for |
| --- | --- |
| [docs/how-test-steps-flow.md](docs/how-test-steps-flow.md) | Who does what, from story to Testing Feedback, and where the handoff to automation is |
| [docs/writing-test-steps.md](docs/writing-test-steps.md) | How to write a QA sub-task's Test Steps: from the story, not the build; Coverage; keeping steps simple; evidence tags; flows. Includes a template to paste into a ticket |
| [docs/project-questions.md](docs/project-questions.md) | Every question to answer to set the kit up for your project, why each matters and where the answer goes. Claude runs it as an interview |
| [docs/tech-stack.md](docs/tech-stack.md) | Each tool, what it does in the process, the version used, and the permissions it needs |
| [docs/setup-guide.md](docs/setup-guide.md) | From a fresh computer to a first rehearsed and recorded scenario: the order to set things up and how to confirm each one works |
| [docs/gotchas.md](docs/gotchas.md) | What went wrong while the process was built, how it showed up, and the fix. Read it before your first run |
| [docs/starter-prompt.md](docs/starter-prompt.md) | A prompt to paste into Claude Code in your project, and a block of QA working rules for your project's `CLAUDE.md` |
| [templates/qa/](templates/qa/README.md) | Everything to copy into your project: the script that creates each tester's own test users from the personas you define, the build check, the check that stops a run outside a sandbox, the data hygiene audit, the evidence index, the publish script, the full-resolution screenshot script, a one-page QA guide for your team and a QA ticket template |
| [templates/qa/playwright/](templates/qa/playwright/README.md) | The Playwright harness inside it: sign-in and Login As, flows with opening and chapter cards, rehearsal with failure snapshots and a storyboard, evidence and video helpers, console, list view and report helpers, traces kept for failed tests, and a spec template |
| [templates/claude-skills/](templates/claude-skills/README.md) | Claude Code skills to copy into your project's `.claude/skills/`: the kit's own Salesforce Playwright QA skill, and Microsoft's Playwright CLI and trace skills |
| [evals/](evals/README.md) | A fixed test of Claude drafting Test Steps and writing specs, with an optional tier that rehearses the spec in a throwaway scratch org. Run it on each new model and before changing a rule |
| [addons/qa-ledger/](addons/qa-ledger/README.md) | Optional. A ledger of every scenario run and what each block of AI work would cost at API list price, rolled up by ticket, story, epic and sprint |

## Where to start

Open the **Code** tab in the Claude desktop app, open your Salesforce project's folder, and paste this line:

```text
Download https://raw.githubusercontent.com/bbold-bb/salesforce-qa-kit/main/SETUP.md with your shell, read all of it, and follow it to set up the Salesforce QA Kit in this project.
```

It checks what's on your computer and installs what's missing (Git, Python with Polars, Node.js, the Salesforce CLI), keeps a copy of this kit at `~/salesforce-qa-kit`, signs you in to your sandbox, and then runs the starter prompt with you. Paste the same line later to update: it shows what changed in the kit and asks before bringing anything into your project.

Or install it as a Claude Code plugin, which also gives every project the QA skill. In the desktop app, add the marketplace `bbold-bb/salesforce-qa-kit` (owner/repo, no `www.` or `https://`), install the `salesforce-qa-kit` plugin, then open your project and run `/salesforce-qa-kit:setup`. In the terminal:

```text
/plugin install salesforce-qa-kit --marketplace bbold-bb/salesforce-qa-kit
```

The setup command runs the same steps as the line above. The plugin can't put the harness in your project on its own: the harness lives in each project and is changed there, so setup copies it in from the reference copy at `~/salesforce-qa-kit`, whose history updates rely on.

To set up by hand instead:

1. Read [docs/how-test-steps-flow.md](docs/how-test-steps-flow.md) for the shape of the process, then [docs/gotchas.md](docs/gotchas.md).
2. Follow [docs/setup-guide.md](docs/setup-guide.md) as far as the example spec running against your sandbox.
3. Open Claude Code in your project and paste the prompt from [docs/starter-prompt.md](docs/starter-prompt.md). Claude interviews you with [docs/project-questions.md](docs/project-questions.md), copies the templates in with your answers, and works your first story with you, starting with its Test Steps.

## What you need

- A Claude plan that includes Claude Code
- A Salesforce sandbox where you're a System Administrator, with Login As turned on. To practise in a Developer Edition org, list it in `allowed-orgs.json` first (see [templates/qa/playwright/README.md](templates/qa/playwright/README.md), Rehearse first)
- macOS (the screenshot helper uses macOS tools; the rest should work elsewhere but hasn't been tried)
- Jira, if Claude will read and write the QA sub-tasks

The kit holds no passwords and stores no sessions. It reads the org's metadata and creates only the test users you approve and the test records its scenarios need.

## What each tool is

What each tool is, what it does in this kit, and where to read more. The [setup line](#where-to-start) installs the ones you're missing.

| Tool | What it is | In this kit | Read more |
| --- | --- | --- | --- |
| Claude Code | Anthropic's AI assistant for working in a project's files, in the Claude desktop app's Code tab or a terminal. It reads and edits files and runs commands, asking before it acts. | Drafts the Test Steps, writes and runs the specs, runs the build check and drafts the Jira text, following the QA rules in `CLAUDE.md` and the QA skill. | [Overview](https://code.claude.com/docs/en/overview) |
| Playwright | Microsoft's free, open-source tool for automating web browsers: it opens pages, clicks, types, checks what's on screen, and records videos and screenshots. | The specs are Playwright scripts. They drive Chrome through Salesforce as each test user and record the evidence. | [playwright.dev](https://playwright.dev/), [Getting started](https://playwright.dev/docs/intro), [Trace viewer](https://playwright.dev/docs/trace-viewer) |
| Google Chrome | Google's web browser. | Playwright drives the installed Chrome rather than a browser of its own. | [google.com/chrome](https://www.google.com/chrome/) |
| Node.js | A free runtime that runs JavaScript and TypeScript outside a browser, with npm to install packages and npx to run them. | Playwright runs on it. Version 20 or later; nodejs.org shows the current long-term support version. | [About](https://nodejs.org/en/about), [nodejs.org](https://nodejs.org/) |
| Salesforce CLI (`sf`) | Salesforce's command-line tool for working with orgs: signing in, querying data, and retrieving or deploying metadata. | Signs in to the sandbox, gives Playwright a one-time sign-in link so no password is stored, reads metadata for the build check and runs the queries. | [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli) |
| SOQL | Salesforce Object Query Language: Salesforce's version of a SQL SELECT statement, for reading records from an org. | Behind every `[Query]` step and the query that confirms each scripted step. | [Reference](https://developer.salesforce.com/docs/platform/salesforce-soql-sosl/guide/sforce-api-calls-soql.html) |
| Python | A free, general-purpose programming language. | Runs `build_check.py`, `test_users.py` and the data checks. Version 3.11 or later; the one some computers come with is older. | [python.org](https://www.python.org/), [Latest version](https://www.python.org/downloads/) |
| Polars | A fast, free Python library for working with tables of data. | Compares what the ticket specifies with what the org has, row by row, checking values exactly as written. | [pola.rs](https://pola.rs/), [User guide](https://docs.pola.rs/) |
| Git and GitHub | Git keeps a history of changes to a folder of files. GitHub hosts those repositories online for sharing and review through pull requests. | The kit lives on GitHub, setup copies it with Git, and your QA files are tracked in your project's repository. | [git-scm.com](https://git-scm.com/), [GitHub getting started](https://docs.github.com/en/get-started) |
| Jira | Atlassian's tool for tracking work as tickets. | Holds the stories and QA sub-tasks with their Test Steps and Testing Feedback. With the Atlassian connector, Claude reads them and, after approval, writes to them. | [Jira](https://www.atlassian.com/software/jira) |
| Google Drive for desktop | Google's app that shows Drive folders in Finder and keeps them in sync. | `publish.sh` copies reviewed evidence into the shared folder through it, and the Testing Feedback links there. | [Drive for desktop](https://support.google.com/drive/answer/10838124) |

## Contributing

Pull requests are welcome: fixes from running the setup guide, new Lightning patterns with their helper, new gotchas, and clearer wording. Keep examples generic (`PROJ-21`, `my-partial-sandbox`, `example.com`), and leave out anything that names a real company, a person or a real org. Open an issue first for a larger change to the process.

## License

MIT, see [LICENSE](LICENSE). The two Playwright skills in `templates/claude-skills/playwright-cli/` and `playwright-trace/` are Microsoft's, copied unchanged, and keep their own Apache 2.0 license (the `LICENSE` and `NOTICE` files in each folder).

## Change Log

| Date | Change |
| --- | --- |
| 2026-12-11 | First public release |
| 2026-12-12 | Review page videos fill the window; the QA skill's Audio cue says what the voice reads and how long new wording takes |
| 2026-12-12 | Claude Code plugin marketplace and `/salesforce-qa-kit:setup`, which runs `SETUP.md` from the installed plugin; plugin 0.2.0 |
| 2026-12-12 | General wording: "your computer" instead of "your Mac" in the README, setup guide, `SETUP.md`, gotchas, the data-flow diagram and the screenshot helper. macOS stays named only where it is a requirement or a step that exists only there |
| 2026-12-22 | Three fixes: a failed soft check (`expect.soft`) fails its step; attempt numbers are never reused, and a round whose first attempt stopped in setup can be tried again; every run, `test_users.py` and `build_check.py` stop unless the org is a sandbox (`lib/orgGuard.ts`, `org_guard.py`, optional `allowed-orgs.json`). `build_check.py --production` allows a read-only check of production. A Developer Edition org runs only when `allowed-orgs.json` lists it |
| 2026-12-22 | Flow error emails: a step whose flow crashed fails, every run ends with a CHECK EMAIL line, and any error email stops the ticket's runs (harness README, the skill, the `CLAUDE.md` rules block) |
| 2026-12-22 | Page layout changes get a screenshot step per record type and persona (`docs/writing-test-steps.md`, the skill) |
| 2026-12-22 | New helpers: `listWithRow` and `drawAllRows` for lists, `globalSearch`, `confirmSignedInAs`, `updateRecord`, `createArticle` and `archiveTestArticle`, and for chat `chatIsClear`, `onlineNow`, `composer`, `monitorChat`, `monitorWindow` and `openMonitoredChat`. `tableView` takes the list's label |
| 2026-12-22 | Evidence files can be named for what they show (`PROJ-21-S8-billing-agent.png`), and `session_cost.py` finds a session that ran in a git worktree |
| 2026-12-22 | A one-page QA guide (`templates/qa/how-we-qa.md`) and a QA ticket template (`templates/qa/qa-ticket-template.md`). Plugin 0.3.0. |
| 2026-12-22 | Documentation brought up to date: four approvals everywhere, not two or three; which orgs QA runs in, with Developer Edition orgs; three example personas; what has and hasn't run against Salesforce |
