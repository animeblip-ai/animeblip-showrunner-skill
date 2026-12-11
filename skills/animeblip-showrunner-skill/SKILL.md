---
name: animeblip-showrunner-skill
description: >-
  Animeblip Showrunner — make complete AI videos with Animeblip's production agent (screenplay, consistent characters and elements, scene images, scene videos, final cut) in 900+ art styles, as story videos, anime micro-dramas, ads and UGC videos from ready presets, brand videos and episodic series. Drives Animeblip end-to-end through its MCP tools with one standard-library Python script, acting as the producer and reviewer. Use when the user wants AI video generation, a multi-scene story video, a micro-drama, an ad or UGC video, a video for their brand, a storyboard, or to produce, review or continue an Animeblip video, episode or series. Triggers animeblip, showrunner, AI video generation, text-to-video, story video, micro-drama, UGC ad, product ad, storyboard, episodic anime, "produce an episode", "auto-produce a series".
user-invocable: true
metadata:
  {
    "openclaw": {
      "emoji": "🎬",
      "requires": { "bins": ["python3"], "env": ["ANIMEBLIP_API_KEY"] },
      "primaryEnv": "ANIMEBLIP_API_KEY"
    }
  }
---

# Animeblip Showrunner

Animeblip's production agent makes the whole video: screenplay → characters → elements
(locations, props) → scene images → scene videos → background music → final cut. You are its
producer: brief it, poll it, review what it made, fix single scenes, deliver. Every action is
an Animeblip MCP tool, called through one script.

## Setup

```bash
export ANIMEBLIP_API_KEY="ab_..."                         # studio.animeblip.com/mcp → "API Keys". Never print it.
export ANIMEBLIP_BASE_URL="https://studio.animeblip.com"  # optional; change only to test another server
```

## The script

```bash
A={baseDir}/scripts/animeblip.py
python3 $A tools                                      # every tool, one line each
python3 $A tools create_story                         # full description + input schema of one tool
python3 $A call create_story --args '{"title":"..."}' # call a tool, prints its result
python3 $A upload ./hero.png --story S                # local image/video → assetId (--brand B optional)
```

- Tool names may drop the `animeblip_` prefix. Large arguments: `--args-file args.json` (or `--args -` for stdin).
- Shorthand below: `tool {"field"}` means `python3 $A call tool --args '{"field": ...}'`; arguments always go in `--args`.
- `--json` prints the whole result; `query_session` then also has `structuredContent` with `storyId`,
  `chatSessionId`, `state`, `finalVideoUrl`, `finalVideoStatus`, `toolLogsSummary`, `failures`, `messages`, `cursor`.
- `--dry-run` prints the request and sends nothing.
- Exit code 1 = the tool ran and reported an error (e.g. story not found). Exit code 2 = the request
  failed: invalid arguments, unknown tool, bad key, network or server error.
- Read a tool's description (`tools NAME`) before its first use: it is the source of truth for fields and limits.

## Start every job with its guide

