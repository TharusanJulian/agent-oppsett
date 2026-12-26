# How I work with Claude Code and Codex

[Norsk](README.no.md)

I build an app with two AI agents. Usually one of them builds, and the other reads the code and looks for bugs. I decide what gets built and what gets released.

The goal is to build safely and get the most out of two ordinary subscriptions. This repository holds the rules, skills and checks I use, without the code of the app. It is a setup that works for me, not a finished package.

## What I have measured

| Question | Answer | Based on |
|---|---|---|
| Does an extra review find real bugs? | 19 of 27 findings were real | Three larger jobs |
| What still got through? | 3 mistakes, among them English text in a Norwegian app | The same log |
| What does a long chat cost? | About 4 times as much per response above 250,000 tokens as at 50,000–100,000 | 20,500 responses over six weeks |
| Where does the usage go? | 58% of the input cost came from the third of the responses that were in the longest chats | The same responses |

The last one surprised me the most. Everything in the chat is sent again for every response, so a new chat for each job is the easiest way I have to use less. [The guide](guide/README.md) shows how I move a job from one chat to the next. Measure your own chats:

```sh
python3 skills/ny-chat/chatkost.py
```

The figures use the weights from the [API prices](https://platform.claude.com/docs/en/about-claude/pricing). What the model writes is not included, and a subscription may count differently. Long chats may also have had harder jobs.

## The flow

```mermaid
flowchart TD
    A[I choose an issue] --> B[The lead agent makes a plan]
    B -->|login, database, money| C{I say yes}
    B -->|ordinary change| D[Own branch: code and tests]
    C --> D
    D --> E[Checks before commit]
    E --> F[The other model reviews]
    F -->|real bug| D
    F --> G[Full test run on my machine]
    G --> H{I say yes}
    H --> I[Staging]
    I --> J{I try it and say yes}
    J --> K[Production]
```

## Who decides what

| Who | What |
|---|---|
| Me | What gets built, and everything that leaves my machine: merge, release, database, money |
| The lead agent | Plan, code, tests, and which findings are real |
| The other model | Reviews without being able to edit, or builds a separate part |

At most two write code at the same time, each in its own folder (`git worktree`).

## The most important thing I have learned

**A rule in text is a wish. A rule in code is a barrier.** Agents can miss text. So a mistake that happens twice becomes a check, not another sentence.

| Stopped by code | Only text |
|---|---|
| A file loses most of its content | Waiting for my yes |
| A push straight to `main` | Review by the other model |
| Code that fails the project's own checks | Starting the heavy tests through the queue |

The barriers on my machine can be bypassed on purpose. To be completely firm, they have to be on the server too.

## Five things that went wrong

1. **A document was almost emptied.** 96 lines became one, and nobody noticed until later. Now `scripts/diff-guard.mjs` stops a file that loses at least half its lines. If that is the intention, it has to be written down.
2. **CI got expensive.** One month used about 9,200 minutes. Much of it was the same test twice, or tests that the change could not affect. Now the tests are chosen from what has changed, and the heavy ones run on my machine.
3. **False test failures.** Two agents ran heavy tests at the same time, and the machine became too slow. The rule "one at a time" was broken again later, because it was only text. Now `scripts/one-at-a-time.py` puts heavy jobs in a queue, but the agent has to remember to use it.
4. **One subscription stood unused.** The quota script judged each model by itself. It said "save" about Codex, although Codex had the most left, and Claude got both build jobs. I had to point it out, several times. Now the script compares the two and names the next builder, and a hook reminds the agent when it is about to give the job to the wrong one.
5. **I said yes to three things, and the branch held four.** One job was built on top of another that I had not approved. The agent saw it in the list of changed files, stopped and asked again. Now it looks at the whole change before it asks for a yes, not after.

## Usage

- `skills/team/kvote.py` reads how much is left of both quotas and suggests a model and who should build next. It uses neither the network nor a language model.
- `skills/team/codex_niva.py` starts Codex with a model and effort that fit the job and the quota. With `auto` it looks at the changed files: login, permissions, database or payments get the strongest model, the rest a cheaper one. With `ln -s ~/.claude/skills/team/codex_niva.py ~/.local/bin/cx` it is one short command, `cx`.
- `skills/team/bygger_hook.py` reminds Claude Code when it is about to start an agent although Codex has the most quota left. It never stops anything. [How to turn it on](guide/README.md#the-reminder-about-who-builds).
- `skills/team/kvotevakt.py` warns when a quota is running low, so the work can be handed over in time (macOS).
- `skills/ny-chat` saves where the job stands, so the next one can start in a clean chat.
- `skills/ny-chat/neste_chat.py` tells the new chat where the handover is, right after `/clear`.
- `skills/ny-chat/chatvakt.py` says so when a chat has grown long, and has the agent ask before it starts a new, large job there. [How to turn it on](guide/README.md#the-reminder-about-a-new-chat).
- `skills/ny-chat/chatkost.py` shows what long chats cost.
- `skills/team/logg.py` counts how many review findings were real.

I have measured what long chats cost, but not how much the whole setup saves. That would take the same job done with and without it.

## What is where

| Folder | Contents |
|---|---|
| `guide` | When I switch chats, what a handover looks like, and how I use two quotas |
| `skills/team` | One builds, the other reviews |
| `skills/fortsett` | What the agent may do when I do not answer, and what it never may ("fortsett" means "continue") |
| `skills/ny-chat` | Handover to a new chat, and measuring what long chats cost ("ny chat" means "new chat") |
| `skills/fagsjekk` | Checks health, training and nutrition content against sources, with two models that do not see each other's answers ("fagsjekk" means "subject check") |
| `skills/skisse` | A clickable sketch before a new screen is built ("skisse" means "sketch") |
| `.githooks`, `scripts` | The barriers, with tests |
| `eksempler` | Rules and CI you can adapt ("eksempler" means "examples") |

The skills are written in English. The Python scripts print Norwegian, and the example rules are in Norwegian.

## Try it

You need Node 22 or newer, Python 3, Claude Code and optionally Codex.

```sh
cp -R skills/* ~/.claude/skills/          # look first: overwrites skills with the same name
git config core.hooksPath .githooks       # in your own repository, after copying .githooks and scripts
node --test scripts/*.test.mjs
python3 scripts/test_one_at_a_time.py && python3 skills/team/test_kvote.py && python3 skills/team/test_bygger.py && python3 skills/team/test_codex_niva.py && python3 skills/team/test_logg.py && python3 skills/ny-chat/test_chatkost.py && python3 skills/ny-chat/test_neste_chat.py && python3 skills/ny-chat/test_chatvakt.py
```

In `skills/team/SKILL.md`, replace `<your-github-user>` with your own username.

The quota figures for Claude need the status line to save them in `~/.claude/state/statusline-last.json`. Without that file `kvote.py` answers "ukjent" (unknown), and the rest still works. The vendors have not documented these file formats, and they may change.

## Weaknesses

- Review and approval are rules in text. An agent can skip them.
- Two models can miss the same bug. I still have to try the app myself.
- Rules in several places drift apart. I found a copy of my own where the names of the agents had been swapped.

## License

[MIT](LICENSE)
