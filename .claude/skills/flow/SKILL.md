---
name: "flow"
description: "Make images and short video clips with the user's own signed-in Google Flow or Vizcom account. Use when the user asks to generate or animate an image, make a clip, check credits, switch service, or recover a clip."
---

# Media Gen skill

## Before generating
1. Check `python3 tools/flow.py check` (or call `check_setup`) if this is the first Flow job of the session.
2. If not signed in yet, walk the user through `SETUP.md` (`python3 tools/flow.py signin`).
3. Keep prompts concrete, clear, and free of Google Flow policy triggers (avoid wording like "TV broadcast / news studio" which triggers reputational-risk refusals; use "studio desk" or "podcast room" instead).

## Generating `$0` stills (Nano Banana 3)
- **Single still**:
  ```bash
  python3 tools/flow.py image out/still.png --prompt-file prompt.txt --model "Nano Banana 3" --aspect 9:16 --resolution 1K
  ```
  Attach reference images with repeatable `--image ref1.png --image ref2.png`.
  Use `--resolution 2K` when higher detail is needed (Flow 2K upscale, ~16s extra, still 0 credits).
- **2 to 4 stills at once (faster)**:
  Write a batch JSON (`{"parallel": 4, "jobs": [...]}`) and run:
  ```bash
  python3 tools/flow.py images jobs/batch.json
  ```
  All references upload once (content-hashed), up to 4 stills generate side by side, and each tile is matched deterministically before downloading.

## Generating Omni Flash video clips (paid Flow credits)
1. **Quote first and wait for `go`**: tell the user the model, clip count, duration, aspect ratio, and approximate Flow credit cost before running.
2. Run:
   ```bash
   python3 tools/flow.py omni out/clip.mp4 --prompt-file prompt.txt --image start.png [--end-image end.png] --duration 8 --aspect 9:16
   ```
   For Ingredients mode (multi-reference characters/products instead of start frame), add `--ingredients` and pass repeatable `--image` flags.
3. Flow downloads the native **1080p** upscale when available (falls back to 720p).
4. **If a download fails after submit**: do NOT re-submit. Run `--recover` to pull the exact generated tile for free:
   ```bash
   python3 tools/flow.py omni out/clip.mp4 --recover
   ```

## Vizcom backend: everything is paid
Check the active service first (`get_provider`, or `python3 tools/flow.py provider`). With the Vizcom backend the same `image`, `images`, `omni` and `credits` commands (and MCP tools) run on Vizcom, and no job is free.
1. **Confirm every job first**, stills included: state the model/mode, count, size or duration, aspect and the Vizcom credit cost, and wait for `go`. `--dry-run` prints the cost without submitting.
   - Stills: Standard 1K/2K/4K = 4/24/32, Pro = 30/30/60, with `--image` references = 24 (Pro 30).
   - Clips: Fast 5 s = 55. Any other model or duration (5-15 s) has no recorded price: ask the user to read it in the Animate block and pass `--cost N` (MCP: `approved_credits`).
2. Clip: `python3 tools/flow.py omni out/c.mp4 --prompt-file p.txt --image ref.png --aspect 9:16 --model Fast --duration 5 --audio on`. References only, no end frame. Ask the user for the model, duration and sound (`--audio on|off`, MCP: `audio`) if they have not said; the output says whether the clip really has a sound track.
3. A job that stops after submitting leaves `<out>.task`: run the same command with `--recover` (free). Never resubmit.
4. Balance: `python3 tools/flow.py credits`. Sign-in: `python3 tools/flow.py signin`.

## Guardrails & pacing
- Human-like curved mouse paths, chunked typing, randomized gaps (`8s + 0-6s`), and 12-job breathers (`18-45s`) are enabled by default in `config.json`.
- If Flow flags `"unusual activity"`, `flowguard.py` pauses automatically (`30m` first flag, `12h` second flag in 24h). Do not bypass it; tell the user when the pause ends.
- If headless mode ever triggers repeated flags, test a visible window once with `ADSTUDIO_FLOW_HEADLESS=0 python3 tools/flow.py ...`.
