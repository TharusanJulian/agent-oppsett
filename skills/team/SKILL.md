---
name: team
description: Build one development task with Claude Code and OpenAI Codex as a small team - Claude plans and builds, Codex reviews read-only, Claude fixes what it can confirm, the user approves. Use for an ordinary or large feature or bug fix, when the user says "neste" or asks for the next task from the queue, gives two independent tasks, or asks for Claude and Codex together. Not for questions, research, reviews of existing work, text changes or tiny fixes.
argument-hint: "[#issue or task | neste] [| second, independent task for Codex]"
allowed-tools: Bash(/usr/bin/python3 -I "${CLAUDE_SKILL_DIR}/kvote.py")
---

# Team: Claude builds, Codex reviews

Task from the user: $ARGUMENTS

You are the lead. Answer in the user's language. The repository's own rules (AGENTS.md, CLAUDE.md, docs/HANDOFF.md) win over this file.

## Quota and models

Run this first, together with the checks in step 0. It prints the recommendation for right now:

```bash
/usr/bin/python3 -I "${CLAUDE_SKILL_DIR}/kvote.py"
```

If it cannot run, use the session's model and the default Codex model, say so in one line, and go on.

Follow it for the size of this task; do not recalculate or debate it. An explicit model choice from the user always wins.

- **Claude:** this skill does not switch the session's model. If the recommendation differs from it, say so in one line before starting, with the exact command, e.g. `/model claude-sonnet-5-6` (and `/effort xhigh` if the effort matters), then continue without waiting. Typed like that, both are also saved as the default for new sessions; `/model` with no name, then `s` on the row, changes this session only.
- **Codex:** the script below makes the choice. The rules under "Two independent tasks" still apply when both build at once.
- **Who builds:** run `kvote.py` before every build job and every new agent that writes code, not only at the start of the session, and follow "Neste byggejobb" ("next build job"). If it says Codex, start `codex_niva.py bygg` and let Claude review. This also holds when Codex is at `spar`: `spar` is about pace, this compares what the two have left. To choose the other one, tell the user why in one line. The hook `bygger_hook.py` gives the same reminder.
- **`spar` for Codex:** review only risky changes, and say in the report when the review was skipped. **`stopp`:** skip the review and say so, or for Claude: hand over as described below, or wait for the reset.
- **Never save quota on risk:** changes to login, permissions, migrations, account data or money always get a Codex review with the strongest Codex model at `high`, whatever the level. If the quota does not allow it, tell the user the review is missing and let them decide whether to wait.
- **Always start Codex through the script; do not choose its model or effort by hand:** `/usr/bin/python3 "${CLAUDE_SKILL_DIR}/codex_niva.py" <job> exec …`. It picks both from the job and the quota, prints the choice, and passes the rest on to `codex`. Exit code 75 means that the quota is used up: follow the handover rules below.

  | `<job>` | Use | Gives |
  |---|---|---|
  | `auto` | review of a change; it looks at the changed files in git | `kontroll`, `bygg` or `risiko` |
  | `kontroll` | ordinary review, small build, text | `gpt-6.2-sol` at `medium` |
  | `bygg` | large build, or fixes across many files | `gpt-6.2-sol` at `high`, or `medium` when the quota is low |
  | `risiko` | login, permissions, migrations, account data, money | `gpt-6.3-astra` at `high`, also when the quota is low |
  | `full` | one review of a large release, or a bug that has resisted two attempts; run it alone | `gpt-6.3-astra` at `xhigh`, or `high` under 50 % of the five hours or 40 % of the week |

  `auto` judges by file names and size only. If the change is risky in a way the names do not show, write `risiko` yourself.

- **Plan the week, not only the five hours.** One full five-hour window costs about 16 % of the Codex week (measured 25.12.2026), so a week holds about six. Split what is left of the week over the days until it resets. Spend above that only for the largest approved job, or on the last day.
- **Use what is about to expire:** when a limit resets within the hour and approved work is waiting, start that work now instead of waiting for the reset. Pick a job that loses nothing if it is cut off: a read-only Codex review first, risky changes before others, then a small part of a build with a handover file. If it stops, resume it after the reset (point 5 under the handover). This goes before the 25 % rule below for read-only jobs only, and never permits starting work the user has not approved. While one heavy test suite holds the machine, reviews and writing code go on beside it.
- Old or unknown figures: mention it in one line and go on. Unknown is not a reason to wait: a read-only review is a cheap way to find out.

