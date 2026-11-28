# Art library (optional)

Reels get a theme-matched background automatically. By default it is procedural motion graphics in the brand look
(near-black + lime line art, grain, vignette, darkened text band). Drop images into a theme folder and that theme
switches to them: each image is converted to a black-to-lime duotone, slowly Ken-Burns zoomed and darkened under the
text, so any source ends up looking like the same brand.

Folders: work, money, time, dreams, sleep, journey, tech, gym, love, general. Quotes are tagged by keywords in
`art.py` (RULES), or by a `"theme"` field on a bank.json item.

Rules for images you add:
- Only images you own or that are licensed for commercial use (your own Gemini/Imagen generations, CC0, Pexels/Pixabay licence).
- Portrait, at least 1080x1920, no text, no faces of real people, no logos, subject in the top or bottom third.
- Suggested Gemini prompt style: "minimal moody photo of <subject>, dark, high contrast, lots of negative space, cinematic, portrait 9:16, no text".
  Subjects: work = empty office at night / a lone desk lamp; money = an empty wallet, coins on a dark table; time = a wall clock, a calendar;
  dreams = the moon, a night sky; sleep = an unmade bed, a pillow; journey = an empty road at dusk, traffic lights;
  tech = a phone at 1% battery, tangled cables; gym = a lone dumbbell; love = a single wilted rose, a phone with "seen"; general = fog, a closed door.
