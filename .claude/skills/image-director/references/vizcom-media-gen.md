# Vizcom through the media-gen MCP

Every still and clip on Vizcom costs credits. This file holds no prices: the user chooses the settings and the tool gives the current cost.

## Ask first

Before generating, ask for any setting the user hasn't already given. Ask in **one message**, as short choices, and don't pick silently. Settings stay the same for the rest of the set unless the user changes them.

**Still**

| Ask | Choices |
|---|---|
| Model | Standard or Pro |
| Resolution | 1K, 2K or 4K. Skip when references are attached: those are always made at 2K |
| Aspect | 9:16, 16:9, 1:1, 4:3, 3:4. Skip when references are attached: the result has the shape of the blank image in the Vizcom file |
| How many | one, or several different ideas |

**Clip**

| Ask | Choices |
|---|---|
| Model | Fast or Pro |
| Duration | 5 to 15 seconds |
| Audio | yes or no; if yes, what we hear |
| Aspect | 9:16, 16:9, 1:1; match the still |

You may recommend an option in a few words, but the choice is the user's.

## Then quote and generate

1. Call `get_provider` once per session. If it isn't Vizcom, say so; don't switch unless asked. If setup looks incomplete, call `check_setup`.
2. Get the price by calling the tool with the chosen settings and **without** `approved_credits`. It submits nothing and returns the cost. For a clip setting it can't price, ask the user to read the cost in Vizcom's Animate block.
3. Show the prompt, the settings and the cost together, and wait for a clear yes. A yes covers that job only, not retries or extra variations.
4. Call again with the same settings and `approved_credits` set to the agreed amount (the total, for a batch).
5. Open the result and review it before proposing the next job.

**If a job fails after submitting,** call the same tool with the same `out_path` and `recover: true`. It never charges again. Never resubmit, and never delete a `.task` file. A batch stops at its first failure and has no recover option. Recover the one that has a `.task` file with `generate_image`; the stills after it were never submitted, so quote those again.

If the guard pauses generation, report the reason and the wait. Don't work around it.

## Audio

Pass the user's answer as `audio: true` or `audio: false` on `generate_video`. Left out, the Animate block keeps whatever it was last set to, so always pass it. If the tool has no `audio` input, the media-gen kit is an older version: say so.

- **When sound is on,** describe it in the prompt: the source, how close it is, and what is quiet. "Fire crackling close by, faint wind outside, no music, no speech."
- **When it is off,** leave sound out of the prompt.
- **Sound isn't guaranteed.** Vizcom can return a silent clip with sound on. The result says `sound track: yes` or `no`; report it. Don't pay for another try unless the user asks; offer to add sound in an editor.
- It isn't known whether sound changes the price. Say so with the quote.

## Tools

| Need | Tool | Notes |
|---|---|---|
| One still | `generate_image` | `images` takes references |
| Several stills | `generate_images_batch` | run one after another |
| Clip | `generate_video` | see below |
| Balance | `get_credits` | |

Pass `model`, `aspect` and `resolution` or `duration` explicitly every time, or the defaults apply. Set `workdir` or use full paths, or files land in the server's folder. Use a new `out_path` for each version so nothing approved is overwritten.

## Spending well

- Explore ideas without references first; add references when identity or layout must hold.
- Fix the prompt in words before paying for another round.
- A new generation at higher resolution is a new image, not an upscale of the draft. To stay close to a draft, attach it as a reference.
- Approve the still before animating it.

## Clips on Vizcom

- `start_image` acts as a **reference image**. Don't promise that frame 0 will match it exactly; check the result.
- **There is no end frame** (`end_image` is Google Flow only). Describe the final framing in the prompt.
- Clips can't be 4:3 or 3:4, so make stills that will move in 9:16, 16:9 or 1:1.
- Write the prompt with `shot-director`. One main move suits a short clip; a longer one may hold two, joined by a trigger.