### Handover: when a quota runs low

A limit can stop a model in the middle of a sentence, and the meter can lag behind. So the handover is written along the way, not at the end.

1. **Whoever builds keeps a handover file from the start:** `~/.claude/handover/<repo>-<issue>.md`, at most 30 lines, updated after each finished part: done, left, decisions, checks with their results, and what is half-finished in which file. No secrets or personal data. For Codex: create the folder first, add `--add-dir ~/.claude/handover`, and put this rule in the prompt.
2. **Under 25 % left of the five hours:** start nothing large with that model. Give it a small task, or give the task to the other one. Run `kvote.py` again before each large start, and start one large Codex job at a time: three at once used half of the five hours in under ten minutes.
3. **Around 15 % left:** finish the part in progress, update the file, stop. Two things make sure it is noticed: start `/usr/bin/python3 -I "$HOME/.claude/skills/team/kvotevakt.py" begge` in the background together with a large job (it warns the user at 25 % and ends at 15 %, and its end is your signal), and tell the builder in the prompt to run `kvote.py` after each finished part and stop by itself at 15 %. The other model goes on in the same branch and folder. Make sure the first one has stopped before the second starts: only one writes at a time.
4. **The one that takes over checks for itself:** read the file and `git diff`, then run the tests again. The file says what was meant, the code says what is true.
   **No idle time when one model is stopped.** Run `kvote.py`, look at what the *other* model has left and when both reset, and take the first row that fits:

   | Situation | Do this |
   |---|---|
   | Both are low | Point 5 |
   | Other approved work does not depend on the stopped job | The model with quota takes that work now. The stopped job resumes in its own session when the limit opens (background command with `resume`), because it still has its context |
   | The stopped job blocks everything else, and little is left of it | The other model finishes it now, from the handover file and `git diff`, not from the chat |
   | It blocks everything else, much is left, and the limit opens within 30 minutes | Wait for it; let the other model prepare the next step: tests, docs, pictures, the pull request text |
   | It blocks everything else, much is left, and the wait is longer | Hand over if the other model has more than 25 % of its five hours. Under that, only small jobs |
   | The other model has a lot left and resets soon | Give it the largest approved job first, and up to two writers in separate worktrees |
   | A model is out for the week | The other one builds everything. For an ordinary change, a new subagent that has not seen the work reviews it, and the report says that it was the same model. Risky changes follow point 6 |

   A review waits for the model that did not write the code, but the work does not: go on with the next job in another worktree while the review is pending, and merge when it is done. Heavy test suites still run one at a time.
5. **Both low:** let the work wait until the first limit opens, and tell the user when that is. A stopped Codex run goes on with `codex exec <same options> resume <session id> "<go on>"`; the id is at the top of its log.
6. **Risk does not change hands:** login, permissions, migrations, account data and money still get a review by the model that did not write the code. If both wrote, each reviews the other's part.

The rule in step 0 comes first: in a repository where Codex is not allowed, Claude waits for its own reset instead of handing over. Tell the user about a handover in one line. Delete the file when the work is merged.

## 0. Check first

- No task given: ask which one, and stop. The task is `neste`: see "Next from the queue" first.
- Code goes to Codex only in the user's own repositories: owner `<your-github-user>` in `git remote get-url origin`, or no remote. Anywhere else, work without Codex and say so, unless the user has allowed it for that repository.
- `codex login status` must say it is logged in. If not, tell the user to run `! codex login`, and stop.
- Read the repository rules. For an issue number, read it with `gh issue view` and check that a merged PR has not already solved it.
- If the task is tiny (a text change, one obvious line), say that a team is not worth the tokens, do it alone and skip step 3.

## 1. Plan

Write 3-5 acceptance criteria and a short plan. Ask the user only if a decision is truly theirs. For login, permissions, migrations, account data, money or a large change, show the plan and wait for a yes before building. Get a Codex critique of the plan only when the change touches login, permissions, stored data, migrations or money.

## 2. Build

