# Media Gen: instructions for the AI agent

This folder makes images and clips with the user's own signed-in Google Flow or Vizcom account, as an MCP server and a CLI.
Read `.claude/skills/flow/SKILL.md` before running generations.

**New user, or they type "set me up":** read `SETUP.md` and walk them through it one step at a time.
`README.md` is the user's own reference.

## Standing rules

1. **Every Vizcom job is paid, stills included. Google Flow stills are `$0` (0 Flow credits)**: on Flow, Nano Banana 3 / 2.1 / 2 Lite stills cost 0 credits on Google AI Pro/Ultra. The driver verifies `0 credits` in the UI before submitting and aborts if a sticky setting would charge credits.
2. **Always confirm before paid video clips**: Omni Flash video clips spend Flow plan credits (4/6/8/10s = 7/10/12/15 credits on 1.1 Flash, or 3 credits/s on 1.2 Flash). Always state the model, count, duration, aspect ratio, and credit cost and wait for the user's `go` before running `omni` or `generate_video`.
3. **Never double-charge a clip**: if an Omni job fails after submission, a `<out>.task` file stays on disk. Run with `--recover` (`recover=true`) to download the finished clip for free — never delete `.task` blindly or submit a duplicate.
4. **Respect the anti-flag guard**: if `tools/flowguard.py` pauses Flow after a flag or usage limit, report the reason and wait time to the user. Never disable the guard or run `resume` unless the user explicitly asks.
5. **Never ask for passwords or cookies**: sign-in happens locally in the user's own browser window via `python3 tools/flow.py signin` (it opens the active service).

## Choosing the service

The user picks Google Flow or Vizcom: setup, MCP `set_provider`, or `python3 tools/flow.py provider flow|vizcom`. The choice and the Vizcom file links are kept in `config.local.json`, which git ignores: never move them to `config.json`. Switch only when they ask. MCP server: `media-gen`. On Vizcom an MCP job runs only with `approved_credits` set to the price the user agreed to; without it the tool returns the price and submits nothing.

## Vizcom backend

The same `image` / `images` / `omni` / `credits` commands then run on Vizcom through `tools/vizgen.py`, and **every job costs Vizcom credits**: stills Standard 1K = 4, with a reference image = 24 (Pro 30); a clip Fast 5 s = 55 (other model/duration pairs need `--cost N` read from the Animate block). Rules 2 and 3 apply to Vizcom clips and stills alike: state the cost, wait for `go`, and use `--recover` when a `.task` file is left. A clip is found through the file's data after a reload, so a run that stops early is finished with `--recover`.

## Quick tool map

| Task | Command (or MCP tool) |
|---|---|
| Check setup & session | `python3 tools/flow.py check` / `check_setup` |
| One-time sign-in | `python3 tools/flow.py signin` |
| Check Flow + backup AI credits | `python3 tools/flow.py credits` / `get_credits` |
| Generate 1 `$0` still | `python3 tools/flow.py image out/a.png --prompt-file p.txt` / `generate_image` |
| Generate up to 4 `$0` stills in parallel | `python3 tools/flow.py images batch.json` / `generate_images_batch` |
| Generate Omni video clip (paid credits) | `python3 tools/flow.py omni out/c.mp4 --prompt-file p.txt --image start.png` / `generate_video` |
| Recover unfinished clip (free) | `python3 tools/flow.py omni out/c.mp4 --recover` |
| Check guard / recent log | `python3 tools/flow.py guard status` / `usage_status` |
| Stop background browser | `python3 tools/flow.py stop` |

## Changing the code

Run `python3 -m unittest discover -s tests -t .` after every change. The tests open no browser and spend nothing. A shipped file must also be listed in `tools/build_zip.py`.
