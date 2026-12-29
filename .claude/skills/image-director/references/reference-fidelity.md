# Copying and keeping a reference intact

First decide what "copy" means. The wording is different for each.

| Goal | Keep | Change |
|---|---|---|
| **Preserve and edit** | everything | one named thing |
| **Same subject, new scene** | identity or product | place, light, pose |
| **Same look, new subject** | light, palette, lens, medium | subject and content |
| **Same composition, new content** | layout, camera, proportions | objects, style |
| **Faithful recreation** | as much as possible | quality or medium only |

## Rules for keeping it intact

1. **Start with the change, then the lock.** "Change only the wall colour to sage green. Keep everything else exactly as in the image."
2. **Name what must survive.** "Keep it the same" is weak. List the four to eight things that would ruin it: face shape, label, window positions, crop.
3. **Don't re-describe what you want kept,** beyond naming it. A loose new description invites a redesign. If a detail must be described, describe it exactly.
4. **One change per edit.** Three changes multiply the drift.
5. **Give the change a boundary:** "the change ends at the skirting board".
6. **Match the scene:** same light direction, perspective, focus, grain and shadow softness.
7. **Keep the same aspect ratio.** A different one forces reframing. If it must change, say what fills the new area.
8. **Use the best original:** sharp, evenly lit, uncropped. Never a screenshot of a previous result.
9. **Always edit from the approved original,** not from a chain of edits.
10. **Compare side by side** after every round, against the lock list.

**Be honest about the limit.** The model redraws the whole image, so "exact" means very close, not pixel-identical. Where a logo, label, small text, a drawing's dimensions or a face must be exact, generate the surroundings and place the original on top in an editor.

## Lock lists

- **Person:** face shape, eye shape and spacing, nose, lips, jaw, hairline, skin tone, age, marks, build
- **Product:** outline, proportions, cap or handle shape, seams, material, colour, logo position, label text
- **Interior:** camera position, room shape, windows, doors, ceiling height, fixed furniture, floor pattern direction
- **Building:** storeys, opening count and rhythm, roofline, proportions, material zones, context
- **Graphic:** layout, margins, hierarchy, exact words, letter shapes, colours

## Templates

**Preserve and edit**

> Edit the attached image. Change only [thing] from [current] to [new].
> Keep [lock list], the framing and the background exactly as they are.
> The new [thing] follows the existing light, perspective, focus and grain. Add or remove nothing else.

**Remove something**

> Remove [object, location]. Continue [the surface behind it] through that area, matching its pattern, light and grain. Everything else stays unchanged.

**Same person, new scene**

> The person in image 1, with the same [lock list]. Don't beautify, slim or make them younger.
> New scene: [place, action, clothing]. [Framing similar to the reference angle].
> Light: [source and direction], falling naturally on the same face.

Only with a person who agreed to it, and never to suggest something real that didn't happen. Large changes of angle or expression cost likeness; change them gradually.

**Same product, new scene**

> The exact product in image 1: same [lock list]. Don't redesign, simplify or restyle it.
> Place it [position] on [surface] in [scene], at realistic scale.
> Relight it to match the scene: [source], reflections of [surroundings], contact shadow on [surface]. Label reads "[exact text]".

**Same look, new subject**

> Use image 1 only for its light, palette, contrast, lens look and grain. Take none of its objects, people or text.
> Create [new subject and scene]. [Then restate the look in words: source, colours, texture].

**Same composition**

> Follow the layout of image 1: camera height and angle, horizon, position and size of the main shapes, empty area at [where].
> Replace [A] with [new A] and [B] with [new B]. New style: [medium, light, palette].

**Sketch, model or render to finished image**

> Treat image 1 as the fixed design. Keep the outline, proportions, openings, line positions and camera exactly.
> Add only materials, light and surroundings: [list]. Where the sketch is unclear, choose the simplest reading and don't invent features.

**Several references**

> Image 1: identity only. Image 2: clothing only. Image 3: place and light only.
> If they conflict, image 1 wins. Ignore the backgrounds of images 1 and 2.

## Copying a look you found

Reverse-engineer it before prompting. Write down:

1. Medium and likely purpose
2. Shot size, camera height, distance
3. Light source, direction, shadow edge, shadow darkness
4. Three or four colours and where each appears
5. Black level, contrast, grain
6. Placement and amount of empty space
7. The one unusual decision that makes it memorable

Prompt from the list with your own subject. That gets the craft without duplicating the picture. Don't recreate someone else's artwork, character, logo or brand campaign to pass off as your own; exact copies are for material the user owns or may use.

## When it still changes

| Problem | Try |
|---|---|
| Face drifts | closer framing, angle nearer the reference, fewer scene changes, a second clear reference |
| Product redesigned | remove adjectives about the product, add front and side views, list the outline first |
| Layout moves | "camera and all openings fixed", same aspect, change materials only |
| Style reference leaks objects | say "take none of its objects", restate the look in words, or drop the image and use words only |
| Edit spreads | smaller change, clear boundary, one edit at a time |
| Reference looks pasted in | name the light direction, add bounce and contact shadow |
| Result barely changes | state old and new values, shorten the lock list |
| Text changes | quote it exactly, or add it afterwards |

## On Vizcom through media-gen

- Pass files in `images`, in the order the prompt numbers them. Each round is a new paid job: ask Standard or Pro if it isn't settled, quote the tool's price and wait for a yes.
- There is no mask or strength setting, so the change, the boundary and the lock list must all be in the prompt.
- Set `aspect` to match the reference; the default 9:16 will reframe it. If the source ratio isn't offered, pad or crop it first, with the user's agreement.
- For clips, the image is a reference rather than a locked first frame. Ask for small motion when identity matters, and check the face or product in the last frame as well as the first.
