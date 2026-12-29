# Prompting rules

How to word a prompt so the model does what you mean.

## Wording

1. **Write to a photographer, not a search engine.** Full sentences keep relationships clear: "a red cup on a grey book" survives; "red, grey, cup, book" swaps colours.
2. **First sentence = the picture.** Medium, subject, action, place. If only that sentence were read, the image should still be right.
3. **Attach each detail to its owner.** "The woman on the left wears a green coat; the man on the right holds the umbrella." Never list people, then clothes.
4. **Place things relative to something.** "The keys lie to the right of the cup, touching the saucer." Say "camera left" or "frame left" when a person's own left could confuse it.
5. **Use counts and sizes the eye can check.** "Three lemons", "a lamp about twice the height of the vase". Counts above five or six often fail.
6. **Describe the visible result.** "Hair stuck to her forehead, collar soaked" beats "she has been running in the rain".
7. **Say what fills the space.** "A bare plaster wall" beats "no pictures on the wall". Naming an unwanted thing can summon it.
8. **One value per setting.** Not "soft hard light" or "wide close-up". When two instructions fight, delete one.
9. **Match length to control.** Short leaves choices to the model, useful when exploring. Long fixes them, useful when finishing.
10. **Order beats volume.** Capitals, "very very" and repetition do little. Move the instruction earlier or remove its rivals.

## Say this instead

| Instead of | Write |
|---|---|
| cinematic | the light, the lens look and three colours |
| realistic | what camera, what light, what flaw (see `realism.md`) |
| beautiful woman | age, face, expression, clothing, what she is doing |
| luxury | materials, few objects, dark ground, long highlights |
| modern room | the actual furniture, floor, walls and window |
| detailed | the two details that matter, by name |
| moody | how dark the shadows are and what is hidden in them |
| professional photo | studio, documentary, catalogue or editorial |
| same as before | the lock-sheet wording again, plus the reference |
| make it better | layer, problem, replacement |

## Iterating

- **New idea:** fresh prompt. **Small fix:** edit the chosen image. Don't regenerate from scratch to repair a hand.
- **Change one variable per round** and keep the previous file and prompt, so you can go back.
- **After several edits in a row,** faces soften and texture smears. Return to the best early version and combine the fixes into one edit.
- **When stuck,** strip the prompt to the first sentence, confirm it works, then add layers back one at a time.

## Models differ

- **Conversational models** (Nano Banana and similar): sentences, references by number, edits in plain language.
- **Models with separate controls** (seed, image weight, negative prompt, masks): use the control instead of describing it, and check that model's documentation.
- **Through media-gen** the inputs are the prompt, aspect, resolution, model and reference images. There is no seed, mask, strength or negative-prompt field, so everything else must be in the words.
