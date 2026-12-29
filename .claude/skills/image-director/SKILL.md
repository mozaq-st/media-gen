---
name: image-director
description: Plan, write and review still images like a photographer and art director. Use whenever an image is being planned, prompted or critiqued, including AI image prompts (Nano Banana, FLUX, Midjourney, Ideogram, Vizcom and similar), keyframes and start frames for video, product shots, portraits, posters, thumbnails, architecture or interior renders, image series, or any request for a picture that looks "cinematic", "premium" or "realistic". Turns vague adjectives into light, lens, composition, colour and material instructions, with templates, cheat sheets by feeling and by job, realism rules, ways to copy a look or keep a reference image intact, consistency rules for series, a failure checklist, and a handoff to shot-director for animation.
---

# Image Director

An adjective makes the model guess. A decision about light, lens and placement tells it what to do.

This skill turns "make it look premium" into a frame that can be made: what the eye hits first, where the camera stands, where the light comes from, what the surfaces are, and what is left out. It works with any image model. Its sibling, `shot-director`, does the same for camera movement.

## Workflow

Work in order. Skip a step only when the brief already answers it.

1. **Brief.** One sentence: who sees this, where, and what they should feel or do. Fix the aspect ratio and any space needed for text now, because both change the composition. If something essential is missing, ask once; otherwise choose and say what you chose.
2. **One idea.** Name the first read (what the eye hits), the second read (what it finds next) and what is left out. If you can't name the first read, the image isn't ready to prompt.
3. **Frame.** Write the seven layers in `references/foundations.md`.
4. **Light, then lens, then colour.** Decide light first; it does most of the work. See `references/lighting.md`, `references/lens-and-composition.md` and `references/colour-and-material.md`. When unsure, start from `references/cheat-sheets.md`.
5. **Write the prompt.** Use `references/templates.md` and `references/prompting-rules.md`. Full sentences, concrete nouns, no quality tokens. If it must look like a real photo, read `references/realism.md`. If there is a reference image to edit, match or preserve, read `references/reference-fidelity.md` first and settle what must stay and what may change.
6. **Generate cheaply, change one thing.** Explore, pick, then refine a single variable per round. For Vizcom through the media-gen MCP, read `references/vizcom-media-gen.md` before any call: ask the user for the model and settings, get the current price from the tool, then wait for their yes.
7. **Review.** Look at the actual image and check it against `references/review.md`. Give notes in the same language as the plan: layer, what is wrong, the replacement wording.

## Frame plan format

Use this for one image or a set, and show it before spending credits:

| # | Purpose | First read → second read | Size · angle · lens | Light (source, direction, quality) | Palette · materials | Left out | Aspect | Moves next? |
|---|---|---|---|---|---|---|---|---|

- **Purpose:** what the viewer learns or feels. If nothing, cut the image.
- **Moves next?** "No", or the one camera move planned with `shot-director`. If it will move, follow `references/stills-to-motion.md`.

## Rules that matter most

- **One first read.** Two heroes of equal weight make no hero.
- **Every light has a source, a direction and a quality.** "Dramatic lighting" has none of them.
- **Name the physical cause, not the praise.** "Low sun raking across wet stone", not "stunning, breathtaking".
- **Drop quality tokens:** 8K, masterpiece, award-winning, ultra-detailed. Resolution is a setting, not a word.
- **Imperfection makes it real.** One or two specific flaws (a creased cuff, dust on the shelf edge). More becomes grime.
- **Say what is there, not what isn't.** "An empty street" beats "no people". Keep exclusions to one or two that matter.
- **With a reference, name the change and the lock list.** "Change only X. Keep A, B, C exactly."
- **One style, one medium.** Three style references average into mush.
- **Settings must agree.** Noon sun and long shadows, or a wide lens and a flattened background, cancel each other.
- **Exact text goes in quotes,** short, with placement and type style. Check the spelling in the result.
- **Judge it at the size it will be seen.** A thumbnail that only works full-screen has failed.

## Boundaries

- Describe a look by its light, colour and texture instead of naming a living artist or copying a protected character or brand.
- Don't produce deceptive images of real people. Disclose AI images where the platform or local rules require it.
- Only show product features, results or certifications the user has confirmed.

## References

| File | Read it when |
|---|---|
| `references/foundations.md` | Starting any image: three questions, seven layers, prompt order |
| `references/lighting.md` | Choosing or naming light: setups, quality, time of day, ratios |
| `references/lens-and-composition.md` | Choosing focal length, camera height, depth, framing and negative space |
| `references/colour-and-material.md` | Palette, grade, film character, surfaces, skin, believable wear |
| `references/cheat-sheets.md` | Picking by feeling or by job; look-alike pairs; one scene shot four ways |
| `references/templates.md` | Fill-in prompts: portrait, product, interior, poster, thumbnail, edit and more |
| `references/prompting-rules.md` | Wording a prompt, replacing vague words, iterating |
| `references/realism.md` | It must look like a real photo, or a render or result looks fake |
| `references/reference-fidelity.md` | Editing, copying a look, or keeping a face, product, room or layout intact |
| `references/series-and-consistency.md` | A character, product or style must hold across several images |
| `references/stills-to-motion.md` | The image will be animated, or is a keyframe for `shot-director` |
| `references/vizcom-media-gen.md` | Generating on Vizcom with the media-gen MCP: what to ask, quoting, approval, audio, recovery |
| `references/review.md` | Checking a prompt before generating and the image afterwards |
