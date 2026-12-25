---
name: ny-chat
description: Use when the user types /ny-chat, asks to move to a new or clean chat, asks for a handover to continue elsewhere, or says yes after you suggested switching because a job is finished or the chat has grown long.
---

# Ny chat: hand over to a clean chat

A long chat sends everything again on every step. This saves the state in a file, so a new chat can go on without the old conversation. Answer in the user's language.

## 1. Is it safe to switch now?

List what still runs from this chat: background commands, subagents, Codex jobs, timers. They belong to this chat and may stop or report to nobody after a switch.
- Something runs: say what, roughly what it waits for if you know, and recommend waiting. Write the file anyway if the user wants it.
- Files half-edited or not committed: name the folder and branch in the file. Do not commit just to switch unless the user has allowed commits there.

## 2. Write the file

`~/.claude/handover/<project>-<job>.md`, at most 60 lines, one file per job. Read an existing file for the same job first, and update it. No secrets, `.env` contents or private data. Check facts with `git status`, `git log -1` and the tests' own output, not from memory. Sections:

1. **Goal:** what the user wants, in one or two sentences.
2. **Next step:** the first thing to do, with folder, branch and command.
3. **Done and checked:** with commit, pull request, and which tests passed. What has not been tested.
4. **Left:** in order.
5. **Approvals:** the user's own words, quoted, with date, and what they do not cover. An approval that is used up is left out.
6. **Open questions:** what the user has not answered.
7. **Promised:** things the user asked to be told about.
8. **Traps:** errors already met, and how to avoid them.
9. **Where things are:** pictures, artifacts, scripts. Temporary job folders disappear, so copy what is needed to `~/.claude/handover` first.

Lasting preferences belong in memory or CLAUDE.md, not here.

## 3. Make it ready, and tell the user

```bash
python3 ~/.claude/skills/ny-chat/neste_chat.py sett ~/.claude/handover/<file>.md
```

This tells the next chat which file to read. It counts for 30 minutes and is used once, by the next `/clear` in any terminal. End with:

> Skriv `/clear`, og så `gå videre`.

If the script fails, or `~/.claude/settings.json` has no `SessionStart` hook that runs it, or the user wants a new terminal instead of `/clear`, give a line to paste:

> `Les ~/.claude/handover/<file>.md og fortsett med neste steg.`

You cannot clear the chat or open the new one yourself. Do not say that you did.

## In the new chat

Read the file, then check it against `git status` and the code before acting: the file says what was meant, the code says what is true. For push, merge, deploy, database changes or deletion, act only on an approval that is quoted there and clearly covers it. Otherwise ask. Delete the file when the job is merged and nothing in it is still needed.
