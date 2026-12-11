# Workflows

Step-by-step recipes for each job. In prose, `tool {"field"}` is shorthand for
`python3 $A call tool --args '{"field": ...}'`. `A` is `{baseDir}/scripts/animeblip.py`. Field names and limits
come from the live tool descriptions (`python3 $A tools NAME`); when this page and a description
disagree, the description wins.

Every job that spends credits follows the rule in [cost-model-and-caps.md](./cost-model-and-caps.md):
estimate, tell the user, wait for a yes.

## Story video

```bash
python3 $A call get_guide --args '{"topic":"story-video"}'
python3 $A call list_art_styles --args '{"search":"90s anime"}'          # pick the quoted id
python3 $A call create_story --args '{
  "title": "The Last Train", "idea": "A courier must deliver one letter before midnight",
  "artStyleId": "<id>", "aspectRatio": "9:16", "languageCode": "en",
  "videoType": "micro_drama", "targetDuration": "<1m", "vibe": "tense, slow-burn"}'
python3 $A call get_project_state --args '{"storyId":"<storyId>"}'      # prices + balance → estimate → yes
python3 $A call send_message --args '{"storyId":"<storyId>","message":"<brief>. Produce the complete final video end-to-end, do not stop for input."}'
python3 $A call query_session --args '{"storyId":"<storyId>","chatSessionId":"<chatSessionId>","afterSeq":0}'
```

- `videoType`: `story`, `micro_drama`, `drama_ad`, `story_ad`, `product_ad`, `ugc`, `ad_multiplier`,
  `hype_trailer`, `manga_adaptation`, `game_trailer`, `music_video`. The `create_story` description
  says what each one means.
- `targetDuration`: `<15s`, `<30s`, `<1m`, `1-3m`, `>3m`. An N-second video gets the smallest value
  above N (a 30 s ad → `<1m`). `<15s` and `<30s` are a single scene: use them only when N fits in one
  scene of the max scene length `get_project_state` shows.
- `vibe`: emotion and pacing words, e.g. "heartwarming, gentle".
- `languageCode` is the spoken language; `uiLocale` is the language of generated written text such as the screenplay.
- A brief can be a concept or a full scene-by-scene script. Each scene is one generated clip and can
  hold several cuts. Do not put music in a scene: background music is added for the whole video.

## Ad or UGC video from a preset

```bash
python3 $A call list_presets --args '{"family":"ugc"}'                  # or product_ad, drama_ad, story_ad, anime_story, micro_drama
python3 $A call list_presets --args '{"presetId":"<presetId>"}'          # reference video, hook, instructions
python3 $A call create_story --args '{"presetId":"<presetId>","brandId":"<brandId>",
  "targetDuration":"<1m","vibe":"playful, upbeat",
  "elements":[{"name":"Glow Serum","type":"prop","imageAssetId":"<product image assetId>"}]}'
```

The story takes the preset's art style, aspect ratio and video type, and never copies the preset's
story, characters or lines. It does not take a `targetDuration` or `vibe` from the preset: the agent
skips those setup questions only when the preset's reference video has been analysed, which no tool
shows, so always pass both. Presets of family `content_factory` are videos made in code
(guide `content-factory`) and are refused by `create_story`. Then continue with
`get_project_state` → estimate → yes → `send_message` → poll.

## Remake the user's own video

```bash
python3 $A upload ./their_ad.mp4                                         # → assetId (video)
python3 $A call create_story --args '{"referenceAssetId":"<assetId>","videoType":"ad_multiplier"}'
```

Leave `artStyleId` out: the agent analyses the video in its first turn and builds the look from its
frames. `ad_multiplier` keeps the same shots, timing and length and changes only what the user asks
(person, place, product, outfit, market or language). Without it the story follows the video's
settings but tells a new story. Not together with `presetId`.

## Video for a brand

- No brand yet: `get_guide {"topic":"brand-setup"}` and follow it (it uses guide `research`). Brand
  tools are free: you do the research, Animeblip makes no model call.
- Existing brand: `list_brands` → `get_brand {"brandId"}` (brand, products, image assets).
- Pass `brandId` to `create_story`; the production agent follows the brand.
- A product's image (from `get_brand` assets) goes in as an element of `type: "prop"`.

## Next episode of a series

```bash
python3 $A call list_projects                                            # series → episodes → latest storyId
python3 $A call create_episode --args '{"fromStoryId":"<latest storyId>","vibe":"darker, faster"}'
```

The episode reuses the series' characters and elements and copies art style, aspect ratio, genre,
tone, target duration and vibe forward (`targetDuration` and `vibe` can be overridden). `videoType`
is set once for the series. Never use `create_story` for a follow-up episode: it starts a new series.
`get_project_state` lists the series' episodes.

## Use the user's files

| File | How |
|---|---|
| Local image or video | `python3 $A upload PATH [--story S] [--brand B]` → assetId |
| Video at a public link | `python3 $A call upload_video --args '{"videoUrl":"https://...","storyId":"..."}'` |
| Image as base64 | `call upload_image --args-file args.json` with `imageBase64` |
| Several images for a custom art style | `call create_art_style --args-file args.json` with `name` and `imagesBase64` |

Building an args file with base64 images:

```bash
python3 -c 'import base64,json,sys; print(json.dumps({"name": sys.argv[1], "imagesBase64": [base64.b64encode(open(p,"rb").read()).decode() for p in sys.argv[2:]]}))' "My look" a.png b.png > args.json
```

Then:

- New story: `create_story` with `characters: [{"name", "imageAssetIds": [...]}]` (first image = display)
  and `elements: [{"name", "type": "location"|"prop", "imageAssetId"}]`. Names must be unique.
- Existing story, image: `send_message` with `attachmentAssetIds` and say what to do ("make this
  Yuki's image exactly as-is", "make a character named Chai from this", "use it as scene 3's image").
- Existing story, video: name the assetId in the message ("use video <assetId> as scene 3's video exactly as-is").
- Brand library: `update_asset {"assetId", "brandId", "productId"}` moves a library or brand asset into a brand (or out, with `brandId: null`) and can link an image to a product.

## Review and fix

Per-step mode (risky brief, or the user wants to approve as you go):

1. `send_message`: "Write the screenplay only, then stop." (with `videoType`, `targetDuration`, `vibe` already set).
2. Poll until `idle`, read new `messages`.
3. `get_project_state`: read each scene's visual description and the characters' and elements'
   descriptions and images. Critique.
4. Send edits, or the next step ("Looks good. Now generate the character and element images, then stop.").
5. Repeat through scene images (only for `start-frame` / `storyboard-grid`), scene videos and the final cut.

Manual review: same loop, but show the user what `get_project_state` returned after each step and wait.

Fixes name the scene and say what to change, e.g. "Scene 4's video shows the wrong jacket. Regenerate
only scene 4's video with the red jacket, then re-assemble the final video."

## Deliver

- `query_session` gives the final video URL once it exists; `list_assets {"storyId","mediaType":"video"}` lists final videos with download URLs.
- Give the user the final video URL and the editor link from the tool output.

## Speech audio for code-made videos

`list_voices` → pick a voice → `generate_audio {"text","voiceId","storyId"?}` (costs credits; ask first)
→ `list_assets {"mediaType":"audio"}` for the url, duration and word timings. Guide `content-factory`
covers videos made in code.
