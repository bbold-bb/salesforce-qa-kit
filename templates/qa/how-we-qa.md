# How we QA on this project

One page for anyone running QA on a build ticket: what to do, in order, and what the ticket holds when you're done. The detail behind each step is in the [Playwright README](playwright/README.md) and this folder's [README](README.md). Fill in tickets from the [QA ticket template](qa-ticket-template.md).

Fill in the angle brackets once, when you set the project up.

## Where it runs

- **Run QA from this repository,** in `<qa folder>`. The build check, rehearsals, recorded rounds, evidence index and publish script all live here.
- **Test in `<sandbox alias>`, with made-up data only:** `example.com` addresses, and records named `QA <ticket> R<n> S<step> <what>`. Test records stay in the org.
- **Sign in through the sf CLI, then Login As your own test users.** No passwords anywhere. If you have no test users yet, run `test_users.py` first (Playwright README, Test users).

## The six steps

1. **Write the Test Steps on the QA sub-task, from the story.** Draft them from the story's acceptance criteria, not from the build sub-task: where to start, step 1 the build check, then queries and flows with an evidence tag each, then Coverage with one bullet per criterion. `<approver>` approves the steps before any script is written.
2. **Run the build check.** It compares what the build sub-task specifies with what the org has, one row per component. Add the ticket's checks to `build_check.py` first. Every row should be Match or Recorded before you go on. From `<qa folder>`, retrieve the metadata the check reads (the command is in [README](README.md)), then run it on the folder that holds `package.xml`:

   ```bash
   python3 build_check.py <QA ticket> --retrieve <folder that holds package.xml>
   ```

3. **Rehearse.** Copy `playwright/templates/story.spec.ts` to `playwright/tests/<QA ticket>.spec.ts` and script the approved steps. From `playwright/`, run it as round R0, with no video, until every step passes. Then `<approver>` approves the storyboard: the title cards and screenshots, in the order the video will show them.

   ```bash
   QA_ROUND=R0 QA_REASON=rehearsal npm run qa -- <QA ticket>
   ```

4. **Record.** Run round R1 once, with video.

   ```bash
   QA_ROUND=R1 QA_REASON=first-run npm run qa -- <QA ticket>
   ```

5. **Review and publish.** Watch every video: each should follow the story, show what its step expects, and show only test records. Then go back to `<qa folder>` and run `publish.sh` from your own terminal.

   ```bash
   ./publish.sh "evidence/<epic>/<QA sub-task>/<round folder>"
   ```

6. **Write Testing Feedback and close.** Use the template's two entries: the build check, then the final passing round. `<approver>` approves the exact text. Then move the QA sub-task to Done.

After every run that uses a flow, check `<mailbox that gets flow errors>` for "An error occurred with your ... flow". If there are any, stop and find the cause before running again (Playwright README, Flow error emails).

If a step fails because of the build, reopen the build sub-task with what failed. Don't open a new ticket. The retest is the next round.

## Where evidence goes

Published evidence goes to one shared folder, `<link to the QA Evidence folder>`, laid out as epic, then QA sub-task, then round. Every tester's rounds land in the same tree:

```
QA Evidence/
  E1 Example Epic/                              epic: number and name
    PROJ-21 E1.1 Example Case intake/           QA sub-task: key, story number, short name
      PROJ-21-build-check-2026-01-05.md         the newest build check
      2026-01-05 my-partial-sandbox R1/         round: date, org, round
        videos/  screenshots/  queries/
        evidence-index.csv  run-summary.md
```

**The names come from the spec.** `EPIC_FOLDER` and `TICKET_FOLDER` at the top of the spec name the folders, and `publish.sh` copies them as they are. Check them against the folders already there before the first recorded round: a misspelled epic makes a second folder beside the real one.

**Set it up once on your machine.** Install Google Drive for desktop, find the QA Evidence folder in Finder, and put its full path in `.drive-dir` in this folder. That file is gitignored, so each tester has their own.

## Before you mark it Done

- [ ] The QA sub-task has its own Test Steps, approved by `<approver>`, ending with Coverage.
- [ ] Every step was run. A step that can't be run is in Coverage with the reason.
- [ ] There is a build check, and it's published with the round.
- [ ] A build that changed a record page has a screenshot per record type and persona.
- [ ] Every flow with a [Video] step has a video, published and watched.
- [ ] The round is in the shared folder under the right epic and QA sub-task.
- [ ] No flow error emails came from the final round, or the cause is known and accepted.
- [ ] Testing Feedback has the build check entry and the final round only. It says who the steps ran as, not how they were run.
- [ ] Setup wasn't changed to show how Salesforce behaves.

## Why the rules are this way

| Rule | Why |
| --- | --- |
| Steps come from the story, not the build | The build check answers "was it built as specified", and the flows answer "does it do what's needed". A build that drifted then fails a flow, rather than being written into one |
| A build check on almost every ticket | It covers every value on every record type. A video shows one path working |
| Video for anything that depends on actions | A screenshot can't show a save being blocked |
| A screenshot for every page layout change | A field can exist and hold a value without ever being placed on the page |
| Rehearse before recording | Finding out how a screen behaves doesn't use up a recorded round |
| Evidence in one shared folder, not attached to tickets | One place to open it, by epic, ticket and round |

## Change Log

| Date | Change |
| --- | --- |
| <date> | Set up from the QA kit |
