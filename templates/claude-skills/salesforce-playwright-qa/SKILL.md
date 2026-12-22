---
name: salesforce-playwright-qa
description: Use when writing, fixing, running or debugging the project's Playwright QA specs in <harness path>, when finding locators on a Salesforce Lightning page (consoles, list views, related lists, lookups, record pages, picklists, reports), or when reading a failed run's trace. Points at the harness's helpers and rules so console and list view behaviour isn't worked out again.
---

# Salesforce Playwright QA

The harness is in `<harness path>` (for example `qa/playwright/`; the setup step fills this in). Run every command below from that folder. Its README is the source for how a run works (rounds, attempts, flows, evidence, publishing); this skill only says where to look and what not to do.

## Before writing or fixing a spec

0. For a new story, the QA sub-task's Test Steps come first: draft them from the story's acceptance criteria (not the build sub-task), as flows with a user, criterion and evidence tag on each step and a Coverage section, and get the approver's go on the text before writing the spec (README, Adding a story; the kit's `docs/writing-test-steps.md`). If the build adds or moves fields, sections or actions on a record page, the steps include a `[Screenshot]` for each record type it shows on, as each persona who uses the page.
1. Read the README sections **Console and report patterns**, **Navigation and list views** and **Adding a story**.
2. Start a new spec from `templates/story.spec.ts`, not from an older spec: older ones can predate a rule. Copy the approved steps and their evidence tags into `SCENARIOS` word for word.
3. Use the helpers in `lib/salesforce.ts` rather than writing the interaction again:

