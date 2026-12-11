# Triage rules

Each poll of `query_session` becomes one decision. Poll with the `chatSessionId` that
`send_message` returned and `afterSeq` = the `cursor` from your previous poll, so new agent messages
come back too. Pass 0 the first time and while `cursor` is null (it is null until the chat has
messages); `afterSeq: null` is rejected. Use `--json` to read the same data as `structuredContent`:

```
{ storyId, chatSessionId, state, finalVideoUrl, finalVideoStatus, toolLogsSummary,
  failures: [{ op, scene, error }], messages: [{ role, text, sequenceNumber }], cursor }
```

`state` is one of `agent_processing` (the agent is planning), `batch_running` (media is being
generated), `batch_failed` (a step failed), `idle` (nothing running).

## Decisions

| Snapshot | Action |
|---|---|
| `agent_processing` or `batch_running`, or `finalVideoStatus` is `generating` | Keep polling every ~60 s |
| `finalVideoUrl` set and nothing running | Done: deliver it (or show it to the user first if they asked to sign off) |
| `failures[]` not empty | Classify each failure below; send ONE targeted fix message |
| New `messages[]` from the agent (`role: "assistant"`) | Usually the agent is asking something: answer with `send_message` in the same `chatSessionId`, then poll with the new `cursor` |
| `idle`, no video, no question | The step finished and the agent waits for your next instruction: send the next step, or stop and report |
| `agent_processing` for a long time with no progress, and `videoType`, `targetDuration` or `vibe` unset | The agent is waiting on a setup card the skill cannot answer (it waits up to 1 hour). Tell the user to answer it in the editor |

`failures[]` survive the end of a run: once the session clears, they are read from the chat's last batch.

## Classifying a failure

`op` is the step that failed (e.g. `generate_motion` = scene video, `generate_scene_images`,
`generate_character_images`, `generate_element_images`, `generate_final_video`, `generate_music`,
`screenplay_creation`). `scene` names the target when there is one. Read `error` and decide:

| `error` says | Action | Counts toward the retry cap |
|---|---|---|
| "A screenplay change is still running on this story" or "Another chat on this story is working" | Wait, then send the same request again. Do not reword | No |
| "Not enough credits" | Stop and tell the user (nothing was charged for it) | No |
| The prompt, image or video was blocked, flagged, not allowed, or a copyright or content issue | Stop and tell the user which scene was blocked and why | No |
| Timeout, provider or server error, anything else | Retry that scene only | Yes |

## Targeted, never everything

Every fix names the exact scene(s) from `failures[]`, so only those are regenerated and the final
video is re-assembled. Never ask for a full regeneration to fix one scene. Each regeneration costs
credits: see [cost-model-and-caps.md](./cost-model-and-caps.md).

## Chats and busy errors

Each chat runs one agent turn at a time. `send_message` to a busy chat returns a `Busy:` error: wait
and retry. Without `chatSessionId`, a message goes to the story's main chat, or to another idle chat
while the main one is busy; that other chat does not see earlier messages, so restate the context.
