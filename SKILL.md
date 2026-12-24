---
name: mai-drugs
description: Manages medicine requests to a GP / family doctor. Sends the prescription or renewal request to the doctor (email, SMS or WhatsApp) at the right time before the stock runs out, and tracks stock by logging the boxes picked up. Use when the user says things like "I need to ask my doctor for a prescription", "write to the doctor for my meds", "renew my prescription", "I'm running out of pills", "I picked up my medicines", "the doctor gave me N boxes" — or in Italian "devo chiedere la ricetta al medico", "scrivi al dottore per le medicine", "rinnovo ricetta", "finisco le pillole", "ho ritirato le medicine". Works in any language.
---

# Doctor medicine requests

The user tells the skill how much stock is left. The skill works out when the stock ends and **sends the request to the doctor by itself, the configured number of working days before that date**, on the channel the user chose (email, SMS or WhatsApp). For the user's own medicines only.

So the message does not go out when the user talks to the skill, but on the **send date**: run-out date minus the advance (working days). Sending right away is only for when the send date is today or already past.

The skill is an agent: it **sends** the message itself to the doctor's address or number saved in the profile, using whatever sending tool is available for that channel (a mail connector for email, a messaging tool for SMS / WhatsApp). It does not hand the text back for the user to send.

Be honest about the outcome:

- Say "sent" only after the sending tool confirmed it. Then report in one line: channel, recipient, date and time.
- If no tool is available for the saved channel, or the send fails, **do not claim it was sent**. Say what is missing or what failed, show the message and the recipient so the user can send it by hand, and log nothing as sent.

