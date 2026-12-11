# Animeblip Showrunner — quick reference

One script calls any Animeblip MCP tool: `python3 scripts/animeblip.py …`. Full rules: `SKILL.md`.

## Env

| Var | Required | Default |
|---|---|---|
| `ANIMEBLIP_API_KEY` | yes (`ab_…`, from studio.animeblip.com/mcp → API Keys) | — |
| `ANIMEBLIP_BASE_URL` | no | `https://studio.animeblip.com` |

## Commands

| Command | Does |
|---|---|
| `tools` | List every tool |
| `tools NAME` | One tool's description and input schema |
| `call NAME --args '{…}'` | Call a tool (`--args-file F`, `--args -`, `--json`) |
| `upload PATH [--story S] [--brand B]` | Upload a local image or video → assetId |
| any command `--dry-run` | Print the request, send nothing |

## Main tools

| Job | Tools |
|---|---|
| Guide for a job | `get_guide` (`story-video`, `brand-setup`, `research`, `content-factory`, `publish`) |
| Start a video | `list_art_styles`, `list_presets`, `create_story`, `create_episode` |
| Drive and watch | `send_message`, `query_session`, `get_project_state` |
| Files | `upload` (script), `upload_image`, `upload_video`, `list_assets`, `update_asset` |
| Brands | `list_brands`, `get_brand`, `create_brand`, `update_brand`, `*_product` |
| Resume | `list_projects` |

## Flow

```
get_guide → create_story (videoType, targetDuration, vibe set) → get_project_state (prices)
→ estimate + user's yes → send_message (… "don't stop for input") → query_session every ~60 s → deliver
```

## On each poll

- `agent_processing` / `batch_running` → keep polling (~60 s)
- final video URL → deliver
- `failures[]` → content block: stop and tell the user; "still running" / "another chat": wait and resend; other: retry that scene
- agent asked something (`messages[]`) → answer in the same `chatSessionId`
- `idle`, nothing else → send the next step

## Spend

Say the cost and get a yes before `send_message` / `generate_audio`. ~2 retries per scene, ~6 fix messages per episode, then ask.
