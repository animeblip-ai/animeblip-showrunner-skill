# CLAUDE.md

Guidance for Claude Code (and any agent) when **working on** the animeblip-showrunner-skill repo.

## What this is

The **Animeblip Showrunner skill package**: a `SKILL.md` behaviour guide, one Python script and a
few docs, installed into an agent's skills directory. It is **not** a backend service. The script
is a small client for Animeblip's MCP server (`POST {ANIMEBLIP_BASE_URL}/api/mcp`, JSON-RPC
`tools/list` and `tools/call`, `Authorization: Bearer ab_…`). The server lives at
`https://studio.animeblip.com`.

## Architecture

```
skills/animeblip-showrunner-skill/
  SKILL.md              ← what the agent loads: setup, the script, credits rule, flow, rules. Keep it short.
  scripts/animeblip.py  ← the only code: tools / call / upload over MCP
  docs/                 ← longer reference: workflows, triage-rules, cost-model-and-caps
README.md               ← user-facing: install, setup, layout
skill-card.md           ← one-screen quick reference
```

**Why one MCP client and not one script per endpoint:** every tool, field and limit comes from the
server's `tools/list`, so new tools work without a skill release and nothing drifts. Do not add
per-tool scripts or call REST routes directly. Add a script command only when an action cannot be
done with one `tools/call` (today: `upload`, which also PUTs the file to a signed link).

**Python standard library only.** A skill installed on a user's machine must not need `pip install`.

## Rules for edits

- Tool names, fields, enums and behaviour in SKILL.md and docs must match the live server
  (`python3 scripts/animeblip.py tools NAME` against the target server). Do not describe anything
  the server does not do.
- Keep SKILL.md tight (it is loaded into the agent's context); long material goes in `docs/`.
- SKILL.md frontmatter must stay valid YAML (the `description` is a `>-` block scalar; a plain
  scalar with `: ` in it breaks `npx skills add`). Keep `name: animeblip-showrunner-skill`.
- The customer-facing brand is **Animeblip**. Never use any other product or repo name in this repo.
- Never print, log or commit an API key.
- When you change a command or a doc name, update SKILL.md, README.md, skill-card.md and docs/ together.

## Design decisions (do not undo without being asked)

- **Instruction-driven, no managed loop.** The agent drives by polling `query_session` and sending
  `send_message`; end-to-end vs step-by-step is decided by what message is sent.
- **Credits need the user's yes.** The agent states the expected cost and waits for a yes before any
  call that can spend (`send_message` that generates media, `generate_audio`).
- **Spend is bounded by guidance** (~2 retries per scene, ~6 fix messages per episode, then ask).
- **Auth is an Animeblip API key** from an environment variable. No OAuth in the skill.

## Checks

No tests or build. Before handing over a change:

```bash
python3 -m py_compile skills/animeblip-showrunner-skill/scripts/animeblip.py
python3 skills/animeblip-showrunner-skill/scripts/animeblip.py --help
python3 skills/animeblip-showrunner-skill/scripts/animeblip.py call create_story --args '{"title":"Test"}' --dry-run
python3 -c "import yaml,sys; t=open('skills/animeblip-showrunner-skill/SKILL.md').read(); print(yaml.safe_load(t.split('---')[1])['name'])"
```

`--dry-run` never sends anything. Do **not** `git commit` unless the user asks.
