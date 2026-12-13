# Competitor research: what successful humour accounts do better

*Daily Dose of Demotivation. Prepared Sun 13 Dec 2026, ~18:00 IST. Research only: nothing was posted, followed, liked or messaged.*

**Our baseline (from \`plans/review_latest.md\`, 13 Dec 12:31 IST):** Instagram @the.daily.demotivation has 0 followers and 1,358 total plays. YouTube @thedailydemotivation has 2 subscribers, 3,493 views and 36 Shorts. We post 3 times a day, and almost everything so far has been a still text card, 7 seconds long. On Instagram the median is **7 plays** for still reels, 15.5 for voice reels and 20 for music reels. Median average watch time on still reels is **1.94 s**. By theme, tech has a median of 63.5 plays, work 8 and philosophy 2.5. Feed posts (quote cards and carousels) sit at 0–2 plays.

## How the numbers were collected

- **Instagram follower counts** come from the public profile page itself (the \`og:description\` meta tag, fetched 13 Dec 2026). Where Social Blade was also opened, its exact figure is given too.
- **YouTube subscriber counts** come from each channel's public page header, fetched 13 Dec 2026.
- **TikTok counts** come from Social Blade's TikTok pages. TikTok itself returned a bot-check page.
- **X counts** come from the X API public read (\`public_metrics\`), 13 Dec 2026.
- **Posting frequency** is estimated from the dates of recent posts on the profile grid, or from upload dates of sampled Shorts (yt-dlp). **Video lengths** are yt-dlp durations.
- **Hooks** are taken from the cover or thumbnail frame and the caption. I did not watch the videos end to end, so "hook" means what is on screen at the start.
- Anything I could not verify is marked **unverified**.

---

## 1. Accounts studied (13 profiled, plus 4 checked and set aside)

### Summary table

| # | Account | Platform(s) | Followers (source) | Niche | Format | Active? |
|---|---|---|---|---|---|---|
| 1 | [Corporate Natalie @corporatenatalie](https://www.instagram.com/corporatenatalie/) | IG, YT, TikTok | IG 2M rounded (IG page), 1,512,397 (Social Blade). YT 85.8K. TikTok 871K (Social Blade) | Corporate skits | Skit with character labels, tweet-style cards, carousels | Yes, ~daily |
| 2 | [Corporate Bro @corporate.bro](https://www.instagram.com/corporate.bro/) (YT [@corporatebro](https://www.youtube.com/@corporatebro)) | IG, YT, TikTok | IG 2M rounded (IG page). YT 63.4K. TikTok 425K (Social Blade) | Corporate / sales satire | Short POV skits, lip-sync meme clips | Yes, ~4–5 a week on YT |
| 3 | [Work memes @officialworkmemes](https://www.instagram.com/officialworkmemes/) | IG | 2M rounded (IG page), 2,219,172 (Social Blade) | Work memes | Tweet-style text cards | Yes, ~daily |
| 4 | [Corporate Dudes @corporatedudes](https://www.instagram.com/corporatedudes/) / [X](https://x.com/corporatedudes) | IG, X, YT | IG 588K (IG page). X 259,623. YT 11K | Work / "dudes" humour | POV clips, photo memes, short videos | Yes, ~daily |
| 5 | [G Plus Animation @gplusanimation](https://www.youtube.com/@gplusanimation) | YT Shorts | 738K (YT page) | Corporate animation | 2D stick-figure animation, recurring character | Yes, ~1 a day |
| 6 | [Unspirational @unspirational](https://www.instagram.com/unspirational/) | IG | 520K rounded (IG page), 519,617 (Social Blade) | Anti-motivation quote cards | Text over landscape photo | Slow: last post 16 Sep 2026 |
| 7 | [Texts From Your Existentialist @textsfromyourexistentialist](https://www.instagram.com/textsfromyourexistentialist/) | IG | 410K rounded (IG page), 410,187 (Social Blade) | Existential / art memes | Classical painting + iMessage bubble | Yes, occasional (last 4 Dec 2026) |
| 8 | [Despair, Inc. @despairinc](https://www.instagram.com/despairinc/) / [X](https://x.com/despairinc) | IG, X, web | IG 3,506 (IG page). X 6,129 | Demotivational posters (origin of the genre) | Poster: photo, one-word title, twist subtitle | X posted 29 Nov 2026. IG dormant since 2020 |
| 9 | [dril @dril](https://x.com/dril) | X | 1,686,736 (X API) | Absurdist deadpan | Text-only posts | Yes |
| 10 | [Corporate World @corporateeworld](https://www.instagram.com/corporateeworld/) | IG | 409K rounded (IG page), 409,042 (Social Blade) | Indian corporate memes (Hinglish) | Tweet-style cards, reposted reels | Yes, 2–3 a day |
| 11 | [Aiyyo Shraddha @aiyyoshraddha](https://www.instagram.com/aiyyoshraddha/) / [YT](https://www.youtube.com/@aiyyoshraddha) | IG, YT | IG 1M rounded (IG page), 1,104,227 (Social Blade). YT 489K | Indian character comedy | Recurring characters (e.g. Mrs. Kulkarni), sketches up to ~3 min | Yes, but less often |
| 12 | [Sahil Shah @sahilbulla](https://www.instagram.com/sahilbulla/) | IG | 278K rounded (IG page), 278,422 (Social Blade) | Indian observational / character comedy | Talking head, recurring character bits | Yes, several a week |
| 13 | [Kanan Gill @kanangill](https://www.instagram.com/kanangill/) | IG | 765K rounded (IG page), 765,075 (Social Blade) | Indian observational stand-up | Mostly tour photo carousels on IG | Yes, but IG is tour promotion |

**Checked and set aside:**
- [aborted dreams @aborteddreams](https://www.instagram.com/aborteddreams/): 199K, but the latest visible post is from Jan 2023, so it is inactive.
- [Existential Memes @existentialmemes](https://www.instagram.com/existentialmemes/): 12K, inactive since 2023.
- [Sad And Useless Humor @sadanduselesscom](https://www.instagram.com/sadanduselesscom/): 180K on the IG page (Social Blade shows 195,424). The latest visible posts are from 30 Jun–1 Jul 2026, and those captions are "Comment BOOK and I'll instantly send you the link" auto-DM funnels. Useful only as a red-flag example.
- [Work Sucks @workmemesoffical](https://www.instagram.com/workmemesoffical/): 315K. It now mostly posts news-style carousels and carries "@workmemesoffical is a must follow…" pinned posts. It has drifted away from work memes.
- Also seen: [CorporateChachii](https://www.instagram.com/corporatechachii/) (15K, Indian, captions say "Follow karlo yaaron"). [Hopeless Core](https://www.youtube.com/@hopelesscorehub) (417K on YT, per the channel page) and Smirk (741K, per Trari) are big Shorts channels, but they are clip and compilation channels built on other people's footage, so they are copyright red flags, not models.

---

### 1. Corporate Natalie, @corporatenatalie
- **Followers:** Instagram 2M rounded on the profile page; Social Blade gives 1,512,397. YouTube 85.8K. TikTok 871K (Social Blade).
- **Format:** Scripted office skits in which she plays several roles, with an on-screen **character label** ("Coworker who's been at the company one month longer than you"). Also tweet-style text cards with her avatar, and carousels that pair a short line with a reaction image.
- **Hook (first 2 s):** The character label or a situation line sits on screen from frame one, e.g. "Teaching men how to address pregnant women in the office". The viewer knows the scene immediately.
- **Frequency:** Instagram about every 1–2 days (posts on 2, 4, 5, 7, 8, 9 and 11 Dec). YouTube Shorts about 5 a week (10 Shorts between 24 Nov and 8 Dec).
- **Length:** Sampled Shorts run 21–66 s (41, 52, 66, 51 and 21 s).
- **Recurring character/series:** Yes. She plays a cast of office archetypes, each labelled.
- **Caption/CTA:** A short joke that adds to the video ("Respect your elders."). Sponsored posts carry #ad and a brand code. Hashtags are topical (#corporatehumor #officehumor). No "follow for more".
- **Examples:**
  - Reel, "Respect your elders." (character label "Coworker who's been at the company one month longer than you"): https://www.instagram.com/reel/Dg0Upa4vnLP/ (4,059 likes)
  - Carousel, "EOD means 'End of December' right?" (tweet-style card "Me for the rest of the year" over a cartoon of someone throwing a laptop): https://www.instagram.com/p/Dg0Q2UxGBvM/ (6,919 likes)
  - Tweet-style card, "How do I professionally say 'I was in that meeting and that is not what we decided'?": https://www.instagram.com/p/DgdgZv9hvaD/ (11,653 likes)
  - Short, "Her eyes are up here!!!", 66 s: https://youtube.com/shorts/wYYAoVnuQZg (1.28M views)

### 2. Corporate Bro, @corporate.bro (Ross Pomerantz)
- **Followers:** Instagram 2M rounded (profile page). YouTube 63.4K. TikTok 425K (Social Blade).
- **Format:** Short POV skits, often him alone at a desk or in a scene, with a bold outlined POV caption. Also lip-sync or reaction meme clips with a POV caption.
- **Hook:** A POV line at the top from frame one, e.g. "POV: You're the only sober person at your holiday work party" or "About to Rage-Quit, But Your Manager Praises You".
- **Frequency:** Instagram about every 1–2 days (24, 25, 26 and 27 Nov, then 1, 3, 8, 9 and 10 Dec). YouTube about 4 a week.
- **Length:** Sampled Shorts run 8–60 s, typically 15–24 s (17, 15, 17 and 24 s).
- **Recurring character/series:** Yes. The "Corp" persona, a sales-bro character, appears throughout. Bio: "Corporate Bro turned Corporate Dad".
- **Caption/CTA:** The caption repeats or extends the joke in one line ("Yeah I'm having fun, I'm gonna go hang out in my car"). Sometimes a question ("What's your move?"). No follow-begging seen.
- **Examples:**
  - Reel, "Yeah I'm having fun, I'm gonna go hang out in my car", 17 s: https://www.instagram.com/reel/DgxbVLkhIWi/ (5,132 likes). The YouTube version is https://youtube.com/shorts/38xrLKmheP0 (19.8K views).
  - Short, "I'm fine, I'm gonna finish dinner in my room", 15 s: https://youtube.com/shorts/YdTAME5xHU8 (124K views)
  - Short, "Good talk see ya next year", 17 s: https://youtube.com/shorts/s6CAuwbAxuo (85.8K views)

### 3. Work memes, @officialworkmemes
- **Followers:** Instagram 2M rounded (profile page); Social Blade gives 2,219,172.
- **Format:** **Tweet-style text cards.** The page's logo and handle sit at the top, and the joke is set in large black sans-serif text on white. Some are reels.
- **Hook:** The first line of the text is the setup, readable instantly: "My boss is getting the same thing for Christmas as last year…"
- **Frequency:** About daily (1, 4, 6, 7, 8 and 9 Dec, with two on 4 Dec).
- **Length:** Static images.
- **Recurring character/series:** No character. The consistent card template is the brand.
- **Caption/CTA:** A short reaction ("What more could they possibly want 😂"). **Some captions say "Follow us @officialworkmemes for more."**, which is follow-begging we should not copy. The bio carries sponsor tags (#deelpartner).
- **Examples:**
  - "My boss is getting the same thing for Christmas as last year… Another 12 months of having me as an employee.": https://www.instagram.com/p/Dguzg9lN_vN/
  - "Just imagine if employees were able to do annual reviews on their managers.": https://www.instagram.com/p/DgsdL2StRhs/ (37,388 likes)

### 4. Corporate Dudes, @corporatedudes
- **Followers:** Instagram 588K (profile page; Social Blade agrees). X 259,623. YouTube 11K.
- **Format:** POV clips of ordinary people or office scenes with a caption box, plus photo memes and short videos. On X, the same POV captions over photos, GIFs and videos.
- **Hook:** The POV caption, e.g. "POV: It's almost 2027 and you realize you're still at the job you swore you'd leave in 2026".
- **Frequency:** Instagram several posts a week, sometimes more than one a day (7, 9, 10 and 11 Dec). YouTube Shorts about 4–5 a week.
- **Length:** Sampled Shorts and X videos run 10–45 s (16, 43, 45, 15, 24 and 33 s).
- **Recurring character/series:** A loose persona ("dudes") and recurring bits such as office Christmas party season.
- **Caption/CTA:** Short, casual captions, sometimes a question ("Who else still at their shitty job"). The bio sells brand videos.
- **Examples:**
  - Reel, "Who else still at their shitty job": https://www.instagram.com/reel/DgyYdlpI-cA/ (676 likes)
  - X post, "How your work wife looks at you after you shotgun 12 beers at the company Christmas party": https://x.com/i/status/2131940510189363635 (469 likes)
  - Short, "Unlimited PTO is fake", 45 s: https://youtube.com/shorts/HhQ1nHptlhU (9.2K views)

### 5. G Plus Animation, @gplusanimation (YouTube Shorts)
- **Followers:** YouTube 738K (channel page).
- **Format:** Simple 2D stick-figure animation of office situations, with a **title card across the top** ("The Company's Big Celebration Comes With a Cheap Surprise").
- **Hook:** The title states the situation in the first frame, the way a story headline does.
- **Frequency:** About 1 Short a day (48 Shorts between 18 Oct and 13 Dec).
- **Length:** Sampled Shorts run 62–178 s (62, 63, 111, 160, 178 and 90 s). These are unusually long for Shorts, and they work because there is a story.
- **Recurring character/series:** Yes. "Miss Veronika" appears in many titles ("Miss Veronika vs. The Coworker Who Wants Her Vacation Days").
- **Caption/CTA:** The title is a situation headline plus #corporate #animation.
- **Examples:**
  - "The Company's Big Celebration Comes With a Cheap Surprise", 111 s: https://youtube.com/shorts/uwvwodlvSqY (272K views)
  - "When Your Manager Blames You for Delayed Paperwork", 63 s: https://youtube.com/shorts/EzPWxO_4JvY (245K views)
  - "The Difference Between Regular Training and Veronika Training", 178 s: https://youtube.com/shorts/J-tLyjLLjec (190K views)

### 6. Unspirational, @unspirational
- **Followers:** Instagram 520K rounded (profile page); Social Blade gives 519,617.
- **Format:** Anti-motivational quote cards. Lowercase serif text sits over a landscape photo, close to the Despair poster look without the black border.
- **Hook:** A familiar inspirational phrase that turns: "a journey of a thousand miles begins by buying a plane ticket what kind of idiot tries to walk a thousand miles?"
- **Frequency:** Every few days in Aug–Sep 2026. The latest visible post is 16 Sep 2026, so it is slow but not abandoned. It sells a 2027 calendar (bio: "PRE-ORDER YOUR 2027 Calendar").
- **Length:** Static.
- **Recurring character/series:** No. The template is the brand.
- **Caption/CTA:** Deadpan asides ("and I'm almost out of coffee :("). One older caption says "tag someone who needs to learn how to sleep on their side", which is mild bait.
- **Example:** https://www.instagram.com/p/DdWSEunM52a/ (670 likes)
- **Takeaway:** This is the closest match to our current still cards, and it has stalled. That fits our own result that still cards plateau.

### 7. Texts From Your Existentialist, @textsfromyourexistentialist
- **Followers:** Instagram 410K rounded (profile page); Social Blade gives 410,187.
- **Format:** A classical painting with a modern **iMessage bubble** added, so the old painting appears to be texting something bleak and funny.
- **Hook:** The contrast between the grand painting and the casual text bubble. The bubble reads like a message from a friend.
- **Frequency:** Occasional. The latest post is 4 Dec 2026; before that, Oct 2025.
- **Length:** Static.
- **Recurring character/series:** Yes. "Your existentialist" is the implied sender of every text.
- **Caption/CTA:** Lowercase, dry, and credits the painting ("deeply inconvenient to have a conscience in this economy w/ #augustetoulmouche"). It sells merch.
- **Example:** https://www.instagram.com/p/Dgjlf9BsTqF/ (4,350 likes)
- **Takeaway:** Philosophy can work when it is dressed as an everyday object (a text message) rather than as a quote.

### 8. Despair, Inc., @despairinc
- **Followers:** Instagram 3,506 (profile page). X 6,129. The business is mainly a poster and calendar shop (despair.com).
- **Format:** The original Demotivator poster. A moody photo in a black frame, a **one-word title** in large capitals, and a subtitle that sets up an ideal and then undercuts it.
- **Hook:** The single-word title ("CHANGE") plus the picture.
- **Frequency:** Low. X posted on 29 Nov 2026, and its previous posts are from 2017–2020. Instagram has been dormant since 2020.
- **Caption/CTA:** Dry product humour ("Skip inspiration, go straight to radical demotivation.").
- **Example:** "CHANGE. Never Doubt That A Small Group of Thoughtful, Committed Citizens Can Change History, Usually By Rewriting It." (caption: "for all you Orwell fans"): https://www.instagram.com/p/CGYQ-5uF4Qf/ (355 likes)
- **Takeaway:** The poster format is our fake-poster carousel idea. Despair makes its money from products, not from social reach, so the format alone does not grow an audience.

### 9. dril, @dril (X)
- **Followers:** 1,686,736 (X API).
- **Format:** Text-only posts in the voice of a confident, foolish persona, with odd capitalisation and no images.
- **Hook:** The first words establish a ridiculous, self-serious voice.
- **Frequency:** Several posts a week (11–13, 21, 27 and 30 Nov, then 1, 5 and 9 Dec).
- **Caption/CTA:** None. The post is the joke.
- **Examples:** "A Father Took A Photograph Of Himself Giving The Middle Finger To Ace Hardware. What Happens Next Will Make You Shit Your Nut." https://x.com/i/status/2127250240751505753 (3,088 likes). "if you show me some shit you made with ai it is like showing me something you made out of legos. id fire your ass Instantly; You are a child" https://x.com/i/status/2127314887940751632 (3,039 likes).
- **Takeaway:** A consistent **voice** can be the whole brand. Some posts are crude, so we borrow the consistency of voice, not the tone. X is not one of our platforms, so this is a voice reference only.

### 10. Corporate World, @corporateeworld (India)
- **Followers:** Instagram 409K rounded (profile page); Social Blade gives 409,042. Bio: "India's No.1 Corporate Meme Page".
- **Format:** Tweet-style cards in Hinglish with a reaction photo, plus reels. Many reels are **credited reposts** ("Video by @mrchukwudera", "Video by @curly_humour_").
- **Hook:** A dialogue format, "Boss: … / Me: …", which sets up a mini-scene in text.
- **Frequency:** 2–3 posts a day (8–11 Dec).
- **Length:** Static cards and short reels (durations unverified).
- **Recurring character/series:** The Boss vs Me dialogue recurs.
- **Caption/CTA:** Hinglish captions with emoji. One asks viewers to "Tag karo us dost ko…" (tag that friend), which is mild bait. It mixes in off-topic motivational and celebrity posts.
- **Examples:**
  - "Boss: ASAP bhejo. Me: Sir, main already ASAP hoon, file ka pata nahi. 😮‍💨": https://www.instagram.com/p/Dgzt_OoEUB0/ (487 likes)
  - Reel, "Kyu nahi ho rahi padhai" (tweet card over a clip): https://www.instagram.com/reel/DgxKHbtA-6j/ (214 likes)

### 11. Aiyyo Shraddha, @aiyyoshraddha (India)
- **Followers:** Instagram 1M rounded (profile page); Social Blade gives 1,104,227. YouTube 489K.
- **Format:** Sketch comedy built on recurring characters, such as the strict teacher **Mrs. Kulkarni**, played to camera in costume.
- **Hook:** The character's face and energy fill the frame from the first second. Titles name the character ("Pratibha is serving attitude and Mrs. Kulkarni cannot take it!").
- **Frequency:** YouTube Shorts are irregular. The latest is 10 Aug 2026, and there were about 10 between Aug 2025 and Aug 2026. Instagram posts are occasional.
- **Length:** Long for Shorts: sampled sketches run 172–180 s.
- **Recurring character/series:** Yes, strongly. Characters and a fictional school (#mrskulkarni #bulbulvidyamandir) bring viewers back.
- **Caption/CTA:** Story titles. Show tickets appear in the bio when relevant.
- **Examples:**
  - "The Side Gig!", 173 s: https://youtube.com/shorts/buQSbkKixBQ (1.02M views)
  - "Pratibha is serving attitude and Mrs. Kulkarni cannot take it!", 172 s: https://youtube.com/shorts/whSR_wCloZQ (917K views)

### 12. Sahil Shah, @sahilbulla (India)
- **Followers:** Instagram 278K rounded (profile page); Social Blade gives 278,422.
- **Format:** Talking-head and character reels, including a recurring character ("#prashantthegujjubee"), plus clips from his show "Unpopular Opinions Live".
- **Hook:** A bold all-caps statement as the title ("GTA 6 IS WILD!!!", "Not everyone is on Ozempic").
- **Frequency:** Several reels a week (3, 5, 8, 9, 11 and 13 Dec).
- **Length:** Not measured (unverified).
- **Recurring character/series:** Yes, a recurring character and a recurring show.
- **Caption/CTA:** Short titles. Show tickets in the bio.
- **Example:** "Not everyone is on Ozempic": https://www.instagram.com/reel/Dg4wW1wyxUN/ (53 likes, posted on the day of research)

### 13. Kanan Gill, @kanangill (India)
- **Followers:** Instagram 765K rounded (profile page); Social Blade gives 765,075.
- **Format on Instagram:** Mostly tour photo carousels. His observational comedy lives mainly in stand-up specials, which I did not review here.
- **Caption/CTA:** Absurdist captions, sometimes parodying engagement bait: "Comment "hi!" for a free PDF of my 12 week transformation program." That is a joke about comment-to-DM funnels, not a real funnel.
- **Takeaway:** Useful as a writing reference for dry, absurd observation, but not a format model for daily posts.

---

## 2. Synthesis

### (a) What they do that we don't (7 differences)

1. **A specific situation or character in the first frame, not an abstract line.** Nearly every successful video opens with a label the viewer recognises instantly: "POV: You're the only sober person at your holiday work party", "Coworker who's been at the company one month longer than you", "About to Rage-Quit, But Your Manager Praises You", or a story title like "When Your Manager Blames You for Delayed Paperwork". Our cards open on a flipped proverb ("Aim high. Gravity will handle the rest."), which asks the viewer to decode it. Our own median watch time on still reels is 1.94 s, so most viewers leave before decoding.
2. **People, faces or a character on screen.** Corporate Natalie, Corporate Bro, Corporate Dudes, Aiyyo Shraddha and Sahil Shah all put a person or persona in frame. G Plus uses simple drawn characters. Motion plus a face holds attention, while our frame is text on a plain background.
3. **Recurring characters and named series.** Miss Veronika (G Plus), Mrs. Kulkarni (Aiyyo Shraddha), the "Corp" persona (Corporate Bro), Prashant the Gujju bee (Sahil Shah) and "your existentialist" (Texts From Your Existentialist). Viewers come back for the character. We have no recurring figure yet.
4. **Jokes staged as familiar objects.** Tweet-style cards (Work memes, Corporate Natalie, Corporate World) and iMessage bubbles (Texts From Your Existentialist) make a line feel like something a friend posted or sent. The frame itself signals "relatable". Philosophy works in this wrapper (Texts From Your Existentialist has 410K followers) but not as a bare quote, which matches our philosophy numbers on Instagram.
5. **Length follows the content.** Successful skits run 15–66 s and animated stories 60–180 s, because something changes on screen. Our 7-second still cards have nothing that changes. In our own data, voice reels (median 15.5 plays) and music reels (20) beat still reels (7).
6. **Captions that add a second joke, not a request.** Corporate Natalie, Corporate Bro and Unspirational use the caption as an extra deadpan line. The weaker pages use "Follow us for more", "Follow karlo yaaron", "tag someone" or "Comment BOOK and I'll DM you".
7. **Seasonal and timely pegs.** In the December grids, office Christmas parties, "me for the rest of the year", bonuses and year-end reviews come up again and again (Corporate Dudes, Corporate Bro, Work memes, Corporate Natalie). Our lines are mostly timeless, so nothing ties a post to the viewer's week.

Also worth noting: posting 3 times a day is **not** the gap. Most of these accounts post about once a day or less. The gap is what each post is.

### (b) What we can do free and automated vs what needs a human

| Difference | Free + automated (GitHub Actions + Python/ffmpeg/Pillow)? | Needs a human on camera? |
|---|---|---|
| 1. Situation/POV hook in frame one | **Yes.** Put a "POV:" or situation line at the top of every reel, generated from a hook field per line. | No |
| 2. People or motion on screen | **Partly.** Licensed stock clips (Pexels/Pixabay licence) with a deadpan voiceover, or coded animation with simple drawn figures. Real faces performing the joke need a person. | Only for performed skits |
| 3. Recurring character/series | **Yes, for a drawn or UI character.** A simple deadpan mascot or "system" character (loading bars, error dialogs) can be drawn in code. Named series labels (Dictionary, Corporate Translator) are free. | A performed persona needs Aranya or an actor |
| 4. Familiar-object staging | **Yes.** Tweet-style cards, chat bubbles, email/Slack mock-ups, calendar and battery UI are all drawn with Pillow. | No |
| 5. Length follows content | **Yes.** Per-format durations in config. | No |
| 6. Caption as second joke | **Yes.** A caption field per line, with no CTA. | No |
| 7. Seasonal pegs | **Yes.** A small calendar of pegs (Monday, year-end, appraisal season, payday) that picks matching lines. | No |
| Performed multi-character skits | No | **Yes.** This is the on-camera pilot already planned for after 17 Dec |

### (c) Ranked changes for this week

These build on the formats already in progress: video reels with stock clips and a deadpan voice, coded animations, Demotivational Dictionary, Corporate Translator, fake poster carousels and the "They don't want you to know" series.

1. **Put a situation hook on every post, in the first frame.** Add a short "POV:" or "When…" situation line at the top of every reel and card, separate from the punchline. Examples of the shape: "POV: Monday standup", "When the meeting could have been an email". Weight the lines toward work and tech, which are our best themes on Instagram. This is the cheapest change with the biggest likely effect, because it targets the 1.94 s drop-off directly.
2. **Retire still cards as the default and make motion the default.** Ship the stock-clip reels with a deadpan voice and the coded animations ("motivation.exe", battery at 3%, upload failed) as the daily formats. Let each format run as long as its content needs, roughly 8–20 s for animations, instead of a fixed 7 s.
3. **Stage lines as familiar objects.** Turn Corporate Translator and some Dictionary entries into tweet-style cards or chat/email mock-ups, the way Work memes, Corporate Natalie and Texts From Your Existentialist do. Philosophy and Orwell-style lines should only appear in one of these wrappers, or on YouTube, where they already do better.
4. **Create one recurring deadpan character and label the series.** For example, a drawn deadpan figure or "the system" voice that appears in the coded animations, plus a small series tag on screen ("Corporate Translator #12"). Keep the character consistent across formats so the account becomes recognisable.
5. **Rewrite captions as a second deadpan line, and add seasonal pegs.** No CTA, no "follow", at most 3 hashtags. Build a small peg calendar for the rest of December and January: Mondays, year-end reviews, appraisal and bonus season, New Year resolutions. Schedule matching lines into those slots.

Measure each change on the existing scorecard: median plays, average watch time, shares and saves per format, after at least 3 posts per format.

### (d) Red flags to avoid

- **Follow-begging:** "Follow us for more", "Follow karlo yaaron", "is a must follow". Seen on Work memes, CorporateChachii and Work Sucks.
- **Engagement bait:** "Tag someone who…", "Tag karo us dost ko", "Which one are you? Left or right?", comment-to-get prompts.
- **Auto-DM funnels:** "Comment BOOK and I'll instantly send you the link" (Sad And Useless Humor, June 2026). This is against our no-auto-DM rule.
- **Reposted content:** Corporate World credits "Video by @…" on many reels. Reposting other creators' clips risks copyright strikes and makes the account look unoriginal. Every asset we use should be ours, drawn in code, or under a licence that allows reuse (Pexels/Pixabay), with credits kept in the repo.
- **Clip and compilation channels:** Hopeless Core and Smirk are large, but they are built on other people's footage. Don't copy that model.
- **TV, film and meme templates we don't own:** avoid Office clips, film stills and popular meme templates with unclear rights. Drawn or UI-style visuals are safer.
- **Classical paintings:** Texts From Your Existentialist uses old paintings, which are generally public domain, but check each image's source before using one.
- **Off-brand drift:** Corporate World mixes in motivational and celebrity posts. Keep the brand voice consistent.
- **Bought followers, engagement pods or bots:** never. They would also break platform rules.
- **Crude tone:** dril's voice is consistent, but many posts are crude. Keep ours classy.

---

## 3. Notes and limits

- Instagram serves rounded follower counts on profile pages ("2M", "520K"). Social Blade figures are given where available.
- Sad And Useless Humor differs between sources: 180K on the IG page vs 195,424 on Social Blade.
- I could not open TikTok directly (bot-check page), so TikTok counts come from Social Blade only.
- Hooks are read from cover frames and captions, not from watching each video.
- Posting frequencies are estimates from visible recent posts, not full histories.
- Saved research images are on the box in \`/workspace/competitor_research/img/\` (not committed).
