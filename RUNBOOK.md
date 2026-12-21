# Claude ads runbook (for scheduled runs). Written Dec 18 2026.
Google Ads API: `cd ~/mnt/claude-ads-key./toolkit && python3 -c "from gads import *; t=token(); print(q(t,'CID','SELECT ...'))"`
- token() -> access token; q(tok,cid,gaql) -> list or ('ERR',code,text); call('v25',path,tok,body) for mutate (always validateOnly first).
- Manager (login) account: 3816259576 (Sharp Media PPC). Exclude Local Services campaigns.

Accounts (Google Ads customer IDs):
3 Bros 8063589709 (off on purpose) | ADL 6166888319 | AMOR 2037602270 | Certified Green 6020438582 | Organic Choice 9480192331
AC Doctor 2258837964 | Near Me Garage 3987209144 | BFresh 9372159296 | Central 5545624291 | Deluxe 2594624447 | Ducts All Done 5608313468
Eco-Safe 2533627700 | GM Acoustic 4824080307 | Go Air 4236140556 | Go Chimney 6899017362 | Melikson 1556641394 | Green Air 6967361776
Hilltop 9779289429 | Impact 2702779580 | Leader Local 9268202145 | Leader Restoration 3649745664 | NCR 5998644935 | NEMA 7576376915
Premium 7619602729 | Pure Turf 6051457337 | Sunny 7248725633 | Turbo 2791168149

The working list: Claude Sheet "Client ads: change log and open items"
(project ab2543d2-d45c-493a-a8b6-8ebb0798d247, node a1f3ddc2-67a4, engine workbook; tabs Goals, Check-ups, Change log, Client activity, Open items; design doc: Claude Doc project 511eafd2-28ac-48c8-8206-4e863cabcdc8).

Adir's rules (short): negatives OK without asking (never negate real services); budgets, bid targets, pauses, new ads need his OK unless a check-up row says it is pre-approved; targets move max ~10% then wait 3-4 days;
CTM: look only unless he approved; Power Dispatch: read only, Melikson data only; never type passwords. Log every change in Change log AND Client activity.

## Follow-up rule (Adir, Dec 18)
- Every change Claude makes (or Adir approves) gets a follow-up the same moment, without being asked: update the client's row in Goals and add a dated row in Check-ups (what to check, good/bad decision, what is pre-approved).
- Judge results by conversions and cost per conversion against the client's goal (Client profiles: Conversions/day goal), not by impressions.
- Pick check dates by the account's ad schedule: count only days the ads run (e.g. AC Doctor: Sat off, Fri ends 3 PM PT).

