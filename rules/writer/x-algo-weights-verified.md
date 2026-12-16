# X algorithm weights, verified (read Dec 7, 2026, 19:20 Damascus)

Source: `xai-org/x-algorithm`, `home-mixer/params/param.rs` at commit `e19d150` (Dec 5, 2026, 21:50 Damascus). Machine copy: `x-algo-weights.json` (used by `lint-posts.py`). Re-read the repo before using any weight in a post; weights move (like went 0.5 to 0.708, not interested went -43.2 to -55.72, copy link went 20 to 0 to 20 in Nov).

| action | weight |
|---|---|
| share via copy link | 20.0 |
| reply | 5.0 (plus 15.0 boost on original posts between mutual follows, so 20.0 there) |
| quote | 5.0 |
| share via DM | 5.0 |
| follow author | 4.0 |
| share | 2.118 |
| repost | 1.0 |
| like | 0.708 |
| click-then-dwell time | 0.385 |
| click | 0.274 |
| open link | 0.2 |
| photo expand, dwell, quoted click | 0.05 each |
| profile click, video open, completion | 0.0 |
| not dwelled (scrolled past) | -0.02 |
| block author | -31.2 |
| not interested | -55.72 |
| mute author | -58.8 |
| report | -234.0 |

Age: `home-mixer/params/config.rs` sets `MAX_POST_AGE = 48 * 60 * 60`; the age filter drops For You candidates older than 48h.

How to say it honestly:
- A weight multiplies the predicted chance a viewer takes that action. It is not "20x" a like, and "one mute erases 83 likes" is false. The repo comment says so.
- Say "weight 20" or "the biggest weight in the file", not "20x".
- Name the file and commit in the image footer (`xai-org/x-algorithm param.rs, Dec 5 commit`).
- The stale values in `research/x-growth-playbook-2026-12-06.md` section 1.1 (not interested -43 to -47.5, like 0.7, click 0.3) are superseded by this file.
- Algorithm-weight recaps are already a pile of copies (stanleybystan, post2all, plumeio, tang-vu, sinyaltren). `content-pillars.md` check 4 drops a post that is "a recap of a viral algorithm post that already has a pile of copies". A weights post only passes if the weights are proof inside one working setup Ali runs, never the whole post.