| Need | Helper |
| --- | --- |
| The persona's test user on this machine, for every place a spec needs a user's name (README, Test users) | `testUser('Agent')` from `lib/testUsers` |
| Sign in and become the persona's test user, landing on a page | `signInAs(browser, user, path)` |
| A second user in the same video | `switchUser`; `clearOrgBrowserData` first if the user's access changed mid-run |
| A page by URL when getting there isn't under test | `appPath`, `listViewPath`, `reportPath`, `recordPath`, then `goTo` |
| A list view in table view, narrowed to the round's QA records, and a row in it | `tableView`, `listSearch`, `listGrid`, `listRow` |
| A record made or changed moments ago, on a list or gone from it (the list's search can lag minutes behind) | `listWithRow`; `drawAllRows` before any check that a row is absent |
| Global search | `globalSearch` |
| A screenshot that has to show who ran it, after opening a page by URL | `confirmSignedInAs` |
| Test data in place before a step: a changed record, a Knowledge article | `updateRecord`, `createArticle`, `archiveTestArticle` |
| A chat run's start, and a manager monitoring a chat (README, Chat) | `chatIsClear`, `monitorChat`, `openMonitoredChat` from `lib/chat` |
| A picklist value, the values it offers, a lookup | `pickValue`, `picklistOptions`, `pickLookup` |
| A related list, its New form, a row (table or card), a row action | `relatedList`, `newFromRelatedList`, `relatedRow`, `rowAction` |
| Console subtabs | `closeSubtab`, `selectSubtab` |
| A record opened as a workspace tab of its own, or other tickets' records whose tab labels carry only an autonumber | `closeWorkspaceTab`, `closeWorkspaceTabs` |
| A page section, an inline edit, Change Record Type, Change Owner to a queue | `recordSection`, `editFieldInline`, `changeRecordType`, `changeOwnerToQueue` |
| A report from its folder, its frame, every group showing | `openReportFromFolder`, `reportViewer`, `hideDetailRows` |
| A report's date range, a row far down a report | `setReportDateRange`, `scrollReportTo` |
| A screen flow's radio answer or tick list item, and which items are ticked | `pickAnswer`, `tickItem`, `tickedItems` |
| A screen flow in a dialog: open it, move on, its blocking message, close it; a checkbox that takes no click | `openFlowDialog`, `topDialog`, `flowNext`, `flowError`, `closeDialog`, `tickByKeyboard` |
| One record passed between users (README, Handoffs between users) | `switchUser`, `waitForValue`, `showNotification` |
| A sentence in a rich text editor, and rich text read by query as plain words | `replaceInRichText`, `plainText` |
| A wait that's nothing to watch in a video | `waiting(() => ...)` from `lib/videoCuts` |
| A step that sends email from a sandbox with email off | `withEmailOpen`, and `closeEmailIfOpen` in `afterAll` |
| A browser context the spec opens itself, so failure snapshots include it | `trackContext` |

4. Find elements by role and label, the way a person reads the screen. Never by position, generated IDs, XPath or CSS classes: XPath doesn't reach inside shadow roots, and Salesforce changes its internal markup between releases.
5. Every step checks its result by query as well as on screen. Wait for the result on screen first, then query: a query holds up the video.
6. When a new console or list view behaviour turns up, add a helper and a row to the README's patterns table in the same change.

## Rehearse, then record

Never find out how a screen behaves inside a recorded round. In this order:

1. For each screen the spec touches that no helper covers, look at it first with the CLI (next section) and take the locators from its accessibility tree.
2. Rehearse until every step passes: `QA_ROUND=R0 QA_REASON=rehearsal npm run qa -- <ticket>`. No video, its own folder, left out of the ledger's figures (README, Rehearse first). Rerun one flow with `--grep F2` while fixing it, then the whole spec once before recording.
3. When a step fails, read `failures/A<n>-<step>.aria.yml` in the rehearsal folder first: it holds the address and the role and name of everything each open page showed. Search it for the label you expected (`grep -n -i "owner"`), don't read it whole, and open the trace only if it doesn't answer the question. Fix every problem the snapshot shows for that step in one edit, not one per run.
4. **Keep going while it progresses.** Rehearse, fix from the snapshot, and rehearse again without checking in with the approver, as long as each failure is at a new point: the run prints KEEP GOING. Rerun only the failed flow (`--grep F2`) when it can run on its own, so earlier flows don't make new records each time. Stop and take it to the approver, with the snapshot, what was tried and the options with a recommendation (another way to do the step, proving it by query, or changing the step), when:
   - the run prints STOP: the step failed twice in a row at the same point, or ten times in a row;
   - the page shows what looks like a build problem rather than a script one, such as the wrong records or a rule not firing: that's a finding, not something to script around;
   - an hour of rehearsing the ticket has passed without a green run.
   Report once at the end, with a table of the attempts: where each failed, the fix, and whether it got further.
5. Show the approver `storyboard.md` from the last green rehearsal, with its screenshots, and get their go on the card wording and framing.
6. Record once: the real round with its real reason. If it fails on the script, fix it and go back to step 2 before another recorded attempt.

**Flow errors stop the ticket's runs.** A flow that fails emails an error to an admin, sometimes even when it catches the error and the step passes (README, Flow error emails). Before the first run, list the steps where a flow is expected to refuse or fail, read what the flow does there, and run those once. After every run that uses a flow, check the mailbox from the time on the run's CHECK EMAIL line, or ask the person to if you can't read it, and wait for the answer before running again. On any error email, or a step that fails with "STOP, flow error", don't rerun: find the cause and take it to the approver with a suggested fix.

**One run at a time, rehearsal or recorded.** Every run takes a lock before any spec starts. If another run holds it, yours names that run and waits up to 30 minutes (`QA_WAIT=<minutes>` changes it, `QA_WAIT=0` stops at once), so start it in the background and don't watch `ps`. Never delete the lock. The CLI below doesn't take it: don't use the CLI as a test user while a run is going.

Pick the attempt reason honestly: `script-fix` when the script was wrong, `steps-changed` when the approved Test Steps changed and the script followed them, `flaky` when nothing changed.

## Finding a locator on a live page

Use the Playwright CLI (the `playwright-cli` skill lists its commands; run them as `npx playwright cli ...`). Always the installed Chrome, a named session, and the sf CLI's one-time sign-in URL read inside the shell so it never prints. Replace `<sandbox alias>` with the QA sandbox's sf CLI alias:

```bash
U=$(FORCE_COLOR=0 sf org open --url-only --path /lightning/page/home -o <sandbox alias> --json | python3 -c "import json,sys;print(json.load(sys.stdin)['result']['url'])") && npx playwright cli -s=sfqa open --browser chrome "$U" | sed -E 's#https://[^ )]*(frontdoor|singleaccess)[^ )]*#<one-time-url>#g'; unset U
npx playwright cli -s=sfqa find "Search this list"
npx playwright cli -s=sfqa generate-locator e314 --raw
npx playwright cli -s=sfqa close && npx playwright cli -s=sfqa delete-data && rm -rf .playwright-cli
```

`goto` needs the full Lightning host, not a bare path. `find` and `snapshot` show the accessibility tree, which is what role and label locators match. To capture a sequence a person clicks through, open with `--headed`, then `recording-start`, and `recording-stop` prints the steps as Playwright code; rewrite them with the helpers before they go into a spec. Only the QA sandbox, never production, and nothing saved with `state-save`.

## When a run fails

A failed test keeps a trace in `test-results/<ticket> <round> <start time>/<test>/trace.zip` (`QA_TRACE=on` keeps one for a passing run too). Each run has its own folder and none is cleared, so earlier runs' traces are still there; they stay on this machine. Read it with the `playwright-trace` skill: `npx playwright trace open <zip>`, then `errors`, `actions`, `console` and `requests`. `trace snapshot` needs Playwright's own headless browser, which the harness doesn't install; for the page itself, open the zip at trace.playwright.dev in Chrome, which reads it locally.

## Handing back videos

After a recorded round (a rehearsal has no video), give the person each video in the round's `videos/` folder two ways:

1. In chat, sent as a file.
2. Under it, a one-line `bash` block that opens it in Chrome, which has full screen, picture-in-picture and playback speed. In the Claude desktop app the block gets a Run button. Give the video's full absolute path, quoted:

```bash
open -a "Google Chrome" "/full/path/to/evidence/.../videos/PROJ-21-F1.webm"
```

Don't use a markdown link for this: in the desktop app a link to a local file opens in the app's file pane, not in Chrome.

When a round leaves more than two videos, also write one review page and give one Chrome command for it in place of one per video; still send the videos in chat. Write it to `test-results/review-<ticket>-<round>.html`, never inside `evidence/`, so it is never published. One `<video controls preload="metadata">` per video with its absolute `file://` path, headed by the flow's name and whether it passed, plus 1x, 1.5x and 2x speed buttons. Make each video as large as the window allows: the page has no max width, and each video is `width:100%` with `max-height:88vh`, so a whole frame shows without going full screen.

## Audio cue

Videos are silent by default. Two kinds of sound can be turned on for a run; neither is ever on unless the person asks for it on that run or round. Mention them once when handing back the first videos of a round recorded without sound. Any other `QA_AUDIO` value stops the run.

- `QA_AUDIO=chime`: a soft chime as each title card comes up (the opening card and each scenario's card, not short captions), to pull a viewer's attention back.
- `QA_AUDIO=voice`: the cards read aloud in a cloned voice (only a voice whose speaker has agreed), by persona, never by a test user's name (harness README, Voice narration). The opening card says the story, what the flow does and who it runs as; each step's card says its title; a flow that moves to another person's page says "Now as" that person. It needs Chatterbox set up and `QA_VOICE_SAMPLE` pointing at the project's voice sample; if either is missing, say so rather than recording without it. Set it on the rehearsal too, so the lines are spoken ahead and the recorded run finds them ready. New wording takes the voice model from a few seconds to a few minutes a line, at the end of the run.

```bash
QA_AUDIO=chime QA_ROUND=R1 QA_REASON=first-run npm run qa -- <ticket>
QA_AUDIO=voice QA_VOICE_SAMPLE=<sample.wav> QA_ROUND=R0 QA_REASON=rehearsal npm run qa -- <ticket>
```

## Rules

- **Sandboxes only.** A run, `test_users.py` and `build_check.py` stop on any org that isn't a sandbox, a scratch org or a Developer Edition org listed in `allowed-orgs.json`. Don't work around it or add an org to `allowed-orgs.json` yourself: say what it reported. `build_check.py --production` is only for a read-only check the person asked for.
- **Traces and `.playwright-cli/` stay on this machine.** They hold the page, the network and the session. Never publish, attach or commit them; both are gitignored.
- **No Playwright Test Agents healer, and no `test.skip`, `test.fixme` or loosened check to make a run pass.** A script change is a `QA_REASON=script-fix` attempt that is rerun and reviewed like any other.
- **Never type a test user's name in a spec** outside `testUser(...)`: titles, cards, queries and expected owners use its result. Don't change `test-users.local.json` partway through a recorded round. If a run says there are no test users, show the person the `test_users.py` plan; creating users is their call.
- **Name people by role or full name, never a letter,** in cards, captions, step titles and Test Steps.
- **Test Steps say where to start:** a Before you start section and where each flow starts (docs/writing-test-steps.md in the kit).
- **No stored sessions or passwords.** Don't add `storageState` files or a setup project that saves one.
- **The script follows the approved Test Steps.** If a run shows a step is wrong, take it to the approver as a change to what's tested; don't change the step in the script on your own.
- Set every subagent's model explicitly, per the project's `CLAUDE.md`.
