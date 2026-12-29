# From still to clip

Use this when an image will be animated. `image-director` makes the frame; `shot-director` makes the move.

## Before generating the still

1. **Plan the move first** with `shot-director`: one main move, with a start and an end frame.
2. **Generate the start of the move,** not its climax. A push in begins wide; a reveal begins with the key information hidden.
3. **Match the clip's aspect ratio.** Don't crop later.
4. **Leave room for the move:**

| Planned move | The still needs |
|---|---|
| Static | something that can move inside the frame: steam, cloth, rain |
| Push in | detail at the target, near layers at the edges |
| Pull out | a plausible place beyond the frame, described in the video prompt |
| Pan / tilt | continuing environment on the side it moves toward |
| Truck / orbit | clear foreground, subject and background; the subject away from walls |
| Rack focus | two subjects at clearly different depths |
| Dolly zoom | centred subject, deep corridor or row of repeating shapes |

5. **Freeze a pose that can continue.** Mid-stride beats an awkward peak. Feet, hands and held objects should be readable.
6. **Avoid fragile detail:** small text, dense patterns, tangled hands, thin wires and crowds of faces tend to shimmer or warp.
7. **Make it work as a poster.** It may become frame 0.

## Check the still before paying for a clip

Errors in a still usually survive or grow in motion. Fix hands, face, text, scale and light in the image first.

## Writing the video prompt

The image already holds the look. Spend the words on change:

> [subject's action], [one camera move: direction, speed, start → end], [secondary motion: wind, steam, light], [what stays fixed].

Repeat only the identity details that must not drift. If the prompt describes a different scene from the image, the two will fight.

## Handoff

| Still | Approved file | Subject action | Move | Start → end | Must hold | Duration | Aspect |
|---|---|---|---|---|---|---|---|

Across a sequence, keep screen direction, light direction and the lock sheet from `series-and-consistency.md`.
