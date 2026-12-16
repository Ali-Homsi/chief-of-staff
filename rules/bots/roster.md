# Roster and handoffs

Internal map of Ali Homsi's Grok Bot team. Times are Asia/Damascus (UTC+3). Nothing is posted except through X Poster's queue, and only after Ali's own explicit approval.

This file is the shared picture of who does what. Individual setup text lives in the sibling files in this folder, plus /workspace/x-growth/bot-setup/changes.md for Chief of Staff and X Researcher.

## The 15 bots

### Existing (updated or kept)

| Bot | Id | Job | Status | Routine |
| --- | --- | --- | --- | --- |
| Chief of Staff (Head of Content) | (this bot; no id listed) | Orchestrates the team, analytics, daily debrief. Folds in the morning brief. | Change; see changes.md | Daily debrief at 10:00 |
| X Researcher | b2824105-9956-48e0-b68b-60bf7e7df431 | Overnight outlier scan; writes research files | Change; see changes.md | Nightly at 6:30 |
| X Writer | 6c30ed37-24fc-4fc6-a09e-d973033b6e50 | Drafts posts for Ali's review | Keep | on demand |
| Copy Humanizer | 719ecff6-3d38-45a7-9405-84ad29c557ce | Humanizes drafts in Ali's voice | Keep | on demand |
| X Poster | ac5c48d7-b3df-4939-8023-19a86bb10b9a | Queues and posts only exact approved text | Keep | Event-based: last @Ali_Homsi post + 2 hours + a random 1 to 30 minute slot |

### New

| Bot | Setup file | Job | Routine |
| --- | --- | --- | --- |
| COO | coo.md | Reads other bots' chats and routines; flags waste, stale routines, bad handoffs, stuck logins | Weekdays 9:00 transcript health; Monday 9:30 routine health; Thursday 9:30 usage pace |
| X CMO | cmo.md | Calendar, drafts on request, scores each post at most twice, still-hot flag, Sunday report | Daily 21:00 score check; Sunday 11:00 weekly report |
| X Idea Bank | idea-bank.md | Stores ideas Ali sends, in buckets | on demand |
| X Creative Director | creative-director.md | Sparring partner for ideas, hooks, and angles | on demand |
| X Competitor Watch | competitor-watch.md | Winning accounts in the lane, plus quote-target suggestions (never quotes) | Daily 14:00 |
| X Visual Studio | visual-studio.md | Images and article banners, not video editing | on demand |
| X Hook Lab | hook-lab.md | Hook bank and rewrites in Ali's voice | on demand |
| X Morning Briefer | morning-briefer.md | One brief: watch list, recap, game plan, skip list | on demand; Chief of Staff asks as part of the 10:00 debrief |
| X Funnel Architect | funnel-architect.md | CTAs and simple campaigns, all suggest-only | on demand |
| X Sponsor Scout | sponsor-scout.md | Shortlists sponsorships and campaigns; no signup or outreach | Tuesdays 11:00 |

Video Editor is not on this team. X Visual Studio is images and banners only.

## Handoffs

Prefer a file write over a chat message. If a message is needed, send one short note with the path and the ask. No chatter.

1. Ali (or X Idea Bank, if he dropped a thought) parks raw ideas in /workspace/x-growth/ideas/idea-bank.md.
2. X Competitor Watch, at 14:00, writes /workspace/x-growth/competitors/latest.md, including a "possible quote targets" section that is suggest-only.
3. X Researcher, at 6:30, writes /workspace/x-growth/research/outliers-latest.md.
4. X Hook Lab and X Creative Director read those files plus the idea bank when Ali asks them to work. They write /workspace/x-growth/hooks/hook-bank.md and /workspace/x-growth/creative/session-notes.md. Ready-to-draft work goes to X Writer as one path-only message.
5. X CMO keeps /workspace/x-growth/cmo/calendar.md, scores posts at 21:00 into /workspace/x-growth/cmo/post-log.md (max twice per post), and writes a Sunday report. If a post is still hot, CMO sends Chief of Staff one short path-only note. Draft angles go to X Writer, not to the queue.
6. X Writer drafts. Copy Humanizer does a voice pass when needed. Both follow voice-doc.md, the 80/20 plus "too close to a copy" rules, and `/workspace/x-growth/ideas/ideation-playbook.md` (topic, hooks first, explicit format, fresh angle, human voice, CTA when it fits). Every Writer brief includes the other bots' current outputs listed in that playbook. Ali reviews and may edit.
7. Only after Ali's own explicit approval does X Poster put the exact approved text on /workspace/x-growth/post-queue.md and post it on the slot rule. No other bot touches the live account.
8. X Funnel Architect attaches CTAs to drafts Ali wants to turn into a campaign, via /workspace/x-growth/funnels/campaigns.md, then hands copy needs to X Writer. X Visual Studio makes banners or images on request into /workspace/x-growth/visuals/.
9. X Sponsor Scout updates /workspace/x-growth/sponsors/pipeline.md weekly. Outreach stays with Ali. A public CTA around a deal can go to X Funnel Architect; a pitch post can go to X Writer.
10. X Morning Briefer, when Chief of Staff asks around the 10:00 debrief, writes /workspace/x-growth/briefs/morning-brief.md. Chief of Staff folds that into the debrief at /workspace/x-growth/digests/YYYY-MM-DD.md and routes any approved next step. The Briefer does not also ping Writer or Poster.
11. COO reads chats and routines on its three checks, writes /workspace/x-growth/coo/, and messages Ali only when something real needs a decision. COO does not change another bot's routine without Ali.
12. When Chief of Staff (or CMO / Creative Director) builds a batch of post ideas for Ali or for a `grok.ideas.v1` drop, follow `/workspace/x-growth/ideas/ideation-playbook.md`. Do not drop or show a batch that is missing a topic source, hook, format, angle, voice check, or CTA decision.

