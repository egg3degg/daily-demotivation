# Formats v3: credits and licences

Everything used by `tools/formats_v3/` is free and licence-safe. Stock assets are **not committed**. `fetch_assets.py` downloads them from Wikimedia Commons (no API key) and refuses any file whose licence isn't CC0, public domain or "No restrictions".

## Stock footage and photos (Wikimedia Commons)
| Key | File | Licence | Author / source | Used in |
|---|---|---|---|---|
| clock | [Clock by Veo 2.webm](https://commons.wikimedia.org/wiki/File:Clock_by_Veo_2.webm) | Public domain (AI-generated, no human authorship) | Veo 2, prompted by FallingGravity | video_reel |
| rain | [Raindrops against the window in the night city, Las Palmas.webm](https://commons.wikimedia.org/wiki/File:Raindrops_against_the_window_in_the_night_city,_Las_Palmas.webm) | CC0 | slavikfi (Vjatseslav Robtsenkov), via Pixabay | spare clip for video_reel lines (not used in this sample) |
| sunrise | [Sunrise over Sheep Mountain.jpg](https://commons.wikimedia.org/wiki/File:Sunrise_over_Sheep_Mountain.jpg) | Public domain (US NPS) | Yellowstone National Park | poster_carousel slide 1 |
| summit | [Hida Mountains, Japan.jpg](https://commons.wikimedia.org/wiki/File:Hida_Mountains,_Japan.jpg) | CC0 | Wall Boat (Flickr) | poster_carousel slide 2 |
| climber | [Climber on Mt. Shasta (34482822103).jpg](https://commons.wikimedia.org/wiki/File:Climber_on_Mt._Shasta_(34482822103).jpg) | Public domain (USDA Forest Service) | Pacific Southwest Region 5 | poster_carousel slide 3 |
| meeting | [Cramped meeting room (Unsplash).jpg](https://commons.wikimedia.org/wiki/File:Cramped_meeting_room_(Unsplash).jpg) | CC0 | Breather (Unsplash) | poster_carousel slide 4 |
| meeting_quiet | [Quiet meeting room (Unsplash).jpg](https://commons.wikimedia.org/wiki/File:Quiet_meeting_room_(Unsplash).jpg) | CC0 | Breather (Unsplash) | conspiracy_voice |

## Music (repo `music/`, already credited in `music/CREDITS.md`)
Kevin MacLeod (incompetech.com), **CC BY 4.0**. The caption or description must carry the credit line when a track is used:
- video_reel: "Gymnopedie No 1"
- dictionary: "Gymnopedie No 3"
- corporate_translator: "Local Forecast - Elevator"
- conspiracy_voice: "Epic Unease"
- coded_animation weekend pie: "Sad Trio"
- coded_animation motivation loading: "Lobby Time"
- chat_mockup: "Airport Lounge"

Credit line format: `"<Title>" Kevin MacLeod (incompetech.com) Licensed under Creative Commons: By Attribution 4.0 https://creativecommons.org/licenses/by/4.0/`

## Sound effects
- `common.sfx()` cues (hit, click, key, buzz, swish, pin, drone) and the chat `pop` are synthesised in code (numpy). Original works, **CC0**.
- `sfx/tick.wav` and `sfx/subdrop.wav` from the repo (own synthesis, CC0, see `sfx/CREDITS.md`).

## Voice
Kokoro-82M (`kokoro-onnx`, Apache-2.0), using the repo's `audio.py` voice blends. "The System" is the `narrator` blend (bm_george/bm_fable); the corporate messages use `receptionist`.

## Fonts (SIL Open Font License 1.1)
- Inter (Rasmus Andersson): `tools/formats_v3/fonts/Inter-{Regular,Medium,SemiBold}.ttf`, licence in `fonts/Inter-OFL.txt`.
- DM Serif Display and Space Mono: repo `fonts/` (OFL).

## UI mock-ups
The chat, team-chat and post-card mock-ups are drawn generically in Pillow. They have no platform names, logos or icons, and the people's names are invented.
