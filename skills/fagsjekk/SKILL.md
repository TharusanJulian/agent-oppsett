---
name: fagsjekk
description: Use when an app's health, training, anatomy or nutrition content should be checked for being professionally correct - which muscles an exercise trains, technique cues, sets and rest, nutrient figures, dietary advice - or when the user asks for "en lege", "en fysio", "en ernæringsfysiolog" or an expert agent to look at it. Not for diagnosing a person, injuries, illness or medicines, and not for code review.
---

# Fagsjekk: check content against sources, not against confidence

Telling a model that it is a doctor does not make it know more. It only sounds surer. What finds mistakes is a fixed list of questions, a named source for each finding, and two models that check without seeing each other's answers.

## 1. Pick the role, and export the content

| Role | Asks | Sources first |
|---|---|---|
| Anatomy and physio | Main and helping muscles right for this movement? Does the figure colour the right place? Is a cue unsafe, or missing for a movement with a known risk? | Anatomy textbooks, EMG reviews, ExRx, NSCA/ACSM |
| Training | Sets, repetitions, rest, warm-up, progression: sensible for the level it is offered to? | ACSM position stands, systematic reviews |
| Nutrition | Do figures match the food and the unit? Does advice match the national guidelines? | Matvaretabellen, Helsedirektoratet, Nordic Nutrition Recommendations |

Export what the app really shows, from its data, to one file with a stable id per row. Never check from memory what the app "probably" says. No personal data: check the catalogue, not a person's log.

## 2. Two independent checks

Give Claude and Codex the same file, questions and answer format, and neither one the other's answer. Ask for every row, not only for suspicious ones, so that skipped rows are visible:

`id | ok, wrong or unsure | what it says now | what it should say | why, in one sentence | source`

- A source is something that can be looked up: title and page, or an address that was opened. A source that was not opened is marked "from memory".
- "Unsure" is a good answer. Textbooks differ on helping muscles; that is a choice, not a mistake.

## 3. Decide

| Result | Do |
|---|---|
| Both say wrong, same correction | Look up the source once, then propose the change |
| They disagree | Open the source. No clear source: mark as unsure and leave it |
| Only one found it | Treat as unproven until the source is opened |
| Could injure someone | Put it first, whatever the agreement |

Count rows in and rows out for both. A missing row is a missed check.

## 4. Report, then change

Show the user a short list: what is wrong, what it should be, the source, and what stayed unsure. Change nothing in the content before they say yes. When a mistake could come back, add a test for it.

## Limits

- Never write that content is approved by a doctor, physiotherapist or dietitian unless a named person has done it. "Checked against published sources", with the sources, is honest.
- No diagnosis, no dose of medicine, no advice about an injury or illness. Say that a professional should look at it.
- Keep the app's existing notices about missing professional review.
