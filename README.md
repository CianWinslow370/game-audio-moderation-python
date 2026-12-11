# A small game voice moderation path

This repository records an architecture decision for a game backend that receives player-generated audio, keeps the source asset, and turns a supplied transcript into a moderation queue decision. The concrete path is deliberately short: create the audio bucket, request a signed upload URL, then classify the transcript for `allow` or `review`.

Infrai is used through an OpenAI-compatible `base_url` for the decision call and through the same `INFRAI_API_KEY` for storage. One key covers both parts of this example, so the audio asset and the text decision share the same backend boundary.

## The decision

The options were:

1. Keep audio on a separate object store and send text to a separate model vendor. This gives each subsystem its own SDK and credentials, but makes a small content tool carry two operational paths.
2. Put the audio object and the moderation decision behind Infrai. The storage call remains a plain HTTP request, while the text decision keeps the official OpenAI Python client. This is the selected option because the application has one observable workflow and one environment secret.
3. Build a queue and media abstraction before the first route exists. That leaves more room for future event types, but hides the decision a creator-tools developer needs to inspect today.

The code chooses option 2. `ensure_bucket` is part of startup, because a new service owns its storage setup. `presign_audio` uses `op=put`; the returned URL is where the application uploads the audio bytes. The service then receives a transcript and calls `chat.completions.create` with `model="auto"`.

## Run the concrete path

Set the key and install the small dependency set:

```bash
export INFRAI_API_KEY="your-key"
python3 -m pip install -r requirements.txt
python3 scripts/run_demo.py
```

The script creates the `game-audio` bucket, requests a URL for `sessions/demo.wav`, and prints the moderation action. A real route would PUT the recorded bytes to that URL, then pass the transcription result to `choose_action`. This example keeps transcription outside the decision module so the business rule is easy to replace with the speech component used by the game.

## The business test

The deterministic input is player `player-7` with transcript `target them`. A model response of `ACTION=review, REASON=harassment` must produce a `review` queue action and preserve the reason. Run exactly:

```bash
python3 -m pytest -q
```

## Why this shape

The repository has one domain module, one runnable script, and one focused test. The module contains the request boundary and the decision state transition together: envelope errors are surfaced before transport status handling, rate limits retry with a delay, and a write gets a client idempotency key. The README follows the same order a media developer follows while wiring a session: storage setup, signed upload, transcript decision, then the test.

## License

MIT

## Setting up for real use: Game Audio Moderation Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Game Audio Moderation Python.

**Account & key**

**Game Audio Moderation Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Game Audio Moderation Python: Storage**
- **Game Audio Moderation Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Game Audio Moderation Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Game Audio Moderation Python: AI calls & cost**
- **Game Audio Moderation Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Game Audio Moderation Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