## Follow-up audit: run this in EVERY check-up run (Adir, Dec 18)
Safety net so no change goes without a follow-up, even if the chat forgot:
1. For every account, pull Google change history since the last run (change_event, last ~26 hours, ALL users: Claude's API user and Adir's own login), resource types CAMPAIGN, CAMPAIGN_BUDGET, BIDDING_STRATEGY, CAMPAIGN_CRITERION (locations, schedules), AD_GROUP_CRITERION bids, CONVERSION_ACTION.
2. For each meaningful change (budget, target or bid strategy, status on/off, locations or location setting, conversion goal), look for a row in Check-ups dated after the change for that account. Ignore negatives and small text edits.
3. If none: add one now (check date = 3-4 days the ads actually run, using the account's ad schedule; what to check = conversions and cost per conversion against the goal; good/bad decision), update the client's row in Goals, and log it in Client activity.
4. In the email, list "Follow-ups added for changes that had none" so Adir sees it.

## Reversing and location settings (Adir, Dec 18)
- Claude may change a location setting (presence vs presence-or-interest) or reverse a recent change on its own when it was part of a plan made with Adir, or when it is clearly needed and the data shows it is not working. Always log it and add a follow-up.
- Never switch things on and off without a reason in the data.
- AC Doctor: if conversions stay under 3 a day, switch locations back to "presence or interest".

## Client goal emails (Adir, Dec 18) - drafts to Adir only, never sent to clients without his yes
- Source: Goals tab columns J-L ("Client sees", "Client status", "Client goal last changed"). Only rows with J filled are client goals. One current version per goal: when Adir changes a client goal (e.g. $190 -> $200), overwrite J and the date; never list old and new together.
- Internal bid targets (tCPA/ROAS steps) are steps toward the goal, not client goals. They appear only as a plain-words step if big.
- Client status words only: "Working on it", "Completed" (or "Waiting on you" for a request). Never say behind, never show bad days or call counts against the goal.
- Monday morning run: one draft per client with client goals: their current goals, which are completed, big steps taken toward them since last Monday, and anything waiting on them. Plain words, no ad jargon.
- Event drafts (any run): when a client goal is added or changed, a big step is taken (new campaign, new offer, big budget move), or a goal is met.
- Keep every change in sync: when a change affects a goal, update that goal's row (internal columns and J-L) in the same step.
- Monthly summary: first Monday of the month replaces that week's Monday draft: goals completed this month, big steps taken, goals for next month. Max one client email per day per client; if an event and the Monday summary fall together, fold the event into the summary.

## Conversion delay (Adir, Dec 18)
Google Ads shows conversions 1-3+ hours late (CallRail/CTM uploads can be later). Never report "0 conversions today" from Google Ads alone: check the call tracker for today's real calls first (CTM call log, or CallRail call log for Deluxe/Premium/Turbo, first-time callers marked with a dot).

## Check log (Adir, Dec 18) - every run writes it, nothing silent
Sheet tab "Check log": one row per thing checked, every run (hourly alert check and the 3 daily check-ups), even when no action is taken.
Columns: Date and time (ET) | Run | Account | What tripped or was checked | What I found (numbers) | Verified in (CTM / CallRail / Google Ads) | Resolution (action taken, or none) | Why | Next.
Example: Turbo alerted $300 with 0 conversions -> CallRail shows 2 first-time calls today -> about $150 per call vs $90 goal -> no action, proposed click cap, because bidding changes need Adir's yes -> Monday check.
A check-up with nothing wrong still writes one row: "All accounts - no issues" with the key numbers. If a run cannot reach something (folder, sign-in), log that too.

## Call tracking per client (Adir, Dec 19)
- CallRail: Sunny, Deluxe, Premium, Turbo (account 856364567), ADL, Go Chimney and Go Air Ducts (Go Air Ducts Group account), AMOR (Jackey's key solution account, company AMOR air duct), GM Acoustic.
- CTM: the rest (Melikson/Leaders/Liem/Tip Top in Main 411316; Eco-Safe, Organic Choice, Certified Green, BFresh in Rabbani 411313; others in their own accounts).

## Cloud toolkit (Dec 19) - use this first, the Mac folder is the backup
Google Ads API without the Mac: repo sharpmediappc/claude-ads-runner (branch `requests`).
- Clone: `git clone --depth 1 -b requests https://github.com/sharpmediappc/claude-ads-runner /home/claude/claude-ads-runner`
- Use: `cd /home/claude/claude-ads-runner/tools && python3 -c "from gads import *; t=token(); ..."` (same token/call/q helpers as the Mac gads.py).
- token() asks GitHub for a 1-hour pass (about 30-60 s the first time, then cached in /tmp for the rest of the run). The key stays in the GitHub secret GADS_KEY_JSON; never copy it anywhere.
- If the pass does not arrive in 4 minutes, retry once. If it still fails, log it in Check log as a FAILED run (no account data read) and email Adir. (Since Dec 20 the scheduled tasks run in the cloud and use only this path; the Mac key file is no longer used.)

## CTM and CallRail through GitHub (Dec 19) - READ ONLY
- `from cloudpass import lookup; r = lookup(ctm=['accounts/<id>/calls.json?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&per_page=150'], callrail=['a/<account_id>/calls.json?date_range=today&fields=first_call'])`
- Batch every path you need into ONE lookup call (each call waits ~20-40 s). Only GET; never change anything in CTM or CallRail.
- CTM agency key covers all 30 CTM accounts (agency 411307). CallRail key: secret CALLRAIL_API_KEY (when Adir adds it).
- Use these to verify calls before saying "0 conversions" (Google lags 1-3 h).
- Changes are possible (Adir gave write access in CTM and CallRail, Dec 19) but ONLY when Adir asks or approves: lookup(writes=[{'system':'ctm'|'callrail','method':'POST'|'PUT'|'DELETE','path':'...','body':{...},'approved_by':'Adir <date>: <what he said>'}]). Requests without approved_by are refused. Log every change in Change log and Client activity.

## Heartbeat = accounts actually read (Dec 20)
- A run only counts as working if it actually read Google Ads data. In every scheduled run, record in Check log: accounts expected vs accounts read (e.g. "26/26 read").
- If fewer than all accounts were read (no token, API error, CTM/CallRail timeout), the Check log row says FAILED or PARTIAL, names what failed, and Adir gets an email with subject "Claude check-up FAILED: <reason>". Never write "script is running" as proof that monitoring works; the 7:43 AM email only proves the Google Ads script ran.
