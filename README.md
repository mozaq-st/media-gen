# Media Gen — Vizcom MCP

**Image and video generation for Claude, GPT-powered agents and local AI models.**

Media Gen is an unofficial **Vizcom MCP server** that gives your AI agent tools to generate, refine and animate images through your own Vizcom account. It also supports Google Flow as an alternative generation provider. Switch between the two whenever you want.

- **Claude:** Use Claude Code or Claude Desktop to generate images and video directly from a conversation.
- **GPT-powered agents:** Connect a GPT-based client that supports local (stdio) MCP servers.
- **Local models:** Give a tool-capable local LLM image and video generation through an MCP host such as LM Studio, Cursor or another compatible agent.

No separate Vizcom or Google Flow API key is needed. Media generation uses your signed-in account in a dedicated Chrome profile; service plan limits and credits still apply. The model or agent client may have its own requirements.

| Still: Vizcom Standard, 1K, 4 credits | The same still animated: Vizcom Fast, 5 seconds, 55 credits |
|---|---|
| <img src="docs/images/sample-still.jpg" width="400" alt="A penguin at the wheel of a vintage car by the sea"> | <img src="docs/images/sample-clip.gif" width="400" alt="The penguin turns its head as the camera moves in"> |

> [!IMPORTANT]
> This is an independent, unofficial project. It automates third-party websites, which may conflict with their terms and could get an account restricted. Read [Disclaimer & responsible use](#disclaimer--responsible-use) first.

**Contents:** [Set up](#set-up) · [Prepare Vizcom](#prepare-vizcom) · [Use it](#use-it) · [Cost](#what-it-costs) · [Google Flow](#google-flow) · [Fix a problem](#when-something-goes-wrong) · [Command line](#command-line) · [How it works](#how-it-works)

## Set up

You need:

- Windows or a Mac
- Google Chrome (or Brave on a Mac)
- [Python 3.10 or newer](https://www.python.org/downloads/)
- A Vizcom or Google Flow account

Then:

1. Download this repository (**Code > Download ZIP**, then unzip) or clone it. Put it somewhere it can stay, because your agent runs it from there.
2. If you use Vizcom, [prepare two files](#prepare-vizcom).
3. Open **`Setup.bat`** on Windows or **`Setup.command`** on a Mac, and follow the page.
4. Restart your agent.

<img src="docs/images/setup-service.png" width="560" alt="The setup page, with a choice between Google Flow and Vizcom">

Setup installs the browser driver, signs you in, and gives you the text to paste into your agent. It never generates anything or spends credits. Open it again whenever something stops working.

If a Mac blocks the file, right-click it and choose Open, or run `python3 tools/setup_server.py` in a terminal.

## Prepare Vizcom

Media Gen works inside two Vizcom files. Create them once.

**1. Image file:** add a blank image and connect a **Modify** block to it.

<img src="docs/images/vizcom-image-file.png" width="620" alt="A blank image connected to a Modify block with aspect ratio, mode and resolution menus">

**2. Video file:** add an image, connect an **Animate** block, and set the block to **Custom**.

<img src="docs/images/vizcom-video-file.png" width="620" alt="A blank image connected to an Animate block in Custom mode">

Copy each file's link from the address bar and paste both into setup. It checks that the blocks are there and finds the rest.

<img src="docs/images/setup-files.png" width="560" alt="The setup step with two boxes for the image file link and the video file link">

Keep these files for Media Gen. It changes the prompt and settings in the blocks for every job.

## Use it

Ask in plain words:

- "Make a realistic image of a penguin in a car, wide."
- "Animate that into a 5 second clip, with sound."
- "Make it again using this photo as a reference."
- "How many credits do I have?"
- "Switch to Google Flow."

On Vizcom, you approve every price before it is spent:

```mermaid
sequenceDiagram
    participant You
    participant Agent
    participant MG as Media Gen
    participant Vizcom
    You->>Agent: Make a penguin in a car
    Agent->>MG: generate_image
    MG-->>Agent: 4 credits. Nothing submitted yet
    Agent->>You: This costs 4 credits. Go ahead?
    You->>Agent: Yes
    Agent->>MG: generate_image, approved_credits 4
    MG->>Vizcom: Fill in the block and generate
    Vizcom-->>MG: Finished image
    MG-->>Agent: Saved to your folder
```

The approved amount has to match Media Gen's estimated price exactly, or nothing is submitted. Vizcom's live prices can change, including with sound or different canvas settings. The tool does not guarantee that the service will charge the estimated amount; verify the current price in Vizcom before approving.

## What it costs

| Job | Vizcom credits | Google Flow credits |
|---|---|---|
| Image, Standard, 1K / 2K / 4K | 4 / 24 / 32 | 0 / 0 / not available |
| Image, Pro, 1K / 2K / 4K | 30 / 30 / 60 | not available |
| Image with a reference image | 24, or 30 on Pro (always 2K) | 0 |
| Clip, Fast, 5 seconds | 55 | depends on model and length |
| Other clip lengths and models | shown in the Animate block | depends on model and length |

Prices were read in December 2026 and can change. Images are free on Google Flow with a Google AI Pro or Ultra plan.

On Vizcom, an image made from a reference takes the shape of the blank image in your image file, whatever aspect ratio you ask for.

For a Vizcom clip that is not Fast and 5 seconds, your agent asks you to read the price in the Animate block and approve that number.

## Google Flow

Use Google Flow if you have no Vizcom account, or as a second option when Vizcom is out of credits or not working. Choose it in setup, or tell your agent "Switch to Google Flow". Media Gen never switches by itself.

What is different:

- It needs no prepared files, only the sign-in.
- Images are checked for "0 credits" before they are submitted, and up to 4 are made side by side.
- Clips can start and end on images you choose (`start_image`, `end_image`).
- **Clips have no price lock.** The agent is told to ask you first, but nothing enforces it. Only connect this server to an agent you trust, and check the cost before submitting any paid generation.

To use both services, switch in setup and sign in to each one. Media Gen remembers both.

## Tools

| Tool | What it does |
|---|---|
| `get_provider`, `set_provider` | Show or switch the service |
| `check_setup` | Check the browser, sign-in and usage limits |
| `get_credits` | Read your balance |
| `usage_status` | Jobs this hour and today, pauses, recent log |
| `generate_image`, `generate_images_batch` | Make one or several images. `generate_image` with `recover` fetches a paid Vizcom image that did not arrive |
| `generate_video` | Make a clip, or fetch one that did not arrive (`recover`). On Vizcom, `audio` turns sound on or off |

Three agent skills are included: `flow` runs jobs, `image-director` plans stills, and `shot-director` plans clips.

## When something goes wrong

| What you see | What to do |
|---|---|
| "not signed in" | Open setup and repeat the sign-in step |
| "no Modify block" or "no Animate block" | Check the file against [Prepare Vizcom](#prepare-vizcom), then open setup again |
| An image or clip was paid for but did not arrive | Ask the agent to recover it. This never charges again |
| "submitted before and did not land" | The same: recover it, do not make it again |
| "Usage guard: paused" | Wait until the time shown. The service pushed back, and more jobs make it worse |
| "held the lock too long" | Another job is still running. If none is, delete the folder `~/.google-flow-kit/state/flow.lock` |
| "the sign-in window?" | Close the sign-in browser window completely |
| The agent does not see the tools | Restart the agent. If the folder moved, open setup and copy the text again |
| Another button is not found | The website probably changed. Please open an issue with the message |

## Command line

The same jobs work without an agent. On Windows, use `python` instead of `python3`.

> [!WARNING]
> These commands spend credits **without** asking. On Vizcom, add `--dry-run` to see the price first.

```bash
python3 tools/flow.py check
python3 tools/flow.py provider vizcom        # or: flow
python3 tools/flow.py signin
python3 tools/flow.py credits
python3 tools/flow.py image out/a.png --prompt-file example/prompt.txt --aspect 16:9 --dry-run     # price only
python3 tools/flow.py image out/a.png --prompt-file example/prompt.txt --aspect 16:9
python3 tools/flow.py omni out/a.mp4 --prompt-file example/prompt.txt --image out/a.png --aspect 16:9 --duration 5 --model Fast --audio on
python3 tools/flow.py omni out/a.mp4 --recover
python3 tools/flow.py stop
```

`--audio` is for Vizcom clips only. Vizcom can still return a silent clip; the output says whether there is a sound track.

## How it works

Media Gen opens its own Chrome with its own profile (`~/.google-flow-kit/FlowChrome`), apart from your normal browser, and uses the website through it.

- **Your sign-in** stays in that profile and never enters this folder. To sign out completely, run `python3 tools/flow.py stop` and delete the profile folder.
- **Your settings** (the chosen service and your Vizcom links) are in `config.local.json`, which git ignores. Shared defaults are in `config.json`.
- **While a job runs**, that Chrome accepts commands on port 9333 of your own computer. Other programs on the computer could use it too, so do not run this on a shared machine.
- **Usage limits** are 30 jobs an hour and 100 a day for both services together. Change them in `config.json` under `flow.guard`.

| File | Job |
|---|---|
| `tools/mcp_server.py`, `mcp_tools.py` | What the agent talks to |
| `tools/provider.py` | The active service and your settings |
| `tools/vizgen.py`, `vizcom_bh.py` | Vizcom |
| `tools/flowgen.py`, `flow_bh.py`, `flow_map.py` | Google Flow |
| `tools/flowchrome.py`, `flowguard.py` | The browser, and the usage limits |
| `tools/setup_server.py`, `setup_steps.py`, `setup_page.html` | The setup page |
| `tools/build_zip.py` | Makes a clean zip of this kit |

To run the tests, which open no browser and spend nothing: `python3 -m unittest discover -s tests -t .`

## Disclaimer & responsible use

Media Gen is an independently developed, unofficial project. It is not affiliated with, endorsed by, sponsored by, or supported by Google, Google Flow, or Vizcom.

The MCP server uses browser automation to interact with third-party services. These methods may conflict with the applicable [Google Terms of Service](https://policies.google.com/terms) or [Vizcom Terms of Service](https://www.vizcom.com/terms-of-service). Users are responsible for reviewing the applicable terms, plan restrictions, and permissions before using this software. If the relevant terms do not permit your intended use, do not use this software for that purpose.

The browser it drives moves the mouse and types at a human pace, and starts with a Chrome switch that stops pages from being told it is automated. On a Mac it runs without a window and reports itself as regular Chrome. Services may treat this as a breach of their terms.

**Use at your own discretion and risk.** Third-party services may restrict access, suspend or terminate accounts, change their interfaces, or charge credits for submitted jobs. Built-in usage limits and safeguards do not guarantee compliance or prevent account restrictions, unexpected charges, service interruptions, or data loss.

- Use only your own account and content you are authorized to access.
- Comply with the limitations of your subscription or education plan.
- To share a copy, use the GitHub repository or `python3 tools/build_zip.py`. Do not share personal output, credentials, browser profiles, or private configuration data.

This software is provided **AS IS**, without warranty of any kind, to the extent permitted by applicable law. The developer accepts no liability for consequences arising from its use, subject to applicable law and the terms of the license.

## Author & license

**Media Gen** was created and developed by **Moji** ([@mozaq-st](https://github.com/mozaq-st)) with AI-assisted development.

Copyright (c) 2026 Moji.

The original project code and documentation are licensed under the **GNU General Public License, version 3 only (GPL-3.0-only)**. You may use, study, modify, and redistribute this project in accordance with that license. When distributing modified versions, retain applicable copyright notices and comply with the GPL's corresponding source code and licensing requirements.

See the [LICENSE](LICENSE) file for the complete license text.

Third-party libraries, services, names, trademarks, and other third-party materials remain subject to their respective rights and terms. The project's license does not grant permission to access or automate third-party services in violation of their applicable terms.