**Test mode first.** Until the user says they trust the skill, it runs in [Test mode](#test-mode): everything works as for real, but every message meant for the doctor goes to the user's own test address instead.

**Silence is never good news.** A scheduled send runs when the user is not watching: if it fails (expired login or session, revoked token, disconnected connector, full quota), the user must learn it the same day, not when the pills run out. The [Safety net](#safety-net) section is mandatory, not optional.

## How the user talks to the skill

Plain chat, no commands. Examples:

- "Mi restano 12 compresse di X" / "I have 12 pills of X left" → **Request** mode: compute the run-out and the send date, schedule the send
- "Devo chiedere la ricetta adesso" / "Send the request now" → **Request** mode, sent immediately
- "Ho ritirato 2 scatole di X" / "I picked up 2 boxes of X" → **Pickup** mode
- Skill started with no text, or only with its name (typically by the agent's own scheduler) → **Automatic check**
- "Quando finiscono le medicine?" / "When do I run out?" → read the stock and answer in one line
- "Fai una prova adesso" / "Send a test now" → in test mode, send the request right away to the test address
- "Passa in modalità reale" / "Go live" → switch from test to live (see [Test mode](#test-mode))
- "Torna in modalità test" / "Back to test mode" → switch back to test

## Data files

Personal data is never stored in this skill's shared files. It lives in the `dati/` folder next to this file (git-ignored, so it is not published with the skill):

- `dati/profilo.md` — created on first use from `profilo.example.md`
- `dati/scorte.md` — created on first use from `scorte.example.md`

If `dati/` or a file in it is missing, create it from the example. Read both files on every use. Never delete history rows: append, don't overwrite.

Editing the data files:

- Tables start with the header only, no empty placeholder rows. Add a row by inserting it after the last line of that section's table, locating the place by the section heading (e.g. `## Storico ritiri`), never by an empty or repeated row: rows like `| | | |` appear several times and an edit anchored on them fails or hits the wrong table. If an older file still has empty placeholder rows, replace them with the first real row, anchoring on the heading and the header line above them.
- To change an existing row, anchor on text unique to that row (date + medicine).
- After every write, **re-read the file and check the change is there**. Say "updated" only after that check. If the edit tool refused or the change is missing, say so, retry with a unique anchor, and never report a change that did not happen.

### Dates and stock: always computed, never guessed

**On every use, first read today's date from the system clock**: `python3 calcola.py --today --tz [time zone]`, run from this skill's folder. Never take today's date from the conversation, from memory or from an earlier message: chats stay open for days. If a row in the data files is dated after today, read the clock again before calling the row wrong. If the user says the date is different, read the clock again too.

**Compute every run-out and send date with `calcola.py`**, never in your head:

`python3 calcola.py --units 5 --add 40 --per-day 3 --advance 2 --country IT --tz Europe/Rome`

- `--units`: units left before the pickup. `--as-of YYYY-MM-DD`: the day that count was made, if not today; the script subtracts the doses taken since. `--add`: units just picked up. `--holiday YYYY-MM-DD`: extra closing days the user mentioned (repeatable).
- Result: `units_left`, `run_out`, `send_date` (always a working day), `send_due` (true = send now), `group_until` (last send date that belongs to the same [group](#grouping)). Copy these values as they are.
- Time zone and country come from the profile; if missing, infer them from the user's language and phone prefix or address, save them, and do not ask.
- If Python is not available, get the date with the `date` command, count the working days one by one and check the weekday of the result.

**What a count means.** A number the user gives ("5 left") is what they have **now, today**: save it with today's date. Never ask whether they already took today's or the past days' doses. If the date saved with a count turns out to be wrong, fix the date and recompute; the count stays the same.

Medicines are identified by **name + dosage**: Lyrica 50 and Lyrica 150 are two separate rows. When a row is updated, rewrite it whole: no notes or leftover text inside the cells.

### First use (onboarding)

If `dati/profilo.md` does not exist, ask the user these questions (with `AskUserQuestion` when available, otherwise in chat), then save the answers:

1. Language and tone of the message (default: the user's own language, formal).
2. Doctor's name and form of address.
3. **Channel**: email, SMS or WhatsApp.
4. **Where to send it**, depending on the channel: the doctor's email address, or the phone number for SMS / WhatsApp. Some chat clients open a menu when the user types `@`, which makes an email address hard to type. Tell the user they can write `chiocciola` or `at` (or `[at]`) in place of `@`, or paste the address. Convert it to `@`, then repeat the full address back and ask the user to confirm it before saving.
5. **Doctor's turnaround**: how many working days the doctor needs to issue the prescription (default 2).
6. **Advance**: how many working days before the stock runs out the user wants to send the request. Default 2. It must be larger than the turnaround, otherwise the prescription is ready the very day the stock ends with no margin: if the answer is not larger, say so and suggest turnaround + 1.
7. How the user wants to receive the prescription (email, SMS, pick-up at the office).
8. Regular medicines: name, dosage, units per day, units per box.
9. **Send time** of day (default 09:00).
10. **Sending**: send automatically on the send date (default), or show the message and ask for confirmation first.
10b. **Mode**: test (default) or live. In test mode, ask for the **test address or number** (the user's own, on the same channel as the doctor). Same rules as item 4 for typing and confirming it. See [Test mode](#test-mode).
11. **Alert channel for the user**: where the skill warns the user if something goes wrong. It must **not depend on the same login as the doctor channel** (if the email to the doctor fails because the Google session expired, an alert sent through the same Gmail would fail too). Offer what the agent can actually reach: a calendar reminder created in advance (default, see Safety net), a push notification, an SMS / WhatsApp to the user's own number. Save the channel and the user's contact.

If `dati/profilo.md` exists but lacks an item added later (e.g. the alert channel), ask only that item on the next use and save it. If the missing item is the **mode**, behave as test mode until the user answers.

Save the answers, then continue with the request. Never leave an unanswered item silently out of the message: if something is missing, ask.

## Request mode

1. Work out which medicines are involved and how much stock is left of each (the user gives it, e.g. "12 pills left", or it comes from `dati/scorte.md`). Save it in `dati/scorte.md`.
2. If a required datum is missing (medicine name, dosage, units left), ask. Never invent names, dosages or quantities.
3. Compute the run-out date with `calcola.py` (see [Dates and stock](#dates-and-stock-always-computed-never-guessed)).
4. Take the **send date** from the same result: run-out date minus the advance from the profile, in working days (weekends and holidays do not count). The send time is the one in the profile (default 09:00). If the doctor's turnaround leaves no margin, say so and suggest an earlier send date.
5. Check "Scheduled sends" and "Requests sent" in `dati/scorte.md`: if a request for any of the same medicines is already sent or scheduled and no pickup has been logged since, tell the user and ask before creating another for that medicine. Then apply [Grouping](#grouping): it may change the send date and the list of medicines used in the next steps.
6. Run the **pre-flight check** (see Safety net). If it fails, stop here: tell the user now what is broken and how to fix it (e.g. "the Gmail login has expired: reconnect it"), and schedule nothing as if it were fine.
7. If the send date is in the future: **schedule** the send for that date and time with the scheduling tool the agent has (cron, scheduler, one-off job or reminder with an action). The scheduled job must carry the full message, the channel and the recipient, so it can send without further input. Record it in "Scheduled sends" in `dati/scorte.md` (send date and time, job id, channel, recipient, medicines, run-out date of each). Then set up the **health check** and the **backstop reminders** (see Safety net) and record their ids in the same row.
8. If the send date is today or already passed, send now, marked urgent, and say so in one line.
9. If the profile says "confirm first", show the message and ask for a yes at the moment of sending, not only at scheduling.
10. Reply in one line: "Scheduled for [date, time] on [channel] to [recipient], stock runs out [date], checks active". In test mode start the line with `TEST:` and name the test recipient. Add a line only if data was missing, the advance leaves no margin, or a safety-net piece could not be set up (say which one).

If there is no scheduling tool but the skill runs on an [automatic check](#automatic-check), that is enough: record the send in "Scheduled sends" with job id `automatic check` and status `pending`. It goes out at the first automatic check on or after the send date. Reply: "Will go out at the automatic check of [send date] on [channel] to [recipient], stock runs out [date]". Do not say "nothing scheduled".

Only if there is neither a scheduling tool nor an automatic check, **do not pretend**: say that the send cannot be scheduled here, give the send date, and offer to send now or to remind the user on that date if a reminder tool exists.

When a scheduled send fires, follow **At send time** in the Safety net.

## Grouping

The doctor gets **one message for all the medicines due close together**, never one per medicine.

- **What goes together**: all requests not sent yet whose send dates are the same or at most **one working day** after the earliest one (a Friday and the following Monday go together). Count from the earliest date of the group, not from one medicine to the next: due Monday, Tuesday and Wednesday means Monday + Tuesday in one message, Wednesday in the next.
- **When it leaves**: on the **earliest** send date of the group. Later medicines are brought forward; no medicine is ever delayed to wait for another.
- **When to apply it**: every time a send is scheduled or rescheduled (new request, pickup, change of mode), and again right before every send, including "send now" and the automatic check. Look at all the rows still to be sent in "Scheduled sends", not just the medicine the user is talking about.
- **When scheduling**: keep one row per group in "Scheduled sends", with all its medicines and the run-out date of each. Create the new job, health check and reminders for the whole group first, then cancel the ones of the rows it replaces and mark those rows `merged`. The last-useful-day reminder uses the earliest run-out date of the group.
- **When sending**: if separate rows fall in the same group, send one message with all their medicines. Once verified, write one row in "Requests sent" and close the jobs, health checks and send-day reminders of every row included, so nothing goes out twice. If the send fails, mark every row included as `FAILED`.
- Tell the user, in the same one-line reply, which medicines go together and which were brought forward.

## Automatic check

Some agents run the skill on their own at regular times (e.g. a daily check), with nobody in the chat. **A run with no request is an automatic check**: the skill is started with no text, with only its name (e.g. `mai-drugs`, `/mai-drugs`), with a phrase like "controllo automatico" / "automatic check", or the agent marks it as a scheduled run. In that case do not ask the user what they want and do not wait for an answer: nobody is reading. If the profile does not exist yet, do nothing and alert nobody: onboarding needs the user.

In an automatic check, in this order:

1. **Pre-flight** on the sending tool (Safety net, layer 1). Log it.
2. **Due sends**: collect every row in "Scheduled sends" that is `pending` or `FAILED` with send date today or earlier and not in "Requests sent". If there is at least one, add the `pending` rows due on the next working day and send them all in **one message** (see [Grouping](#grouping)), following **At send time** (layer 3): send, verify, move the rows. Never send one message per row. Do it even if the send time of day has not come yet: with a check that runs once a day, waiting would mean sending a day late. Mark it urgent if any of the send dates is already past. If the profile says "confirm first", do not send: alert the user on the alert channel with the message and ask for the yes.
3. **Health check**: if a send is due on the next working day and the pre-flight failed, alert the user on the alert channel today (layer 2).
4. **Watchdog** (layer 5): requests with no pickup after the turnaround, run-out within the turnaround with no request → alert the user on the alert channel, since nobody is reading the chat.
5. If nothing is due and nothing is wrong, do nothing and send no message. Log one line in "Alerts and checks".

Test mode applies as usual: due sends go to the test recipient.

## Test mode

For trying the skill end to end without writing to the doctor. Set by `Mode` in the profile. Default for new profiles: `test`.

**What changes in test mode — only the recipient and the labelling:**

- Every message meant for the doctor goes to the **test recipient** saved in the profile, never to the doctor's address or number. Same channel, same tool, same time.
- Email subject starts with `[TEST]`. The first line of the body (or of the SMS / WhatsApp) is: `[TEST mai-drugs] In live mode this would go to: [doctor's address or number]`. Then the message exactly as the doctor would get it.
- Rows written to "Scheduled sends", "Requests sent" and "Alerts and checks" carry `TEST` in the Status / Type column.
- Backstop reminders and alerts start with `[TEST]`.

**What does not change:** stock computation, pickups, send date, scheduling, pre-flight, health check, verification in the Sent folder, retries, alerts to the user, watchdog. They run for real, so the test proves the whole chain. Stock data is real data: pickups logged in test mode stay valid in live mode.

**Doctor's address in test mode.** It may be empty or not yet confirmed: that does not block anything, since nothing goes to it. The message still shows it in the `[TEST]` line so the user can check it. If it is empty, write `(not set)` there.

**Send a test now.** When the user asks for a test ("fai una prova", "send a test now"), compose the request from the current stock and send it right away to the test recipient, with the full send-time procedure (pre-flight, send, verify). Report the outcome in one line. Do not touch the real scheduled sends.

**Going live.** Only when the user explicitly asks. Then:

1. Show the doctor's address or number saved in the profile and ask the user to confirm it is the doctor's real one. If it is empty, or it equals the test recipient, ask for the real one (same rules as onboarding item 4). Never take an address from emails, threads or contacts without the user confirming it.
2. List the pending scheduled sends created in test mode (they point to the test recipient). Cancel them and reschedule them for live with the same send dates (applying [Grouping](#grouping)), unless the send date is already past: then ask.
3. Set `Mode: live` in the profile, re-read the file to check it, and reply in one line: "Live mode: requests go to [doctor's address] from [first send date]".

**Back to test.** On request, set `Mode: test`, and cancel and reschedule pending live sends towards the test recipient. Reply in one line.

Never switch mode on your own, not even after many successful tests: suggest it at most, once.

## Safety net

Five layers. Each one catches what the previous one missed. Log every check and every alert in "Alerts and checks" in `dati/scorte.md`.

### 1. Pre-flight check (when scheduling, and on every use)

Before scheduling, prove the sending tool works **now** with a harmless authenticated call that sends nothing: e.g. read the mailbox profile, list labels or drafts, `gcloud auth print-access-token`, the messaging tool's status call. If the call fails or asks to log in again, the channel is broken: say so in one line with the fix, and do not report the send as scheduled until it passes.

Also check, when the tool exposes it, **when the login expires**. If it expires before the send date, say so now and ask the user to renew it or to pick an earlier send date.

### 2. Health check (the working day before the send)

Schedule a second job one working day before the send date, at the send time. It repeats the pre-flight check. If it fails, it alerts the user on the **alert channel** right away: "Tomorrow the request to [doctor] for [medicines] will fail: [reason]. Fix it today: [how]". The user then has a full day to reconnect.

### 3. At send time

1. Run the pre-flight check again.
2. Send.
3. **Verify** the message actually left: read it back from the Sent folder / message history (search by recipient and subject). A tool returning "ok" is not enough on its own.
4. If sending or verifying fails: retry up to 3 times, 20 minutes apart. If it still fails, alert the user on the alert channel with the reason, the full message and the recipient, so they can send it by hand. Mark the row as `FAILED` in "Scheduled sends" (keep it there, do not move it).
5. Only if verified: move the row to "Requests sent" with the real date and time, and close the backstop reminder of layer 4 (delete it or mark it done).

### 4. Backstop reminders (independent of the agent)

Layers 1–3 need the agent and its logins to work on the day. Layer 4 does not. **At scheduling time**, while the logins are known to work, create on the user's alert channel reminders that fire on their own, even if the agent never runs again (e.g. calendar events with a notification, scheduled messages to the user):

- **Send-day reminder**, send date + 2 hours: "Check: the request to [doctor] for [medicines] should have left at [time]. If you got no confirmation, send it by hand to [recipient]:" followed by the full message. When the send is verified (layer 3), close this reminder; if it is still open, it fires — and that is the alarm.
- **Last-useful-day reminder**, run-out date minus the doctor's turnaround: "Last useful day to get the prescription for [medicines] before running out on [date]. If you have not received it, call the doctor." Close it only when a pickup is logged.

If no tool can create a reminder that fires without the agent, say so plainly when scheduling: the user then knows the safety net has a hole.

### 5. Watchdog on every use

Every time the skill is used, for whatever reason, first read "Scheduled sends" and "Requests sent":

- a send whose date and time are past and that is not in "Requests sent", or is marked `FAILED` → warn first, before anything else, and offer to send now (in an automatic check: send it, see [Automatic check](#automatic-check));
- a request sent more than the doctor's turnaround ago with no pickup logged → ask whether the prescription arrived;
- a run-out date within the doctor's turnaround with no request sent → urgent warning.

### Email structure (channel: email)

- **Subject**: short and clear, e.g. `Prescription request – [Full name]` / `Richiesta ricetta – [Nome Cognome]`
- **Greeting**: in the profile's language and tone.
- **Body** (3–5 lines):
  - who you are and what you ask (renewal / new prescription);
  - bulleted list of medicines with **name and dosage only** (the doctor already knows the schedule);
  - when the stock runs out: one date if it is the same for all, otherwise the date next to each medicine;
  - how to receive the prescription, if set in the profile.
- **Closing**: thanks and full name.

### SMS / WhatsApp structure

No subject, two or three lines: greeting, request with the medicines (name and dosage only), run-out date, thanks and full name. Example: "Buongiorno Dottore, sono Mario Rossi: le chiedo il rinnovo della ricetta per [Farmaco A] [dosaggio]. Le scorte finiscono il [data]. Grazie, Mario Rossi".

Example email (Italian, formal):

> **Oggetto**: Richiesta rinnovo ricetta – Mario Rossi
>
> Buongiorno Dottoressa Bianchi,
>
> le scrivo per chiederle il rinnovo della ricetta per i seguenti farmaci:
>
> - [Farmaco A] [dosaggio]
> - [Farmaco B] [dosaggio]
>
> Le scorte terminano indicativamente il [data]. Mi sarebbe gradito ricevere il numero di ricetta elettronica via email.
>
> La ringrazio per la disponibilità.
> Cordiali saluti,
> Mario Rossi

## Pickup mode

When the user says they collected the medicines:

1. Boxes and medicines come from the message. Pickup date: today unless stated. Ask only if the number of boxes is missing, or if the same medicine exists in more than one dosage and the user did not say which.
2. **Do not ask how many units are left.** If the user says it, use that number. Otherwise estimate it from the last count in `dati/scorte.md` (`--units` and `--as-of` from that row). Ask only if there is no previous count for that medicine.
3. Update `dati/scorte.md` **right away**, in the same turn: units left (`--add` = boxes × units per box), updated-on date = today, run-out, send date; append one row per medicine to the pickup history. If the user corrects the units later, update the current row only: do not log the pickup twice.
4. Take the new run-out date and send date from `calcola.py`. Take those medicines out of any scheduled send still pending: if the send has no other medicines, cancel it; if it has others, **keep it for them**, updating message, date, job and reminders. If a medicine left in an already sent request has not been picked up, keep a last-useful-day reminder for it. Then schedule the new send as in Request mode, [Grouping](#grouping) included.
5. Reply with one line per medicine: units now, run-out date, date the request will go out. If the count was estimated, add "(estimated: tell me if it is wrong)". No questions, no comments on other rows unless something really is wrong. Example: "Aerius 5 mg: 45 compresse, finisce l'8/1, richiesta il 4/1".

## Rules

- Concise, direct, no filler. At most one question per reply, and only if the work cannot go on without the answer.
- Never send to an address or number other than the one saved in the profile: the test recipient in test mode, the doctor's in live mode.
- One message for all the medicines due within one working day of each other, in a single list (see [Grouping](#grouping)).
- No medical advice: never suggest medicines or dosage changes. Report any new symptoms or side effects the user mentions to the doctor as stated, without interpreting them.
- Posologia / units per day are used only to compute stock, never written in the message.
