# From one chat to the next

[Norsk](README.no.md)

An agent only knows what is in the chat, and everything in the chat is sent again for every response. So I keep chats short and write down where the job stands. This is how I do it.

## Which one, when

| Situation | What I do | Why |
|---|---|---|
| The job is finished | `/clear`, or a new terminal | The next job does not need the old chat |
| The job is not finished, but the chat is long | `/ny-chat`, then `/clear` | The state is in a file I can read and correct |
| In the middle of something that cannot be split | `/compact` | The agent makes a summary and goes on. Details can get lost |
| Many files to search, and I only need the answer | A subagent with a small model | The files stay in its chat, not in mine |
| A quota is running low | The other model goes on from the same file | The work does not stop halfway |
| Something runs in the background | Wait before switching | The result comes back to the chat that started it |

I switch at about 150,000 tokens, or when a job is finished.

## The handover file

One file per job, at most 60 lines. It is written along the way, because a quota can end in the middle of a sentence. A made-up example:

```md
# Shop: search on the front page

Goal: customers find a product by name, also with a typo.
Next step: fix the failing test in search.test.ts. Folder: ~/shop-search, branch feature/12-search.

Done and checked: the search itself (commit 4f1c2aa, 31 tests passed).
Not tested: phones. The full test suite has not been run.
Left: 1) the test, 2) review by the other model, 3) the full test suite.

Approvals: "yes, merge #12 when the tests are green" (3 March). Does not cover release.
Open question: should sold-out products be shown?
Promised: say when there are pictures to look at.
Traps: the test database must be started first, or every test fails.
```

Two rules make it work:

1. **The file says what was meant. The code says what is true.** The next agent checks `git status` and runs the tests before it goes on.
2. **Approvals are quoted.** "It was approved" is not enough. The next agent must be able to see what I said yes to, and what I did not.

## Getting the most out of two subscriptions

- **Use first what expires first.** Quota that is left when the week resets is gone.
- **Under 25% left of the five hours:** start nothing large. **At 15%:** finish the part, update the file, stop.
- **One large job at a time per model.** Three at once once used half of the five hours in under ten minutes.
- **Never save on risk.** Login, database, account data and money always get a thorough review. If there is no quota for it, the change waits.
- **A script does the counting.** `skills/team/kvote.py` costs no tokens. Asking a model which model to use does.

## While I am away

- The agent may follow its own recommendation when I do not answer, but only for things that can be undone and that stay on my machine. See `skills/fortsett`.
- A yes covers one thing. Yes to merging is not yes to release.
- Heavy tests wait for each other: `python3 scripts/one-at-a-time.py <command>`.
- I want pictures of what was built, not only a message that the tests are green.
