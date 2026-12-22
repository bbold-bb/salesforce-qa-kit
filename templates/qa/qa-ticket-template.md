# QA ticket template

Paste each block into the matching field of a QA sub-task, then fill in the angle brackets. [How we QA](how-we-qa.md) lists the steps in order. Make every ticket key a link. Use plain user words in the flows, and keep API names for the build check.

## Description

```text
QA of <build key> (<build ticket name>) in <sandbox>, once its smoke test passes.

How
- Run the Test Steps on this sub-task, with made-up records only.
- Publish each round's evidence to <QA Evidence folder> and link it from Testing Feedback: a build check (what <build key> specifies against what the org has), and the evidence each step's tag names.
- Test records stay in <sandbox> as the record of the testing, named by ticket, round and step.
- Testing Feedback holds the build check and the final round, each dated, with the result, who the steps ran as, and links to the records and the evidence. Nothing is attached here.
- If anything fails, reopen <build key> with what failed. Don't create a new ticket.

Done when
- Every step passes, Testing Feedback is written, and this sub-task is Done.
```

## Test Steps

Use the template at the end of the QA kit's `docs/writing-test-steps.md`. The same page explains the evidence tags, the flows and the Coverage section. Before you ask for approval, check that:

- the steps are numbered 1, 2, 3 across the whole ticket, flows included, with no gaps;
- each step has one action and one expected result, and names the criterion it proves;
- people are named by role or full name, never by a letter;
- a change to a record page has a [Screenshot] step per record type and persona;
- Coverage lists every criterion of the story, in order.

## Testing Feedback

```text
Build check, <date>: <n> of <n> compared properties match <build key>, <n> recorded. <build check file, linked>

Round <n>, <date>, <sandbox>: Pass. Steps <n> to <n> run as <test user>, in <n> videos. <evidence folder, linked>
- Step 1: <what the build check showed>.
- Step 3: <what was seen, in the step's own words>. <record link>
- Step 4: <what was seen>. <record link>

Log in to <sandbox> (<login link>) as <test user> to open the records in this state.
```

- Two entries only: the newest build check, then the final passing round. Earlier rounds and attempts stay in the run summary.
- Say who the steps ran as, never how they were run.
- If the Test Steps changed for this round, add a sentence saying what changed, when, and who approved it.