Work on a branch or worktree as the repository rules say, never in a checkout that holds someone else's uncommitted work. Write tests for the behaviour, and run the relevant checks. Never start a heavy suite while another one runs on the machine (`pgrep -fl "scripts/verify.mjs|playwright test"`). For large or risky changes, run the repository's full local suite before reporting.

## 3. Codex reviews, read-only

Commit locally on the feature branch only if the repository rules and the user allow it; otherwise review the working tree. Run from the checkout with the changes, with Bash `run_in_background: true`, and give the output file a unique name in a temporary folder:

```bash
/usr/bin/python3 "${CLAUDE_SKILL_DIR}/codex_niva.py" auto exec --sandbox read-only -o "<tmp>/codex-review.md" "<prompt>" </dev/null
```

The prompt must contain:
- the acceptance criteria, and how to see the change (`git diff <base>...HEAD`, or `git diff HEAD` plus untracked files);
- "Review only. Do not edit files. Report at most 7 findings that are real bugs, security problems, data loss or unmet criteria. For each: severity, file:line, the input or state that fails, and why. No style comments. Say 'no findings' if there are none."

Do not tell Codex what you think is right or wrong with the code. Never send secrets, `.env` contents or real personal data. If Codex fails or hits its limit, say so and continue without it; never claim a review that did not happen.

## 4. Fix what you can confirm

Check each finding yourself against the code, preferably with a failing test. Fix confirmed ones, reject the rest with one reason each. Do not rewrite working code because a reviewer prefers another style. One review round is normal; run a second only after a large or risky fix. Never more than two.

## Learn from each job

Log it, one line per review round, so it can be seen what the reviews are worth:

```bash
/usr/bin/python3 -I "$HOME/.claude/skills/team/logg.py" ferdig <issue or name> bygg=Codex sjekk=Claude funn=7 ekte=5
```

`ekte` counts only findings confirmed against the code. A fault found after the merge: `logg.py slapp <issue> "<what the user would notice>"`. No secrets or personal data.

**The same kind of mistake twice becomes a check, not a reminder:** a test, a lint rule or a commit check in the repository, proposed as its own small issue. Use a line in CLAUDE.md or a skill only when it cannot be checked by a program, and then replace an older line if one no longer helps.

## 5. Report

Keep it short: what changed, which checks ran and their result, a table of Codex findings (confirmed and fixed, or rejected and why), and what the user must decide. Do not push, open a PR, merge or deploy unless the user asked for it.

## Next from the queue

For `neste`: the queue is the open GitHub issues the user has labelled `klar` (`agent-ready` means the same). The label approves building, nothing else.

```bash
gh issue list --state open --search 'label:klar,agent-ready -label:owner-decision -label:tracking sort:created-asc' --limit 20 --json number,title,labels
```

1. Take the first one that nobody has started: no open PR for it, and no branch or worktree named after its number (`git branch -a --list "*/<n>-*"`). Read the last commit of a branch you find: a number can be reused, so an older branch about something else does not count. Mention any you skipped as started.
2. Check that the code or a merged PR has not already solved it. If so, say it, propose closing it, and take the next.
3. If the outcome is unclear or needs the user's decision, ask one short question and stop.
4. If the repository has `docs/design/BUILD_LOOP.md`, its "Always stop and ask" list applies.
5. Say which issue you took in one line, then do steps 1-5 above for that one issue and stop. Never continue to the next by yourself.

Empty queue: say so, suggest up to three bounded open issues with a reason each, and stop. Never set the label yourself unless the user asks.

## Two independent tasks

Only when the user gives a second task after `|`, and the two do not touch the same files, migrations or shared types:
- Create a separate worktree and branch for Codex, and run it there: `/usr/bin/python3 "${CLAUDE_SKILL_DIR}/codex_niva.py" <kontroll, bygg or risiko> exec --sandbox workspace-write -C "<worktree>" -o "<tmp>/codex-build.md" "<task, criteria, rules, 'do not push'>" </dev/null`, in the background.
- Build the first task yourself meanwhile.
- Then swap: you review Codex's diff and run its tests, Codex reviews yours.
- Two writing tracks at most. If they turn out to overlap, stop the second and do them in sequence.
- Run heavy test suites one at a time.
