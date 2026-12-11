# Animeblip Showrunner — AI video creation skill

Turn a one-line idea into a complete **multi-scene video** — screenplay → consistent characters →
consistent elements (locations/props) → scene images → scene videos → final cut — in 900+ art
styles: story videos, anime micro-dramas, **ads and UGC videos from ready presets**, videos for
**your brand**, and **episodic series**. This skill lets **any AI agent** (Claude Code, Cursor,
Gemini CLI, Codex, OpenClaw, …) drive [Animeblip](https://animeblip.com)'s production agent
end-to-end.

> Keywords: AI video generation · text-to-video · image-to-video · anime · vertical micro-drama ·
> UGC ad · product ad · storyboard · multi-scene story video · consistent characters · episodic
> series · AI showrunner.

**How it works:** Animeblip's production agent makes the video. This skill makes your agent its
producer: it briefs the agent, polls progress, reviews the screenplay and designs, fixes single
scenes, and delivers the final video. It calls Animeblip's MCP tools through one small Python
script, so it always has the same tools as the Animeblip MCP server.

## Install

```bash
npx skills add animeblip-ai/animeblip-showrunner-skill
```

[`skills`](https://github.com/vercel-labs/skills) is Vercel Labs' cross-platform skill installer;
it works with Claude Code, Gemini CLI, Codex, Cursor and many other agents. Install into a specific
agent with `-a`:

```bash
npx skills add animeblip-ai/animeblip-showrunner-skill -a claude-code
```

The installable skill lives in `skills/animeblip-showrunner-skill/` inside the repo, so
`npx skills add` bundles its `SKILL.md`, `scripts/` and `docs/` together. To install from a local
checkout, copy that folder into your agent's skills directory:

```bash
git clone https://github.com/animeblip-ai/animeblip-showrunner-skill.git
cp -r animeblip-showrunner-skill/skills/animeblip-showrunner-skill ~/.claude/skills/
```

## Setup

1. Sign in at [studio.animeblip.com/mcp](https://studio.animeblip.com/mcp) and create a key in the
   **API Keys** section. It is shown once; keep it secret.
2. Put it in your environment:

```bash
export ANIMEBLIP_API_KEY="ab_..."                         # your Animeblip API key
export ANIMEBLIP_BASE_URL="https://studio.animeblip.com"  # optional; defaults to this
```

Python 3 standard library only; nothing to install.

## Usage

Describe what you want; the agent picks up the skill:

```
Make a 45-second vertical anime micro-drama: a wronged heiress returns with the power to expose
liars. Produce the complete final video.
```

The agent reads Animeblip's guide for the job, creates the story with the right settings, tells
you the expected credit cost and waits for your yes, sends the brief, polls until the final video
is ready, fixes failed scenes, and gives you the link.

## Credits

Generating images, scene videos, background music and speech uses your Animeblip credits. The
skill tells the agent to state the expected cost and get your yes before every call that can
spend, and to stop and ask after a few failed retries. Creating stories, uploading files and
reading progress are free.

## Layout

```
animeblip-showrunner-skill/              # the GitHub repo
├── README.md                            # this file
├── CLAUDE.md                            # maintainer guidance
├── LICENSE                              # MIT
├── skill-card.md                        # one-screen quick reference
└── skills/
    └── animeblip-showrunner-skill/      # the installable skill
        ├── SKILL.md                     # what the agent loads: setup, script, flow, rules
        ├── scripts/
        │   └── animeblip.py             # MCP client: tools, call, upload
        └── docs/
            ├── workflows.md             # step-by-step recipes per job
            ├── triage-rules.md          # what to do on each poll and failure
            └── cost-model-and-caps.md   # what costs credits, how to estimate, spend bounds
```

```bash
python3 skills/animeblip-showrunner-skill/scripts/animeblip.py tools                 # list Animeblip's tools
python3 skills/animeblip-showrunner-skill/scripts/animeblip.py call list_projects    # call one
python3 skills/animeblip-showrunner-skill/scripts/animeblip.py call list_projects --dry-run   # show the request only
```

## Links

- Animeblip: https://animeblip.com
- Studio and API keys: https://studio.animeblip.com/mcp

## License

[MIT](LICENSE)
