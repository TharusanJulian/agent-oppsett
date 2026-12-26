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

I switch at about 150,000 tokens, or when a job is finished. I kept forgetting it, so [a small script](#the-reminder-about-a-new-chat) now reminds me.

`/clear` on its own remembers nothing about the job. Only the fixed rules, the memory and the files follow along. With a small hook, two commands and two words are enough:

1. `/ny-chat` writes the handover.
2. `/clear` empties the chat. The hook tells the new chat which file to read.
3. "gå videre" ("go on"), and the agent reads the file and continues.

The hook goes in `~/.claude/settings.json`. If you already have hooks there, add this one next to them:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "clear",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/skills/ny-chat/neste_chat.py",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

It says nothing after an ordinary `/clear`, so a new subject still starts empty.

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

- **Use first what expires first.** Quota that is left when the week or the five hours reset is gone. If there is approved work and a reset within the hour, start a read-only review now. It loses nothing if it is cut off, and it can be resumed after the reset.
- **The one with the most left builds.** The script compares the tightest window of each. If they are about equal, the one that resets first builds, because that quota disappears first. The other one reviews.
- **No idle time.** When one model is stopped, I look at what the other one has left. If it has quota, it takes the next approved job, or finishes the stopped one from the handover. The stopped job waits for its own session only when the limit opens soon, or when something else can be done meanwhile.
- **The effort follows the job, and a script chooses it.** I had written this down as a rule, and still paid for the strongest model to check ordinary texts. Now `codex_niva.py` picks the model and effort, and says what it chose. Extra high is only for one large review, and only when enough quota is left.
- **Plan the week too.** One full five-hour window took about 16 % of my Codex week, so the week holds about six.
- **If one is out for the week,** the other builds alone. A new agent that has not seen the work reviews ordinary changes, and the report says that it was the same model.
- **Under 25% left of the five hours:** start nothing large. **At 15%:** finish the part, update the file, stop.
- **One large job at a time per model.** Three at once once used half of the five hours in under ten minutes.
- **Swap roles from job to job.** Codex builds one and Claude reviews it, then the other way round. The reviewer reads the requirements, the handover and the code, not the whole chat. The one that built it never reviews it alone.
- **Never save on risk.** Login, database, account data and money always get a thorough review. If there is no quota for it, the change waits.
- **A script does the counting.** `skills/team/kvote.py` costs no tokens. Asking a model which model to use does.

## While I am away

- The agent may follow its own recommendation when I do not answer, but only for things that can be undone and that stay on my machine. See `skills/fortsett`.
- A yes covers one thing. Yes to merging is not yes to release.
- Heavy tests wait for each other: `python3 scripts/one-at-a-time.py <command>`.
- I want pictures of what was built, not only a message that the tests are green.

## Before I am asked to say yes

- **Look at it first.** The agent puts the real component on a small page of its own and takes pictures on a phone and a PC. That takes seconds, and it finds what tests miss. A rug was too angular and a bathroom floor far too bright, although every test was green.
- **Test what will be released.** Browser tests run against the production build, not the development server. It is steadier, and it is what people will use.
- **Look at the whole change.** The list of commits and files shows whether the branch holds more than the question says.
- **Say what was not tested.** "The sign-in page answers, but I have not clicked through it" is more useful than "done".
- **Check the subject too.** Two models that agree can both be wrong about a muscle or a nutrient. `skills/fagsjekk` asks for a source for each finding.

## The reminder about who builds

Add this to `hooks` in `~/.claude/settings.json`. If `PreToolUse` is already there, add the object to its list. It applies to all your projects, and stays silent unless Codex should build.

```json
"PreToolUse": [
  {
    "matcher": "Agent",
    "hooks": [
      { "type": "command", "command": "python3 ~/.claude/skills/team/bygger_hook.py", "timeout": 10 }
    ]
  }
]
```

## The reminder about a new chat

This one goes in `hooks` too. If `UserPromptSubmit` is already there, add the object to its list.

```json
"UserPromptSubmit": [
  {
    "hooks": [
      { "type": "command", "command": "python3 ~/.claude/skills/ny-chat/chatvakt.py", "timeout": 10 }
    ]
  }
]
```

I see one line when the chat passes 150,000 tokens, and one more for every 100,000 after that. The agent is told with every message while the chat is long, also after a summary, so it can ask before it starts a new, large job. Questions and small changes go through as usual.

The script reads only the token counts in Claude Code's own log, and never stops a message. The limits are at the top of the file. Whether a job is "large" is still for the agent to judge.