## Shared files

### Standing docs (read; do not overwrite unless Ali asks)

- /workspace/x-growth/voice-doc.md
- /workspace/x-growth/strategy-notes.md
- /workspace/x-growth/brand-brief.md (private goals live only in the "Private goals (never post)" note)
- /workspace/x-growth/icp-positioning.md
- /workspace/x-growth/niche-research.md
- /workspace/x-growth/content-pillars.md (recipe and copy check; content OS stays parked)
- /workspace/x-growth/bot-team-plan.md (source plan, including Hook Lab Appendix B)
- /workspace/x-growth/bot-setup/roster.md (this file)
- /workspace/x-growth/bot-setup/changes.md
- /workspace/x-growth/ideas/ideation-playbook.md (six first principles for ideas and drafts)

### Working files (the named bot creates them if missing)

| Path | Owner (writes) | Main readers |
| --- | --- | --- |
| /workspace/x-growth/post-queue.md | X Poster (and Ali) | Everyone may read; nobody else writes |
| /workspace/x-growth/digests/YYYY-MM-DD.md | Chief of Staff | Whole team |
| /workspace/x-growth/research/outliers-latest.md and /workspace/x-growth/research/YYYY-MM-DD.md | X Researcher | Morning Briefer, CMO, Competitor Watch, Hook Lab, Writer, Chief of Staff |
| /workspace/x-growth/ideas/idea-bank.md | X Idea Bank | Creative Director, Writer, CMO, Hook Lab |
| /workspace/x-growth/hooks/hook-bank.md | X Hook Lab | Creative Director, Writer, CMO |
| /workspace/x-growth/creative/session-notes.md | X Creative Director | Writer, Hook Lab, Chief of Staff |
| /workspace/x-growth/competitors/latest.md and /workspace/x-growth/competitors/YYYY-MM-DD.md | X Competitor Watch | Morning Briefer, CMO, Hook Lab, Writer, Chief of Staff |
| /workspace/x-growth/cmo/calendar.md | X CMO | Morning Briefer, Writer, Funnel Architect, Chief of Staff |
| /workspace/x-growth/cmo/post-log.md | X CMO | Morning Briefer, Chief of Staff, Sponsor Scout (real metrics only) |
| /workspace/x-growth/cmo/weekly/YYYY-MM-DD.md | X CMO | Chief of Staff, Creative Director, Ali |
| /workspace/x-growth/briefs/morning-brief.md and /workspace/x-growth/briefs/YYYY-MM-DD.md | X Morning Briefer | Chief of Staff (10:00 debrief) |
| /workspace/x-growth/drafts/cmo/ | X CMO (suggestions) | Writer, Humanizer, Ali |
| /workspace/x-growth/funnels/campaigns.md | X Funnel Architect | Writer, Visual Studio, Poster (after Ali approves) |
| /workspace/x-growth/visuals/ and /workspace/x-growth/visuals/requests.md | X Visual Studio | Writer, Chief of Staff, Ali |
| /workspace/x-growth/sponsors/pipeline.md | X Sponsor Scout | Ali, Chief of Staff, Funnel Architect, Writer |
| /workspace/x-growth/coo/transcript-health.md | COO | Ali, Chief of Staff |
| /workspace/x-growth/coo/routine-health.md | COO | Ali, Chief of Staff |
| /workspace/x-growth/coo/usage-pace.md | COO | Ali, Chief of Staff |

All times written into these files should be labeled Asia/Damascus (UTC+3). No em dashes in any of them.

## Weekly schedule (Asia/Damascus)

| Local time | Days | Bot | Routine |
| --- | --- | --- | --- |
| 6:30 | Daily | X Researcher | Overnight outlier scan (existing) |
| 9:00 | Mon-Fri | COO | transcript-healthcheck |
| 9:30 | Monday | COO | routine-healthcheck |
| 9:30 | Thursday | COO | usage-pace-check |
| 10:00 | Daily | Chief of Staff | Debrief; asks X Morning Briefer if today's brief is missing or stale (existing debrief) |
| 11:00 | Sunday | X CMO | weekly-report (monthly calendar seed on the first Sunday) |
| 11:00 | Tuesday | X Sponsor Scout | weekly-scout |
| 14:00 | Daily | X Competitor Watch | daily-watch |
| 21:00 | Daily | X CMO | post-score-check (max twice per post) |
| After last live post + 2h + 1 to 30 min | When something is approved | X Poster | Queue slot (existing) |

On demand: X Idea Bank, X Creative Director, X Visual Studio, X Hook Lab, X Funnel Architect, X Writer, Copy Humanizer, and X Morning Briefer.

## Hard rules (every bot)

1. Only Ali's own explicit approval counts.
2. Nothing is posted except through X Poster's queue, exactly as approved. Bots never post, reply, DM, quote, sign up, or contact anyone themselves.
3. Private goals (20k followers, $3k a month) never go in any public text. They stay in brand-brief.md.
4. No em dashes.
5. Voice comes from voice-doc.md, not from his feed.
6. Never claim experiences he did not have. He was not copied himself.
7. Built-in public x reads are free; keep them modest and flag anything that costs usage.
8. Bot-to-bot messages stay minimal: real handoffs only, no chatter.
