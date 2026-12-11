# Credits and keeping spend bounded

## What costs credits

Credits are charged when media is generated, at the moment each item starts:

| Media | Price comes from |
|---|---|
| Scene video | the story's video model: credits per second × seconds of video |
| Image (character, element, scene, sidebar image) | the story's image model: credits per image |
| Background music | a fixed price per track (not shown by the tools) |
| Speech (`generate_audio`) | credits per started 1,000 characters, stated in the tool's description |

Creating stories, episodes, brands, products and art styles, uploading files, and every read
(`get_project_state`, `query_session`, `list_*`, `get_*`) do not charge credits.

So the calls that can spend are `send_message` (when the message lets the agent generate media)
and `generate_audio`. Prices differ per model and change over time: never quote a number from
memory, read it.

## Estimate, tell, ask

1. `get_project_state` prints `Credits: <balance> | Video: <n> credits/sec | Image (<model>): <n> credits each`.
   It also names the video model and its max scene length. These show even before any scene exists;
   `Credits: unknown` means the balance could not be read.
2. Estimate the message you are about to send:
   - video: total seconds (from `targetDuration` or your script) × video credits/sec;
   - images: one per new character and element, plus one per scene when `videoWorkflow` is
     `start-frame` or `storyboard-grid`, × image credits. On a new, empty story the `Video workflow`
     line is not printed yet: quote both totals, with and without one image per scene;
   - say that background music comes on top and is not priced by the tools.
3. Tell the user the estimate and the balance in one or two lines and wait for an explicit yes.
   If the estimate is above the balance, say so before anything else. If the balance is unknown,
   give the estimate, say the balance could not be read, and still wait for the yes.
4. A fix that regenerates media is a new charge: estimate and ask again.

Stories made through MCP auto-approve video generation, and no tool stops a run once it has
started, so the user's yes before `send_message` is the only gate.

Not enough credits: the item is not charged and its failure in `failures[]` reads "Not enough
credits: this needs N credits." Tell the user; do not retry.

## Keep spend bounded

- The gate is always the user's yes on the estimate. Reviewing the screenplay before any image or
  video spend is optional: use per-step mode ([workflows.md](./workflows.md)) when the brief is risky
  or the user asks; the default flow produces end-to-end after the yes.
- Fix by naming the scene; never regenerate everything for one bad shot.
- About 2 retries per scene and about 6 fix messages per episode, then stop and ask the user.
  You keep the count; nothing enforces it.