`python3 $A call get_guide --args '{"topic":"story-video"}'` and follow it. Topics: `story-video`
(story, ad, UGC, series), `brand-setup`, `research` (brand research with your own web tools),
`content-factory` (videos made in code), `publish` (Instagram through Meta's API; Animeblip does not post).

## Credits: say the cost, get a yes, then spend

Credits are charged when media is generated: images, scene videos, background music and speech.
The calls that can spend are `send_message` (whenever the message lets the agent generate media)
and `generate_audio`. Before either:

1. `get_project_state` → its `Credits:` line gives the balance, video credits per second and image credits each.
2. Estimate: seconds of video × video credits/sec + images × image credits (each new character and
   element image, plus one per scene in an image-based workflow). On a new, empty story the
   `Video workflow` line is not shown yet: quote both totals, with and without one image per scene.
   Background music is extra and not priced by the tools. `generate_audio` states its price in its description.
3. Tell the user the estimate and the balance and wait for an explicit yes. `Credits: unknown` means
   the balance could not be read: give the estimate, say so, and still wait for the yes. Every
   regeneration is a new charge: ask again before a fix that regenerates media.

Stories made through MCP skip Animeblip's per-video confirmation, so the user's yes is the only gate.
No tool stops a run once it has started. Details: `docs/cost-model-and-caps.md`.

## Make a video (default flow)

1. Look: `list_art_styles {"search":"<look words>"}` → pick an `id`, or `create_art_style` from the user's images. Omitted = Anime6.
2. `create_story` with `title`, `idea`, `artStyleId`, `aspectRatio`, `languageCode` and always
   `videoType`, `targetDuration`, `vibe` (see Rules: unset ones make the agent pause on a card you cannot answer).
3. `get_project_state` → estimate → the user's yes.
4. `send_message {"storyId","message"}`: the brief, ending with "Produce the complete final video
   end-to-end — don't stop for input." Keep the returned `chatSessionId`.
5. Poll `query_session {"storyId","chatSessionId","afterSeq": <cursor>}` every ~60 s, no faster. Pass 0
   while the returned `cursor` is null (never pass null: it is rejected).
   A full video takes 10-30 minutes. Act on each poll per `docs/triage-rules.md`.
6. Deliver the final video URL and the editor link.

## Other jobs (steps and examples: `docs/workflows.md`)

| Job | Tools |
|---|---|
| Ad or UGC from a preset | `list_presets` → `list_presets {"presetId"}` → `create_story {"presetId","targetDuration","vibe"}` (+ `brandId`, `characters`, `elements`) → flow from step 3 |
| Remake the user's own video | `upload` the video → `create_story {"referenceAssetId"}`; `videoType: "ad_multiplier"` remakes it closely |
| Video for a brand | new brand: guide `brand-setup`; existing: `list_brands` → `create_story {"brandId"}`; a product's image goes in as a `prop` element |
| Next episode of a series | `create_episode {"fromStoryId"}` (optional `targetDuration`, `vibe`) → flow from step 3 |
| Use the user's files | `upload` → assetId; new story: `characters[]` / `elements[]` in `create_story`; existing story: images in `send_message` `attachmentAssetIds`, a video by naming its assetId in the message |
| Resume earlier work | `list_projects` → storyId |
| Get files | `list_assets {"storyId","mediaType":"video"}` (or `image`, `motion`, `audio`) |

## Review and fix

- Review as you go when the brief is risky or the user asks: send "Write the screenplay only, then
  stop.", poll until idle, read `get_project_state`, critique, then send the next scoped step.
  This mode puts screenplay approval before any image or video spend; the default flow does not.
- A scene's image or video exists only when its `imageUrl` / `videoUrl` is set. `hasImage` / `hasMotion` alone prove nothing.
- `videoWorkflow`: `reference` → scene images are optional; `start-frame` / `storyboard-grid` → each scene needs its image before its video.
- Fix one scene by naming it ("regenerate scene 3's video: ..."). Never regenerate everything for one bad shot.

## Rules

- The production agent has no web search: research facts yourself and put them in the brief.
- Setup card: if `videoType`, `targetDuration` or `vibe` is unset, the agent shows the user a setup
  card and waits up to 1 hour. You cannot see or answer it, and the chat stays busy. Set all three at
  `create_story`, and end one-shot briefs with "don't stop for input".
- Chats: each chat runs one agent turn at a time. Busy → wait and retry. Without `chatSessionId` a
  message may go to another chat, which does not see earlier messages; to answer the agent, use the same `chatSessionId`.
- Length: an N-second video gets the smallest `targetDuration` above N (30 s → `<1m`). `<15s` and `<30s`
  are one scene: use them only when N fits in one scene of the max scene length that
  `get_project_state` shows. Let the agent split scenes; if you write them yourself, aim for ~80% of that max each.
- Spend bounds: ~2 retries per scene, ~6 fix messages per episode, then stop and ask the user.
- Never print, log or commit the API key.

## Unattended (cron)

Each wake does one poll-and-act step. Keep `storyId`, `chatSessionId` and `cursor` between wakes.
A busy chat means the run is still going: exit and let the next wake continue. Spending still needs the user's yes.
