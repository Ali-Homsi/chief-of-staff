# Cold-reply post pool

Shared state for `grok-reply-bot` refreshes and the `cold-pool-sweep` routine. Path: `/workspace/x-growth/reply-bot/pool.json`.

Do not put secrets in this file. It is a cache of public post metrics only.

## File shape

```json
{
  "updated_at": "2026-11-28T21:00:00Z",
  "posts": {
    "2126745690537865255": {
      "author": "Denche2005",
      "author_id": "1234567890",
      "followers": 7234,
      "created_at": "2026-11-28T18:31:00Z",
      "first_seen": "2026-11-28T20:41:00Z",
      "last_checked": "2026-11-28T22:00:00Z",
      "views": 4005,
      "likes": 70,
      "replies": 30,
      "reposts": 40,
      "quotes": 5,
      "bookmarks": 30,
      "lane": "x-creator-growth",
      "status": "watching"
    }
  }
}
```

- `updated_at`: ISO-8601 UTC time of the last write, or `null` if the pool has never been filled.
- `posts` is keyed by tweet id.

## Entry fields

| Field | Meaning |
|---|---|
| `author` | Handle, no `@` |
| `author_id` | Numeric X user id |
| `followers` | Author follower count at last check |
| `created_at` | When the post was published (UTC) |
| `first_seen` | When it first entered the pool (UTC) |
| `last_checked` | When metrics were last refreshed (UTC) |
| `views` `likes` `replies` `reposts` `quotes` `bookmarks` | Public metrics at last check |
| `lane` | `id` from `lanes.json` that found it |
| `status` | `watching`, `surfaced`, or `expired` |

## Add, keep, expire

Add a post when it is **1–12 hours old and has at least 200 views**, or it is **under 1 hour old, has at least 50 views, and views are climbing** versus the last check (or it is the first sighting at ≥50 views and still under 1 hour).

Leave `status` as `watching` while it is in the window and has not been pushed to the dashboard.

Set `status` to `surfaced` once it is pushed to the dashboard as a cold candidate. Do not keep resurfacing it.

Set `status` to `expired` when the post is older than 12 hours, or after it has been surfaced. Expired entries can be deleted on the next write.

Cap the file at **1,000 entries**. If a write would go over, drop expired rows first, then the oldest `first_seen` among remaining watching posts that are closest to expiry.

A Refresh or Load more should re-check watching posts by id in batches of up to 100 (one X read per batch) before running new lane searches. Skip ids already seen in the last few minutes.
