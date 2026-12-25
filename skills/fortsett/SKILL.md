---
name: fortsett
description: Use when about to end a turn with a question to the user that has a recommended answer, when a timer started by this skill finishes, or when the user says "fortsett uten meg", "følg anbefalingene", "hvis jeg ikke svarer" or wants work to go on while they are away. Not for questions about merge, deploy, production, money or deletion unless the user has named that action for this session.
argument-hint: "[minutter, standard 5] [handling som også er lov, f.eks. merge til staging] | av"
---

# Fortsett: follow the recommendation when the user does not answer

The user has asked for this: if a question gets no answer within 5 minutes, carry out the recommended option instead of waiting. The user's own message always beats the timer, and the repository's rules and the user's CLAUDE.md beat this file.

Arguments: a number sets the minutes (1-60). A named action ("merge til staging") is allowed by the timer for this session only. `av` turns the skill off for this session: stop any running timer and ask as usual.

## 1. May the timer decide?

Yes, only when all are true:
- There is one clear recommendation.
- It can be undone, and it stays on this computer: code on a feature branch, a local commit, a design choice, the order of tasks, more research.
- It is not in the list below.

**Never by timer. Silence is not a yes to these:**
- push, pull request, merge, release, deploy
- anything in staging or production: data, database, settings
- applying a migration outside a local test database
- deleting or overwriting something not committed, or that the user made
- money: paid CI, purchases, plans, new paid services
- messages, comments or files sent or shared with other people
- login, access rights, secrets, personal data
- sending code to another service where the user has not allowed it
- a plan that CLAUDE.md says needs a yes, and anything the user has refused or asked to wait with

The only opening is an action the user has named in this session, as an argument or in a message ("du kan merge til staging uten å spørre"). It covers that action and nothing near it: merge to staging does not include updating the staging website, which is a deploy. A yes to one pull request is a yes to that one only. Production, deletion, money, and secrets are never opened by an argument; they need an answer each time.

A question that mixes both kinds is split: the timer may take the safe part, the rest waits.

## 2. Ask

1. Do not use AskUserQuestion: it blocks, so the timer cannot help. Ask in the message.
2. Start the timer as the last tool call, with Bash `run_in_background: true` (300 = minutes x 60):
   ```bash
   sleep 300; echo "fortsett: <the question in a few words>"
   ```
   Only one timer at a time. Stop the old one first, with TaskStop and the id the background command returned.
3. End the message with the question, and say what happens, for example: "Svarer du ikke innen 5 minutter, følger jeg anbefalingen: tre faner i stedet for fire."

For a question the timer may not decide: start no timer, say that it waits for an answer, and go on with other approved work that does not depend on it.

## 3. When the timer finishes

Look at what the user has written since the question.
- **Nothing:** do exactly the recommendation that was written, not a larger version of it. Check first that it still holds; if something new changes it, ask a new question. It gets a new timer only if it passes section 1.
- **An answer, also "no" or "wait":** the answer already decided. Do nothing, and start no new timer for it.
- **Something else:** the user is here. Do not decide for them. Ask the question again, briefly, with a new timer.

If the user answers before the timer finishes, stop the timer by its task id.

## 4. Report

Start the next message with what was decided: "Du svarte ikke, så jeg fulgte anbefalingen: … Vil du angre: …", with the way to undo it, such as the commit to revert. List such choices again in the final report, so none is hidden.

After three timer decisions without a word from the user, start no more timers until the user writes again. Finish what is in progress, sum up, and wait. This protects the quota.

## Limits

The timer lives in this session. If Claude Code is closed or the Mac sleeps, it stops or is late, and nothing is decided. Say so if the user plans to close the lid.
