---
name: merged-prs-digest
description: Post to my Slack channel #workflow-slack-testing a list of my PRs that merged across salestech-be and frontend-monorepo — the last 24 hours by default, or an optional date range — as one "PRs merged since last update" message, PRs grouped under headings by what they're about, each bullet a short summary (not the PR title) with `be#`/`fe#` PR links. Reads GitHub with `gh`, skips any PR I already linked in #team-crm-workflow-reviews (checked with a paginated search, never a capped history read), and posts to #workflow-slack-testing only. Triggers on "merged PRs digest", "post my merged PRs", "what did I merge today", "what did I merge this week", "/merged-prs-digest".
---

# merged-prs-digest — post what merged to my channel

> Personal harness skill, self-contained. Standalone.

My own channel, #workflow-slack-testing, is the only destination. Posting there is my standing
ask, not the "never message people" boundary in `github.md`.

## 0. Pick the window

- **No argument → last 24 hours.**
- **A date range → those days.** Anything that names days counts: "past 7 days",
  "9/28–10/02", "since Monday", "yesterday". Resolve it to inclusive **local** calendar days
  `<START>`..`<END>` (`YYYY-MM-DD`, the machine's timezone); "past N days" is the last N days
  including today. Say the resolved range back in the report.

Either way it ends in **one** message.

## 1. Find the PRs

Separate commands, values pasted in literally — a worktree-isolated session refuses a `gh` call
with an inline `$(...)`.

**Last 24 hours:**

```bash
date -u -v-24H +%Y-%m-%dT%H:%M:%SZ
gh search prs --author=@me --merged --merged-at=">=<cutoff>" \
  --repo ReevoAI/salestech-be --repo ReevoAI/frontend-monorepo \
  --json title,url,number,repository,closedAt --limit 200 \
  --jq 'sort_by(.closedAt)[] | "\(.repository.name)#\(.number) \(.url) — \(.title)"'
```

**Date range:** GitHub's `--merged-at` dates are UTC, so search one day wider on each side
(`<START − 1 day>`..`<END + 1 day>`) and let `jq` keep only the local days you want;
`strflocaltime` converts to local time.

```bash
gh search prs --author=@me --merged --merged-at="<START-1>..<END+1>" \
  --repo ReevoAI/salestech-be --repo ReevoAI/frontend-monorepo \
  --json title,url,number,repository,closedAt --limit 200 \
  --jq 'map(select((.closedAt | fromdateiso8601 | strflocaltime("%Y-%m-%d")) as $d
    | $d >= "<START>" and $d <= "<END>")) | sort_by(.closedAt)[]
    | "\(.repository.name)#\(.number) \(.url) — \(.title)"'
```

"Mine" means PRs I authored — I merge my own, so author and merger are the same person.

## 2. Drop PRs I already announced

Any PR whose `github.com/ReevoAI/<repo>/pull/<number>` appears in a message of mine in
#team-crm-workflow-reviews is already sent — drop it. Compare case-insensitively on repo +
number; a message counts whatever its wording ("Merging …", a review ask, an earlier digest),
and so does a thread reply.

**Read the channel with `mcp__slack__conversations_search_messages`, never
`conversations_history`.** History silently stops at a message cap with no error and no usable
cursor: a 7-day read once came back ~12 hours short of its cutoff, and the 11 announcements in
the missing hours went out as "new". It also omits thread replies.

```
filter_in_channel: C0AQNQR0GV6     # #team-crm-workflow-reviews
filter_users_from: U09CJ1XJLEM     # me
search_query:      github.com
filter_date_after: <earliest merge day − 14 days>   # exclusive; I announce before merging
limit:             100
```

**Page until the last row's `Cursor` is empty**, passing it back as `cursor`. A page that ends
with a cursor is not the whole answer. If you can't get to an empty cursor (the tool errors, a
page fails), **stop and send nothing** — tell me the de-dupe couldn't be completed. Sending an
unchecked list is worse than sending none.

## 3. Draft the message

One message, whatever the window:

```
PRs merged since last update:

### <Group heading>
• <summary> - be#47759, be#47770, fe#24662
• <summary> - fe#24911

### <Group heading>
• ...
```

- **Group by what the work is about**, not by repo or day — a project ("Salesloft as a second
  sequencing provider"), a product area ("Integrations settings"), or a node's fixes ("Forward
  Email fixes"). Each group is a heading with its bullets under it. Unrelated one-offs share one
  "Fixes" group.
- **A bullet is a short summary in my words, not the PR title** — what changed for the user or
  the system, one clause. Drop ticket ids and conventional-commit prefixes. When several PRs
  build one piece of a project, they share a bullet and list every link on it (aim for about
  three bullets under a big project). Read a PR's body (`gh pr view <url> --json body`) when the
  title alone doesn't tell you what it does.
- **Links** are labelled `be#<number>` (salestech-be) and `fe#<number>` (frontend-monorepo),
  each pointing at the PR. Every PR left after step 2 appears exactly once.

**Nothing left ⇒ send nothing.** Tell me none merged, or that every one was already in the
channel, and stop.

## 4. Post it to my channel

`mcp__slack__conversations_add_message` with `channel_id: C09PUH99X6C`
(#workflow-slack-testing), the message as Block Kit `blocks`, and `text: "PRs merged since last
update"` as the notification fallback. Slack has no markdown headings, so build:

- a `section` block (`mrkdwn`) with `PRs merged since last update:`;
- per group, a `header` block (`plain_text`, the heading) followed by a `rich_text` block holding
  one `rich_text_list` (`style: bullet`) — each item a `rich_text_section` of `text` elements
  and `link` elements (`{"type":"link","url":"<pr url>","text":"be#47759"}`), comma-separated.

**`missing_scope`?** The `xoxp` user token in `~/.claude.json` lacks `chat:write`. Tell me
to add it under User Token Scopes in the Slack app, reinstall, and swap the new token in.

**Tool missing?** `slack-mcp-server` hides it unless `SLACK_MCP_ADD_MESSAGE_TOOL` is set.
Don't work around it (no `curl` with the token). Tell me to add
`"SLACK_MCP_ADD_MESSAGE_TOOL": "C09PUH99X6C"` to the `slack` server's `env` in
`~/.claude.json` and restart Claude Code. The channel-ID value allows posting only to
that channel.

## 5. Report

Say what was sent — the resolved window and how many PRs — and show me the digest in a fenced
block, headings as `###`, link labels as plain text. Name any PRs dropped as already announced.
