---
name: skisse
description: Use when the user wants a new screen, a redesign, or a visual feature they will judge by how it looks or feels, says "lag en skisse", "vis meg først", "føles kjedelig/vanskelig/barnslig", or asks for something "better" or "nicer" without saying how. Not for text changes, bug fixes, logic without a screen, or when the user says to build it directly.
---

# Skisse først: a sketch the user can try, before the code

A sketch is cheap to throw away. A finished screen is not. So the user tries a clickable page first, and the app is built when they have said yes to it.

"Skisse" means sketch. The repository's rules and the user's message win over this file.

## 1. Find out what is wrong today

- Look at the real screen, in a picture, before you draw a new one. No picture: open the app, or ask for one.
- Read what the user has liked and disliked before: memory, design notes, earlier sketches.
- Write three lines for yourself: what the person wants to get done, what is hard now, and the one idea that makes the new one better. If the idea fits any app, find another.

## 2. Make it clickable

- One page in a temporary folder, outside the app's code. No commit.
- Use the app's own colours, font, drawings and calculations where you can. Then it shows what can really be built, and parts of it can be moved over.
- Made-up content that looks real. Never the user's own home, photos, health or accounts: a sketch often ends up behind a link.
- The main action must work, not only look right: dragging, choosing, undo. The rest may be simple.
- What is only an example says so in the sketch itself.

## 3. Be the first critic

Do this before the user sees it. They should not have to find what you could have found.

1. Go through the whole flow in a browser, at 390 and 320 px and on a PC. Test touch if the sketch is for phones.
2. Take a picture of every step and look at each one. Fix text on top of pictures, cut-off words, empty areas, small buttons, and anything that looks like a template.
3. Try what a real person does: wrong order, a bad picture, too much in one room, undo.
4. Ask: is the idea from step 1 visible in the first second? If not, change the idea, not the colours.

One thorough round, then show it.

## 4. Show it

Send the link, or the pictures if a link does not suit. Then, in short:
- what is new, in words about what the person can do;
- what really works, and what is only an example;
- what you have tried, and what you have not;
- one question that can be answered with yes or no.

## 5. When the user answers

| They say | Do |
|---|---|
| "I like this part" | Write it down, and keep it in the next version |
| "You can do better" | Change the idea or how it is used. New colours on the same layout is not an answer |
| "That one is wrong" | Fix that, and leave the rest alone |
| Yes | Go to step 6. A yes to a sketch is a yes to build it locally, not to merge or release |

Is something being built already? Pause what depends on the look. Logic that is the same in every design can go on.

## 6. Hand it over to the build

Save the source and the pictures somewhere that is not cleaned up, such as `~/.claude/handover/<repo>-<issue>-skisse/`, and write down:
- what must survive: the behaviour and details the user said yes to;
- what is not part of it: examples, shortcuts, and what the user has not decided;
- what the sketch showed about the existing app, such as rules that make something impossible.

The sketch is the target, not code to paste. When the app is built, compare it with the sketch picture by picture, and tell the user what became different and why.
