# Generating clips on Vizcom with the media-gen MCP

Every clip costs credits. The user chooses the settings and the current price comes from the tool or from Vizcom, never from memory.

## Ask first

Ask for whatever the user hasn't already given, in **one message**, as short choices. Don't pick silently. Keep the answers for the rest of the sequence unless the user changes them.

| Ask | Choices |
|---|---|
| Model | Fast or Pro |
| Duration | 5 to 15 seconds |
| Audio | yes or no; if yes, what we hear |
| Aspect | 9:16, 16:9, 1:1; match the still |

Ask before writing the final prompt: duration decides how much can happen in the shot.

## Then quote and generate

1. Call `generate_video` with the chosen settings and **without** `approved_credits`. It submits nothing and returns the cost. If it can't price that setting, ask the user to read the cost in Vizcom's Animate block.
2. Show the prompt, the settings and the cost together, and wait for a clear yes. It covers that clip only.
3. Call again with the same settings and `approved_credits` set to the agreed amount.
4. Check the clip against `review.md` before proposing the next.

If a clip fails after submitting, call again with the same `out_path` and `recover: true`. It never charges again. Never resubmit, and never delete a `.task` file.

## Limits

- **Audio:** always pass the user's answer as `audio: true` or `audio: false`; left out, the block keeps its last setting. With sound on, describe the sounds in the prompt. Vizcom can still return a silent clip: the result says `sound track: yes` or `no`, so report it, and offer to add sound in an editor instead of paying again unasked. It isn't known whether sound changes the price; say so with the quote. If the tool has no `audio` input, the media-gen kit is an older version.
- **Start image:** it is a reference, so frame 0 may not match it exactly.
- **End frame:** not available. Describe the final framing in the prompt.

For the still itself, use `image-director` if it is installed.
