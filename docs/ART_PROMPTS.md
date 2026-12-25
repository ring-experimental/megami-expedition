# 새 그림의 출처와 프롬프트

잉크 그림체로 새로 그린 85장은 모두 **AI로 생성한 이미지**입니다. 웹의 Gemini에 아래 프롬프트로 요청해 PNG 66장을 받았고, 아이콘은 한 판에 여섯 개나 여덟 개씩 받아 잘랐습니다. 공개할 때는 AI로 만든 그림이라는 점을 밝혀 주세요.

- 첫 버전에서 남은 그림(로고, 톱니 링, 칼날 표식, 잉크 결)의 프롬프트는 [2D_ASSET_PROMPTS.md](2D_ASSET_PROMPTS.md)에 있습니다. 전체 목록도 그 문서에 있습니다.
- 받은 그대로의 PNG와 [인물 모델의 도면](#인물-모델의-도면)은 무거워서(약 400MB) 저장소에 넣지 않았습니다. 게임은 `public/art`의 webp만 읽습니다.
- `tools/process-art.mjs`가 PNG를 자르고 줄여 webp로 바꿉니다. 이때 오른쪽 아래에 보이던 Gemini 표식(✦)도 함께 빠집니다.
- 인물과 기령의 3D 모델은 도면을 보고 만들었고, 표면에 그 그림의 색과 선이 들어 있습니다([모델의 출처](ASSETS.md)).

## 그림을 바꾸려면

아래 제목은 원화의 이름이고, 화살표 뒤가 게임이 읽는 파일입니다.

1. 새 PNG를 `art-src/원화 이름.png`로 저장합니다(예: `art-src/lyra_worried.png`).
2. `npm run art`를 실행합니다. `art-src`에 있는 것만 바꾸므로 나머지 그림은 그대로 남습니다.

원화 없이 바꿀 때는 `public/art`의 webp를 같은 이름과 같은 크기로 갈아 끼워도 됩니다. 초상은 3:4(600×800)이고, 얼굴의 자리가 달라지면 `src/ui/art.ts`의 `FACE`를 함께 고칩니다.

초상, 아이콘, `ui`, `stills`의 그림은 파일이 없어도 게임이 돌아갑니다. 이름의 첫 글자, 이모지, 선 그림을 대신 씁니다. `scene`의 그림은 꼭 있어야 합니다.

## 되풀이되는 문단

프롬프트 안의 `{이름}`은 아래 문단을 그대로 넣은 자리입니다.

**{BG}**

```text
BACKGROUND: very dark umber, almost ink black (#16120d), with a soft dim brass glow directly behind the subject so the silhouette reads clearly. Nothing else in the background.
```

**{DECAL}**

```text
Create one image, square 1:1 aspect ratio.
```

**{FRAME_C}**

```text
FRAMING: the whole head and front of the creature, three-quarter view turned slightly toward the right side of the image, centered with comfortable margins on every side.
```

**{FRAME_H}**

```text
FRAMING: head and shoulders, three-quarter view, body turned slightly toward the right side of the image, face centered in the upper middle of the frame with comfortable margins, the coat continues down to the bottom edge.
```

**{INK}**

```text
ART STYLE: Japanese RPG key-character illustration drawn by hand with confident, tapering black brush-and-ink linework. Heavy spotted black shadows, flat cel colors with a few painterly highlights. Restricted palette: ink black, aged brass, warm bone white, plus the subject's own accent color. One warm golden key light from the upper left and a thin bright brass rim light that separates the subject from the background.
```

**{MASK}**

```text
Pure solid white shape on a pure solid black background, no grey background, high contrast, no text.
```

**{MATCH}**

```text
Match the drawing style of the attached reference image exactly (line quality, cel shading, rim light, background treatment), but do NOT draw the person from the reference.
```

**{MOOD}**

```text
Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood:
```

**{NEG}**

```text
No text, no letters, no numbers, no logo, no border, no frame, no watermark.
```

**{P34}**

```text
Create one image, portrait orientation, 3:4 aspect ratio.
```

**{RIGHT}**

```text
DIRECTION: the body and the face are turned toward the RIGHT edge of the image. The three-quarter view on the model sheet faces left; do not copy that viewing direction, show the character from its other side.
```

**{SAME}**

```text
Use the person in the attached reference image as the exact same character (face, hair, goggles, coat, scarf).
```

**{SHEET}**

```text
The FIRST attached image is the approved model sheet of this character: design, proportions, materials and every ornament must match it exactly. Draw the character only ONCE, as one portrait, not as a sheet. The SECOND attached image is only the style reference: match its drawing style exactly (line quality, cel shading, rim light, background treatment), but do NOT draw the character from it.
```

**{SKY}**

```text
Create one image, ultra wide landscape, 21:9 aspect ratio.

Painted sky background for a Japanese console RPG, gouache and ink, visible confident brush strokes, layered graphic clouds with a few thin ink contour lines. Sky only: no sun disc, no birds, no airships, no buildings in the foreground. Along the very bottom edge only, a thin hazy band of distant low hills.
```

**{STILL}**

```text
Create one image, wide landscape, 16:9 aspect ratio.

A cinematic storytelling illustration painted in black sumi ink wash and dry brush on warm bone-white textured paper, with sparse gold-leaf accents and at most one small crimson accent. Dramatic silhouettes, large areas of deep black, strong readable composition, visible brush texture. Steampunk-fantasy world of brass clockwork.
```

**{TILE}**

```text
Create one image, square 1:1 aspect ratio.

A seamless, tileable, hand-painted game texture seen perfectly flat (orthographic, no perspective). The left edge continues into the right edge and the top edge continues into the bottom edge. Even flat lighting, no cast shadows, no vignette, uniform detail everywhere, no focal point, no objects.
```

## 인물

### kai

→ `portraits/kai.webp`

첫 그림. 이후 모든 초상의 화풍 기준으로 첨부했습니다.

```text
Create one image, portrait orientation, 3:4 aspect ratio.

Character bust portrait for a steampunk-fantasy console RPG.

ART STYLE: Japanese RPG key-character illustration drawn by hand with confident, tapering black brush-and-ink linework. Heavy spotted black shadows, flat cel colors with a few painterly highlights. Restricted palette: ink black, aged brass, warm bone white, plus the character's own accent color. One warm golden key light from the upper left and a thin bright brass rim light that separates the figure from the background.

BACKGROUND: very dark umber, almost ink black (#16120d), with a soft dim brass glow directly behind the head so the silhouette reads clearly. Nothing else in the background.

CHARACTER: an 18-year-old boy, apprentice courier and steam swordsman. Messy, spiky dark chocolate-brown hair. Brass aviator goggles with pale blue lenses pushed up on his forehead. Deep navy long coat with brass buttons and a brass shoulder plate, cream shirt, a long bright red scarf wrapped around the neck with one end flying behind him. The leather strap of a small brass boiler pack over his shoulder, with one thin wisp of white steam behind it. A round brass clockwork device is faintly visible, set into his chest under the open collar. Dark brown eyes, warm but reckless half-smile.

FRAMING: head and shoulders, three-quarter view, body turned slightly toward the right side of the image, face in the upper middle of the frame, both eyes clearly visible.

No text, no letters, no logo, no border, no frame, no watermark.
```

### kai_serious

→ `portraits/kai_serious.webp`

첨부한 기준 그림: kai

```text
{P34}

{SAME} Same outfit, same drawing style, same framing and same very dark umber background with a dim brass glow behind the head. Change only the expression: he is dead serious, eyebrows lowered, eyes sharp and focused, mouth closed and tense, chin slightly down.

{NEG}
```

### cut_kai

→ `portraits/cutin_kai.webp`

첨부한 기준 그림: kai

```text
Create one image, ultra wide landscape, 21:9 aspect ratio.

{SAME} Same ink-and-cel drawing style.

A dramatic battle cut-in: extreme close-up of his face from eyebrows to chin, tilted diagonally and filling the middle of the wide frame, fierce determined glare toward the viewer's right, teeth slightly clenched, red scarf whipping across the frame, orange sparks and steam. Background: ink black with violent diagonal gold and bone-white brush strokes like sword cuts.

{NEG}
```

### lyra

→ `portraits/lyra.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: a 17-year-old scholar-mage girl. Very long silver-white hair with locks framing her face, softly glowing violet eyes, a wide-brimmed purple witch hat with a brass hatband and a small brass cogwheel emblem, a brass monocle with a thin chain over her right eye, a high-collared purple coat-dress with a cream front panel and a cream ribbon tied at the collar. Behind her shoulder the head of her staff is visible: a brass gear ring holding a glowing pale-violet crystal. Calm, analytical expression with a slightly mischievous half-smile.

{FRAME_H}

{NEG}
```

### lyra_worried

→ `portraits/lyra_worried.webp`

첨부한 기준 그림: lyra

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME girl with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: the girl is alarmed and serious. Eyes wide and focused, eyebrows drawn together, lips slightly parted. The monocle glints.

No text, no letters, no border, no watermark.
```

### cut_lyra

→ `portraits/cutin_lyra.webp`

첨부한 기준 그림: lyra

```text
Create one image, ultra wide landscape, 21:9 aspect ratio.

Use the girl in the attached reference image as the exact same character (face, silver hair, purple witch hat, brass monocle). Same ink-and-cel drawing style.

A dramatic battle cut-in: extreme close-up of her face from the hat brim to the chin, tilted diagonally and filling the middle of the wide frame, cool confident stare toward the viewer's right through a gleaming monocle, silver hair streaming, thin glowing violet circuit lines drawn in the air. Background: ink black with violent diagonal gold and bone-white brush strokes like sword cuts.

{NEG}
```

### marta

→ `portraits/marta.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: a 63-year-old woman, chief of a courier branch. Weathered tanned face, grey hair in a rough bun, thick brass reading glasses pushed up on her forehead, a worn brown leather postal coat with many brass buttons and a mail-satchel strap. Her right arm is an old brass prosthetic that ends in a gaslamp-lighter's hook. Gruff look, one eyebrow raised, warmth hidden underneath.

{FRAME_H}

{NEG}
```

### bail

→ `portraits/bail.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: a 24-year-old man, a government officer. Short-cropped silver-white hair, cool grey-violet eyes, a long silver-grey military officer's coat with a high collar and dull steel fittings, no brass. His entire left arm is a heavy black-iron mechanical gauntlet loaded with long thin black needles. Calm, courteous, unreadable expression with a hint of old grief.

{FRAME_H}

{NEG}
```

### poppy

→ `portraits/poppy.webp`

첨부한 기준 그림: ref/poppy_front, kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: Poppy, a cheerful 8-year-old village girl. Round child face, bright ginger bob hair with choppy bangs, two short low pigtails tied with dark bands and one small loose curl on top; freckles over the nose and cheeks, big olive-green eyes, a huge open grin; oversized brass goggles with dark lenses pushed up on her forehead on a leather strap; a mustard yellow work shirt; blue denim overalls with a chest pocket and brass buckles; a bright red neckerchief tied at the front of the neck with two short ends. Bright, curious, full of energy.

FRAMING: head and shoulders, three-quarter view, body turned slightly toward the right side of the image, face centered in the upper middle of the frame with comfortable margins, the overalls continue down to the bottom edge.

{NEG}
```

### shopkeeper

→ `portraits/shopkeeper.webp`

첨부한 기준 그림: ref/shopkeeper_front, kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: the owner of the shop "Gears and Scales", a portly middle-aged merchant. Bald on top with fluffy brown hair around the sides, thick brown eyebrows, a big curled brown handlebar moustache, a round brass monocle over HIS LEFT eye on a thin chain, rosy round cheeks; a cream white shirt with a folded collar and rolled-up sleeves, a red bow tie, a dark brown waistcoat, a beige canvas work apron held by two leather straps with brass buckles, with a round brass emblem (a gear with a pair of balance scales) on the chest. Jovial and shrewd: a broad merchant smile, one eyebrow raised, one thumb hooked behind an apron strap.

FRAMING: head and shoulders, three-quarter view, body turned slightly toward the right side of the image, face centered in the upper middle of the frame with comfortable margins, the apron continues down to the bottom edge.

{NEG}
```

## 기령

### cograt

→ `portraits/cograt.webp`

첨부한 기준 그림: cograt_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: timid and nervous. The big round ears droop, the round glowing ember-red eyes are wide open and worried, the body is hunched, the two front paws are held together. No steam, no sparks. Cute rather than scary.

No text, no letters, no border, no watermark.
```

### cograt_happy

→ `portraits/cograt_happy.webp`

첨부한 기준 그림: cograt_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: overjoyed and relieved. Ears perked straight up, eyes wide, round and sparkling, tiny mouth open in a happy squeak, front paws raised. No steam.

No text, no letters, no border, no watermark.
```

### cograt_angry

→ `portraits/cograt_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: panicking and offended. Ears flattened back, eyes narrowed into sharp slits, little metal teeth chattering, sparks and steam bursting from the joints.

{NEG}
```

### jelly

→ `portraits/slime.webp`

첨부한 기준 그림: jelly_happy

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: mischievous and playful. The body leans to one side mid-wobble, one gauge needle points up and the other sideways, a crooked cheeky grin, one small puff of steam.

No text, no letters, no border, no watermark.
```

### jelly_happy

→ `portraits/slime_happy.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: delighted. The body bounces upward, both gauge needles swing up cheerfully, many small bubbles rise inside, a big happy puff of steam.

{NEG}
```

### jelly_angry

→ `portraits/slime_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: furious tantrum. Both gauge needles buried in the red zone, the core and the lower body boil in hot orange-red, violent steam jets from the valve, body bulging.

{NEG}
```

### wisp

→ `portraits/wisp.webp`

첨부한 기준 그림: wisp_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: curious and lively. The flame spirit inside is bright warm amber, leaning toward the viewer, with two round dark inquisitive eyes. Strong warm golden glow from inside the glass, no smoke.

No text, no letters, no border, no watermark.
```

### wisp_happy

→ `portraits/wisp_happy.webp`

첨부한 기준 그림: wisp_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: delighted by a discovery. The flame spirit is tall and bright gold, its eyes curved into happy arcs, small golden sparks dancing around the lantern, no smoke.

No text, no letters, no border, no watermark.
```

### wisp_angry

→ `portraits/wisp_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: sulking and hostile. The flame has shrunk and turned dark red, eyes slanted and glaring, black smoke curling out of the lantern.

{NEG}
```

### beetle

→ `portraits/beetle.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: a "brass beetle": a proud rhinoceros-beetle automaton with a highly polished brass carapace decorated with copper riveted patches, a huge curved brass horn with a sharp steel tip, black iron underside and jointed legs with brass knuckles, glowing emerald eyes. Haughty personality: chin raised, chest out, a star-shaped gleam on its shell. Slightly low camera angle.

{FRAME_C}

{NEG}
```

### beetle_happy

→ `portraits/beetle_happy.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: smugly flattered. Head held even higher, eyes half closed in satisfaction, the shell sparkling with several gleams.

{NEG}
```

### beetle_angry

→ `portraits/beetle_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: insulted and charging. Horn lowered straight at the viewer's right, eyes blazing, steam bursting from under the wing cases.

{NEG}
```

### moth

→ `portraits/prism_moth.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: a "prism moth": a moth automaton with four large stained-glass wings made of cyan, violet and amber glass pieces separated by thick black lead lines, a segmented brass body, a small glowing violet crystal set in its belly, big round dark glass eyes, and two antennae that are thin ornate clock hands. Curious personality: head tilted, wings half open, coloured light spilling around it.

{FRAME_C}

{NEG}
```

### moth_happy

→ `portraits/prism_moth_happy.webp`

첨부한 기준 그림: moth

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: fascinated and happy. Wings spread fully open and glowing brightly, antennae raised, eyes sparkling.

No text, no letters, no border, no watermark.
```

### moth_angry

→ `portraits/prism_moth_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: offended. Wings folded sharply like blades, glass turned dark and cold, eyes narrowed, antennae crossed.

{NEG}
```

### knight

→ `portraits/knight.webp`

첨부한 기준 그림: knight_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: solemn, calm and dignified. The visor slit glows soft warm amber. The halberd rests upright against the shoulder. No smoke.

No text, no letters, no border, no watermark.
```

### knight_happy

→ `portraits/knight_happy.webp`

첨부한 기준 그림: knight_angry

```text
{P34}

Use the attached image as the exact design reference. Draw the SAME creature with the same design, same framing, same ink-and-cel art style and the same very dark umber background with a dim brass glow. Change only the expression and mood: respectful. The helm is bowed slightly, the visor light is soft and golden, one iron gauntlet is placed on its chest in a salute. No smoke.

No text, no letters, no border, no watermark.
```

### knight_angry

→ `portraits/knight_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: wrathful. The visor slit blazes crimson-orange, the halberd is raised, steam vents from the neck and shoulder joints.

{NEG}
```

### carillon

→ `portraits/grand_carillon.webp`

첨부한 기준 그림: kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{MATCH}

{BG}

SUBJECT: the "Grand Carillon": a colossal living bell automaton. Its body is an ancient brass bell with green patina stains. On top sits a crown of gears pierced by one long black iron needle that drips black oil. In the dark open mouth of the bell floats a round glass clock face that is its face; the two clock hands slant like sorrowful eyebrows. Two huge black iron bell hammers are its arms, and four smaller ornamental hammers fan out behind its back like wings. Immense, lonely, sorrowful.

{FRAME_C}

{NEG}
```

### carillon_happy

→ `portraits/grand_carillon_happy.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: at peace and singing. The black needle is gone, the clock face glows warm gold with both hands pointing straight up like raised eyebrows, the brass shines, soft golden rings of sound spread outward.

{NEG}
```

### carillon_angry

→ `portraits/grand_carillon_angry.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
Create a new version of the image you just made. Same subject, same design, same framing, same art style, same background, same 3:4 portrait aspect ratio. Change only the expression and mood: raging in pain. The clock face is cracked and glows cold white and crimson, the hands slant into furious eyebrows, both hammer arms are raised, black oil sprays from the needle.

{NEG}
```

### golem

→ `portraits/golem.webp`

첨부한 기준 그림: ref/golem_turn, knight

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: the "steam golem": a giant furnace automaton built like a locomotive boiler. Riveted black-iron body with worn brass bands; a round furnace door with thick curved bars in the middle of the chest, hungry amber fire blazing behind the bars; a tiny domed helmet head with one narrow glowing amber eye slit, sunk low between two enormous round shoulder shells of hammered brass; thick pistoned arms with massive black-iron gauntlets; a tall chimney with a brass collar behind its left shoulder, puffing dark smoke with a few embers; small pressure gauges on the chest. Greedy personality: the fire licks out between the bars like a drooling tongue and one huge iron hand is held out, palm up, asking for more. Slightly low camera angle, massive and imposing.

{RIGHT} Its right shoulder is closest to the viewer; the chimney stands behind its far left shoulder, at the right side of the image.

FRAMING: three-quarter view turned slightly toward the right side of the image. The small head and the glowing chest furnace are both completely visible in the middle of the image, the whole chimney fits inside the top of the image, the wide shoulders almost fill the width, the body continues down to the bottom edge.

{NEG}
```

### golem_happy

→ `portraits/golem_happy.webp`

첨부한 기준 그림: golem

```text
{P34}

{MOOD} satisfied and well fed. The furnace glows in a calm warm orange with small soft flames, the eye slit is curved into a happy arc, a round contented puff of white steam rises from the chimney, one huge iron hand pats its own belly.

{NEG}
```

### golem_angry

→ `portraits/golem_angry.webp`

첨부한 기준 그림: golem

```text
{P34}

{MOOD} raging with greed. Flames and sparks burst out between the furnace bars, thick black smoke with embers billows from the chimney, the eye slit blazes red, one giant iron fist is raised and clenched, steam jets from the shoulder joints.

{NEG}
```

### toad

→ `portraits/bellows_toad.webp`

첨부한 기준 그림: ref/toad_turn, beetle

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: the "bellows toad": a squat round clockwork toad whose whole body is one big accordion bellows of dark red-brown leather with deep horizontal folds, held in a cage of riveted brass straps. A broad brass head plate carries two big round pressure-gauge eyes in thick riveted brass housings, ivory dials with a thin red needle and heavy half-closed brass eyelids. The mouth is a short wide round copper horn with a rolled rim, embers glowing inside. A vented brass box, a filler cap and a small valve wheel sit on the back; short stout brass legs with round screwed joints and three round toes. Greedy personality: lazy, hungry, half-lidded look, the horn puffs a little smoke and drools one glowing ember.

{FRAME_C}

{NEG}
```

### toad_happy

→ `portraits/bellows_toad_happy.webp`

첨부한 기준 그림: toad

```text
{P34}

{MOOD} overjoyed and greedy. The brass eyelids are wide open, both gauge needles swing up, the bellows body is puffed up big and round, small golden sparks and one cheerful round puff of white steam pop out of the horn.

{NEG}
```

### toad_angry

→ `portraits/bellows_toad_angry.webp`

첨부한 기준 그림: toad

```text
{P34}

{MOOD} furious and offended. The brass eyelids slant down toward the middle, both gauge needles are buried in a red zone, the bellows body is squeezed low and tense with steam jets shooting out of the folds, fire and black smoke blast out of the horn.

{NEG}
```

### tortoise

→ `portraits/strongbox_tortoise.webp`

첨부한 기준 그림: ref/tortoise_turn, knight

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: the "strongbox tortoise": a heavy tortoise whose high domed shell is a round bank safe. Riveted black-iron shell plates, broad brass bands with engraved scroll ornaments, a thick wavy brass rim along the lower edge, a brass fleur-de-lis finial on top, a big round brass combination dial set in the front of the shell above the head, iron-and-brass hinges on the flanks; a smooth dark steel head with a blunt beak, riveted cheek plates and two big sad glowing amber eyes; thick legs of dark steel plates with brass ankle rings and blunt claws; a cream-coloured segmented belly plate. Timid personality: the head is half pulled back under the rim of the shell, the amber eyes look up worried, the two front feet are pressed together in front of its chest, one thin thread of steam leaks from a hinge.

{RIGHT}

{FRAME_C}

{NEG}
```

### tortoise_happy

→ `portraits/strongbox_tortoise_happy.webp`

첨부한 기준 그림: tortoise

```text
{P34}

{MOOD} relieved and shyly happy. The head is stretched out of the shell and tilted, the amber eyes are curved into happy arcs, the front feet are relaxed, a few golden gleams sparkle on the dial and the brass bands. No steam.

{NEG}
```

### tortoise_angry

→ `portraits/strongbox_tortoise_angry.webp`

첨부한 기준 그림: tortoise

```text
{P34}

{MOOD} cornered and hostile. The head is pulled back deep under the rim of the shell so that it is in black shadow and two slanted burning orange eyes glare out, the front legs are braced wide, sparks fly from the spinning dial, hard steam jets burst from the hinges.

{NEG}
```

### pippe

→ `portraits/pippe.webp`

첨부한 기준 그림: ref/pippe_turn, kai

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
{SHEET}

{BG}

SUBJECT: Pippe, a grandmotherly living pipe organ. An old upright parlour organ of dark carved walnut wood: the upper case is her head, a gently rounded front with two round rose-window eyes of glowing warm amber glass with thin tracery, small carved brass eyebrows and a brass ornament on the forehead; below the eyes a curved keyboard with ivory and black keys between two wooden lips forms a wide smiling mouth. Behind the head rises a fan of brass organ pipes with flue mouths and small engravings, the middle ones longest, like a lace collar; thin wisps of white steam curl from the pipe tips. Carved wooden volutes with brass edging at both sides look like rounded shoulders, below them the walnut cabinet with brass scrollwork. Kind, amused and motherly.

{RIGHT}

FRAMING: three-quarter view turned slightly toward the right side of the image. The face is centered, the whole fan of pipes fits inside the top of the image with a comfortable margin, the cabinet continues down to the bottom edge.

{NEG}
```

### verdi

→ `portraits/verdi.webp`

첨부한 기준 그림: wisp

```text
{P34}

Character portrait for a steampunk-fantasy console RPG.

{INK}
The attached image shows a young lantern spirit of the same kind. Take the construction of the lantern (six glass panes with curved bars, stepped dome roof with a chimney and a carrying ring, stepped base, the two small feather wings on gears, the orbit rings), the framing and the drawing style exactly from it, but draw a DIFFERENT, much older individual.

{BG}

SUBJECT: Verdi, the messenger of the Verdigris League, an ancient lantern spirit. Its brass is almost completely covered in crusty green verdigris (#5e7a5a) with dark stains, dents and only a few worn brass edges; the wing feathers are green and ragged, one is missing. The flame spirit inside the glass burns pale ghostly green and lights the soot-stained panes from inside; its face has two narrow, stern dark eyes and a straight closed mouth. A tiny brass telegraph key hangs on a short chain from the carrying ring. Terse, solemn, proud. The accent color is pale green, there is no orange anywhere.

{FRAME_C}

{NEG}
```

## 키 비주얼과 장면 그림

### key_art

→ `ui/key_art.webp`

첨부한 기준 그림: kai

```text
Create one image, wide landscape, 16:9 aspect ratio.

Key visual for a steampunk-fantasy console RPG, hand-inked brush linework with cel color and painterly light, same drawing style as the attached reference image.

SCENE: dawn on a wide golden plain. Seen from behind and slightly below, two young travelers stand on a dirt road: on the left the boy from the reference image (navy long coat, red scarf streaming to the right, brass boiler on his back, a sword in his hand); on the right a girl with very long silver hair, a purple witch hat and a purple coat-dress holding a staff with a brass gear ring and a violet crystal. A tiny copper clockwork rat stands between their feet. A line of glowing gas lamps leads to one gigantic brass-and-stone clock tower that fills the center of the sky. One single golden-white feather falls in the light. The upper left area is calm open sky.

{NEG}
```

### still_accident

→ `stills/accident.webp`

첨부한 기준 그림: 없음

```text
{STILL}

SCENE: night inside a colossal clock tower filled with giant gears. A burst of steam and flying dark metal fragments. An engineer in a long coat kneels in the center holding a small sleeping boy and presses a glowing golden clockwork heart against the boy's chest. The heart is the only light.

{NEG}
```

### still_noon

→ `stills/noon.webp`

첨부한 기준 그림: 없음

```text
{STILL}

SCENE: high noon, triumphant and quiet. A great bell swings in the open belfry of a clock tower, concentric golden rings of sound spreading across a bright bone-white sky. Exactly five large golden-white feathers drift down. Far below on the plain small clockwork creatures look up.

{NEG}
```

### still_canal

→ `stills/canal.webp`

첨부한 기준 그림: 없음

```text
{STILL}

SCENE: dusk in a canal city of steam barges. Three officers in long grey coats, seen from behind, climb the stairs of a tall bell tower. The bell above them hangs perfectly still. One small crimson signal lamp glows. Ominous calm.

{NEG}
```

### still_silent

→ `stills/silent.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
{STILL}

SCENE: before dawn on a vast empty plain. One lonely, enormous clock tower stands on the horizon, its round clock dark. A long line of unlit gas lamps leads to it. In the foreground a few small clockwork animals have stopped and all stare toward the far horizon, thin pale threads being pulled out of them by an invisible wind.

{NEG}
```

## 하늘

### sky_dawn

→ `scene/sky_dawn.webp`

첨부한 기준 그림: 없음

```text
{SKY}

TIME: early dawn. Zenith muted blue (#4f78b0) melting into peach and pale gold (#f0c48a) at the horizon. Long, low, layered clouds lit gold from below.

{NEG}
```

### sky_noon

→ `scene/sky_noon.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
{SKY}

TIME: clear bright noon. Clean blue zenith (#5d97d8) to warm pale cream (#e8e2c4) at the horizon. Tall, joyful cumulus clouds.

{NEG}
```

### sky_storm

→ `scene/sky_storm.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
{SKY}

TIME: an oppressive, silent late morning high in the sky. Zenith deep slate blue (#2a3448), heavy dark ink-like clouds pulled in one direction as if dragged by an invisible force, a burning strip of dull gold (#d8b46a) low at the horizon.

{NEG}
```

## 바닥과 재질

### tex_grass

→ `scene/tex_grass.webp`

첨부한 기준 그림: 없음

```text
{TILE}

MATERIAL: meadow grass seen from directly above, short gouache brush strokes in olive green (#76874a), a few darker ink-like flecks and a few warm yellow-green highlights.

{NEG}
```

### tex_dirt

→ `scene/tex_dirt.webp`

바로 앞 그림을 만든 대화에 이어서 요청

```text
{TILE}

MATERIAL: packed earth road seen from directly above, warm brown (#9b7b52), small flat pebbles and soft brush strokes, a few thin ink cracks.

{NEG}
```

### tex_stone

→ 쓰지 않습니다. 돌벽과 황동은 CC0 에셋의 무늬로 바꿨습니다.

첨부한 기준 그림: 없음

```text
{TILE}

MATERIAL: old masonry wall of large irregular warm-grey and ochre stone blocks, joints drawn with dark ink lines, slight stains.

{NEG}
```

### tex_brass

→ 쓰지 않습니다. 돌벽과 황동은 CC0 에셋의 무늬로 바꿨습니다.

첨부한 기준 그림: 없음

```text
{TILE}

MATERIAL: aged brass panels riveted together, dark golden brown with worn brighter edges, thin ink lines at the seams, small patches of green patina.

{NEG}
```

### dec_floor

→ `scene/dec_floor.webp`

첨부한 기준 그림: 없음

```text
{DECAL}

Top-down orthographic view of a circular ancient plaza, hand-painted game art with ink linework. A giant worn brass gear is inlaid in cracked pale stone paving, with concentric rings, small notches like a music box cylinder, and grass growing in the cracks near the rim. The plaza is one perfect circle, centered, touching all four sides of the image. Everything outside the circle is pure black. Even flat lighting.

{NEG}
```

### dec_belfry

→ `scene/dec_belfry.webp`

첨부한 기준 그림: 없음

```text
{DECAL}

Top-down orthographic view of the circular floor of an ancient belfry, hand-painted game art with ink linework. Verdigris-stained brass plates (#5e7a5a and dull gold), concentric rings with radial seams, a large empty ring in the center, black oil stains near the center. One perfect circle, centered, touching all four sides of the image. Everything outside the circle is pure black. Even flat lighting.

{NEG}
```

### dec_clock

→ `scene/dec_clock.webp`

첨부한 기준 그림: 없음

```text
{DECAL}

Perfectly frontal orthographic view of a huge ornate tower clock face WITHOUT any clock hands, hand-painted game art with ink linework. Aged ivory enamel disc, twelve bold black hour bars (no numerals), a ring of small minute ticks, an openwork brass gear pattern in the center, a thick brass rim. One perfect circle, centered, touching all four sides of the image. Everything outside the circle is pure black. Even flat lighting.

{NEG}
```

### dec_wing

→ `scene/dec_wing.webp`

첨부한 기준 그림: 없음

```text
{DECAL}

A single stained-glass moth forewing seen perfectly flat, its root at the lower left corner and its tip at the upper right corner, filling the image. Cyan, violet and amber glass pieces separated by thick black lead lines, glowing as if lit from behind, hand-painted game art. Everything outside the wing is pure black.

{NEG}
```

## 화면 장식과 아이콘

명령 아이콘은 흰 모양만 쓰고 색은 게임이 칠합니다. 붓 획(`ui_band`)과 얼룩(`ui_splat`)은 도구가 먹색으로 바꿉니다.

### ui_band

→ `ui/ink_band.webp`

첨부한 기준 그림: 없음

```text
Create one image, ultra wide landscape, 21:9 aspect ratio.

One single very wide horizontal dry-brush ink stroke, like a sword cut: it starts thick and rough on the left and ends in a sharp tapered point on the right, with fine splatter along its edges. {MASK}
```

### ui_splat

→ `ui/ink_splat.webp`

첨부한 기준 그림: 없음

```text
{DECAL}

One violent ink splatter burst seen from above: a jagged dense center with long sharp spikes and flying droplets in all directions, biased along one diagonal. {MASK}
```

### ui_feather

→ `ui/feather.webp`

첨부한 기준 그림: 없음

```text
{P34}

One single long elegant feather standing vertically and slightly curved, white with a golden shaft and golden tips, delicately painted with fine ink lines, softly glowing. It fills most of the height of the image. Pure solid black background, nothing else.

{NEG}
```

### ui_icons_item

→ `icons/item_tonic.webp` `item_hi_tonic.webp` `item_capsule.webp` `item_heart.webp` `item_crystal.webp` `item_gears.webp`

첨부한 기준 그림: 없음

```text
Create one image, landscape, 3:2 aspect ratio.

A clean icon sheet with exactly 6 icons in a perfectly even grid of 3 columns and 2 rows, each icon centered in its cell with wide empty margins. Hand-inked steampunk RPG item icons with thick outlines and bright flat colors, all in the same style, on a pure solid black background.
Top row, left to right: (1) a small glass vial of cyan liquid with a brass cap; (2) a large ornate flask of violet liquid with brass fittings; (3) a brass steam capsule ampoule with a pressure gauge.
Bottom row, left to right: (4) a golden clockwork heart with a winding key; (5) a pale violet resonance crystal in a brass bracket; (6) a small pile of brass gear coins.

{NEG}
```

### ui_icons_cmd

→ `icons/cmd_attack.webp` `cmd_skill.webp` `cmd_talk.webp` `cmd_item.webp` `cmd_flee.webp` `cmd_link.webp`

첨부한 기준 그림: 없음

```text
Create one image, landscape, 3:2 aspect ratio.

A clean icon sheet with exactly 6 icons in a perfectly even grid of 3 columns and 2 rows, each icon centered in its cell with wide empty margins. Bold simple woodcut-like emblems with a few carved inner lines, all in the same style.
Top row, left to right: (1) one straight sword pointing up; (2) one cogwheel with a lightning-like spark in its center; (3) one round speech bubble with three dots.
Bottom row, left to right: (4) one round potion flask with a cork; (5) one winged boot; (6) two interlocking cogwheels with a puff of steam.
{MASK}
```

### ui_icons_el

→ `icons/el_phys.webp` `el_fire.webp` `el_frost.webp` `el_volt.webp` `el_aether.webp` (여섯째 칸은 쓰지 않음)

첨부한 기준 그림: 없음

```text
Create one image, landscape, 3:2 aspect ratio.

A clean icon sheet with exactly 6 icons in a perfectly even grid of 3 columns and 2 rows, each icon centered in its cell with wide empty margins. Bold emblem icons for game elements with thick simple shapes, painted in bright saturated color with a slight glow, all in the same style, on a pure solid black background.
Top row, left to right: (1) a bone-white broad blade tip with an impact spark; (2) an orange flame; (3) a pale-blue six-pointed ice crystal.
Bottom row, left to right: (4) a yellow zigzag lightning bolt; (5) a violet four-pointed star with a small ring around it; (6) a red clockwork heart with a small gear in it.

{NEG}
```

### ui_icons_st

→ `icons/st_atkUp.webp` `st_defUp.webp` `st_haste.webp` `st_guard.webp` `st_burn.webp` `st_atkDown.webp` `st_enraged.webp` `st_overheat.webp`

첨부한 기준 그림: ui_icons_el

```text
Create one image, wide landscape, 16:9 aspect ratio.

A clean icon sheet with exactly 8 icons in a perfectly even grid of 4 columns and 2 rows, each icon centered in its cell with wide empty margins, on a pure solid black background. Match the drawing style of the attached icon sheet exactly (thick dark outlines, bold chunky shapes, bright saturated painted color, slight glow), but draw NEW icons. The game shows them only 16 pixels tall, so every icon is ONE big simple silhouette made of very thick shapes: no thin lines, no small details, no round medallion, no ring, no frame around it.
Top row, left to right: (1) a short broad sword pointing up with one fat arrow pointing UP beside it, vivid red-orange; (2) a sturdy shield with one fat arrow pointing UP beside it, bright blue; (3) a round pocket watch with a pair of short thick wings, bright green; (4) a heavy golden shield with a big red and white bullseye target painted on it.
Bottom row, left to right: (5) a wild licking flame with three tongues, deep red with an orange core; (6) a short broad sword broken in two with one fat arrow pointing DOWN beside it, dull purple; (7) a bold red manga-style anger mark (four thick curved strokes forming a popping cross) with one small puff of white steam; (8) a round pressure gauge with its needle deep in the red zone and three thick wavy heat lines rising from it, glowing orange.

{NEG}
```

### system

→ `portraits/system.webp`

첨부한 기준 그림: 첫 버전의 엠블럼, carillon

```text
{P34}

Emblem picture for the narrator voice of a steampunk-fantasy console RPG.

{INK}
The FIRST attached image is the approved design of the emblem: redraw exactly this design. The SECOND attached image is only the style reference: match its drawing style exactly (line quality, cel shading, rim light, background treatment), but do NOT draw the creature from it.

{BG}

SUBJECT: one round brass cogwheel emblem seen straight from the front: twelve square teeth, a riveted ring, four slim spokes like a compass rose, and in the center one large almond-shaped eye with brass lids and a glowing cyan aether iris with a dark pupil. A few tiny cyan sparks float around it. Worn brass with scratches and engraved lines. Mysterious but helpful.

FRAMING: the whole emblem is centered in the upper middle of the image with wide margins on every side.

{NEG}
```

## 인물 모델의 도면

인물과 기령의 3D 모델은 설정화 46장을 도면으로 삼아 만들었습니다. 여기에는 카이, 리라, 티크의 19장이 있고, 나머지 27장은 [다음 절](#나머지-인물과-기령의-도면)에 있습니다. 보일러 젤리만 도면 없이 초상 [jelly](#jelly)를 보고 만들었습니다.

모델을 다시 만들 때(`npm run heroes`) `art-src/ref/`의 PNG에서 치수와 색을 읽습니다. 저장소에는 PNG가 없으므로, 받아 둔 사람만 다시 만들 수 있습니다.

네 방향을 한 장에 그린 `_turn`을 먼저 받아 고르고, 그것을 첨부해 한 방향씩 크게 다시 받았습니다. 되풀이되는 문단은 아래와 같습니다.

**{FLAT}**

```text
STYLE: same hand-inked black brush linework and flat cel colors as the reference, but with flat even neutral lighting: no cast shadows, no rim light, no glow.
BACKGROUND: one plain flat light grey (#d9d9d9), nothing else.

No text, no letters, no labels, no arrows, no numbers, no logo, no border, no watermark.
```

**{KEEP}**

```text
Keep the design, proportions, pose and every costume detail of the sheet EXACTLY the same; only the drawing is larger and more finely detailed (crisp seams, stitches, folds, buckles, rivets, leather wear). Perfectly orthographic, no perspective.
```

**{KEEP_RAT}**

```text
Keep the design, proportions, pose and every mechanical detail of the sheet EXACTLY the same; only the drawing is larger and more finely detailed (crisp panel seams, rivets, slotted screws, brass gears in the black gaps, worn copper edges, hatching in the recesses). Perfectly orthographic, no perspective.
```

**{FACES}**

```text
LAYOUT: exactly 8 heads in a strict grid of 4 columns and 2 rows. Every head is the SAME head in the exact same straight orthographic front view, exact same size, exact same position inside its cell, perfectly symmetrical, no tilt. All hair is completely hidden under a plain tight white cloth cap pulled back to the hairline, so the whole forehead and both complete eyebrows are visible. No goggles, no hat, no monocle, bare neck. Only the eyebrows, eyes and mouth change.

EXPRESSIONS, left to right: top row: (1) calm neutral with a faint closed-mouth smile; (2) battle-ready determined, brows lowered, mouth firmly closed; (3) joyful, eyes happily closed as upward arcs, big open smile; (4) eyes gently closed, neutral closed mouth. Bottom row: (5) hurt, one eye squeezed shut, teeth clenched; (6) sad and worried, inner brows raised, small downturned mouth; (7) talking, neutral eyes, mouth half open; (8) shocked, eyes wide open with small pupils, mouth open.
```

### ref/kai_turn

첨부한 기준 그림: kai, key_art

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the boy in the attached reference images. Exact same character and costume design as the references.

LAYOUT: the SAME character drawn four times side by side, full body from hair tip to boot soles, all at exactly the same scale and standing on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Comfortable margins, figures do not overlap.

POSE: neutral A-pose. Standing straight, arms straight and held about 40 degrees away from the body, hands relaxed with separated fingers, legs straight and slightly apart, feet forward. Empty hands, no weapon.

PROPORTIONS: stylized young RPG hero about 5 heads tall, slightly large head, sturdy hands and boots, slim limbs, exactly like the boy in the key visual reference.

COSTUME: messy spiky dark chocolate-brown hair; brass aviator goggles with pale blue lenses pushed up on the forehead, leather strap around the head; a slate-navy long coat to just above the knees, double-breasted with wide notched lapels, brass buttons, visible seams, split coat tails at the back; an open-collared cream shirt with a button placket; a round brass clockwork pocket-watch device set into the chest; a two-plate brass shoulder armor with rivets on HIS RIGHT shoulder only; a thick wrapped bright red scarf with one frayed end hanging down the front of his left chest and one frayed end behind; a brown leather belt with a brass buckle and two small leather pouches; leather harness straps with buckles over both shoulders holding a small riveted brass boiler backpack with a round pressure gauge, a short chimney valve and one bent pipe; brown leather gloves with wide gauntlet cuffs and brass studs; dark brown-grey trousers; tall brown leather boots with folded-over cuffs, straps and thick soles.

STYLE: same hand-inked black brush linework and flat cel colors as the references, but with flat even neutral lighting: no cast shadows, no rim light, no glow.
BACKGROUND: one plain flat light grey (#d9d9d9), nothing else.

No text, no letters, no labels, no arrows, no numbers, no logo, no border, no watermark.
```

### ref/kai_front

첨부한 기준 그림: ref/kai_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the boy hero.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP}

Arms straight in the same A-pose, both hands fully visible with separated fingers.

{FLAT}
```

### ref/kai_side

첨부한 기준 그림: ref/kai_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the boy hero.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP}

IMPORTANT CHANGE: he does NOT wear the boiler backpack or the harness straps in this drawing, so the side and back line of the coat is fully visible.

{FLAT}
```

### ref/kai_back

첨부한 기준 그림: ref/kai_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the boy hero.

Redraw ONLY the straight BACK VIEW figure (the third one) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP}

IMPORTANT CHANGE: he does NOT wear the boiler backpack, the harness straps or the scarf in this drawing, so the whole back of the navy coat is visible: center back seam, shoulder yoke seams, a small half belt, folded collar, soft folds, and the split coat tails. Keep the brass shoulder armor, belt, pouches, gloves, boots and hair with the goggles strap.

{FLAT}
```

### ref/kai_hair

첨부한 기준 그림: ref/kai_turn, kai

```text
Create one image: an orthographic HEAD MODEL SHEET for 3D modeling of the boy in the attached references. Only the head and neck.

LAYOUT: the same head drawn four times side by side at exactly the same large scale, eyes on the same horizontal line: (1) straight front view, (2) exact side profile facing left, (3) straight back view, (4) three-quarter front view. Orthographic.

IMPORTANT: he does NOT wear the goggles, the scarf or any clothes here: bare neck, so the complete hairstyle is visible: messy, spiky, layered dark chocolate-brown hair with clearly readable pointed clumps, bangs falling over the forehead, short sideburns in front of the ears, choppy spikes at the crown and at the back of the head. Neutral calm face, mouth closed, both ears visible.

{FLAT}
```

### ref/kai_expr

첨부한 기준 그림: ref/kai_front, kai

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the boy hero in the attached references.

{FACES}

FACE: dark brown eyes, thick dark brown eyebrows; same drawing style and same facial features as the reference; simple small nose line. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/kai_sword

첨부한 기준 그림: kai, ref/kai_turn

```text
Create one image: an orthographic PROP MODEL SHEET of a STEAM SWORD, the weapon of the boy hero in the attached references. No person.

LAYOUT: the same sword drawn three times, stacked in three horizontal rows, all exactly horizontal with the grip on the left and the blade tip pointing right, same scale, full length visible: (1) exact side view, (2) exact top edge view showing its thickness, (3) three-quarter view.

DESIGN: a one-handed but broad single-edged steel blade about five times as long as the grip, with a clipped point, a bright ground cutting edge and a long fuller; along the thick back of the blade runs a brass steam channel with small rectangular exhaust slots and rivets; the guard is a big worn brass cogwheel seen flat from the side; under the guard a small copper pressure cylinder with a tiny gauge and a thin pipe feeding the blade; a grip wrapped in dark brown leather with wire; a round brass pommel with a slotted screw.

{FLAT}
```

### ref/lyra_turn

첨부한 기준 그림: lyra, key_art

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the witch girl in the attached reference images. Exact same character and costume design as the references.

LAYOUT: the SAME character drawn four times side by side, full body from hat tip to boot soles, all at exactly the same scale and standing on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Comfortable margins, figures do not overlap.

POSE: neutral A-pose. Standing straight, arms straight and held about 40 degrees away from the body, hands relaxed with separated fingers, legs straight and slightly apart, feet forward. Empty hands, no staff.

PROPORTIONS: stylized young RPG heroine about 5 heads tall, slightly large head, slim limbs, exactly like the girl in the key visual reference.

COSTUME: very long straight silver-white hair falling down the back to the hips, with pointed bangs and two long locks framing the face; softly violet eyes; a brass monocle on a thin chain over HER RIGHT eye; a wide-brimmed purple witch hat with a crumpled pointed tip bent to one side, a wide brass hatband and a small brass cogwheel emblem; a purple coat-dress with a high collar edged in gold, a cream ribbon bow at the collar, a cream front panel with four horizontal brass frog fasteners with round knobs; a short purple shoulder capelet with gold trim; long sleeves that flare into wide bell cuffs with an ornate gold border; a flared knee-length skirt with soft folds, a gold line along the hem and a thin white frilled petticoat edge below it; a brown leather belt with a brass buckle and one small leather satchel on her left hip; dark violet-grey stockings; brown leather ankle boots with folded cuffs and small brass buckles.

{FLAT}
```

### ref/lyra_front

첨부한 기준 그림: ref/lyra_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the witch girl.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hat tip to boot soles with a small margin. {KEEP}

IMPORTANT CHANGE: her long silver hair is tied back behind her in this drawing, so NO hair falls in front of the shoulders, capelet or dress; only the bangs and hair around the face remain. The costume front (collar, bow, capelet, frog fasteners, belts, satchel, skirt) is completely visible. Arms straight in the same A-pose, both hands fully visible with separated fingers.

{FLAT}
```

### ref/lyra_side

첨부한 기준 그림: ref/lyra_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the witch girl.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from head top to boot soles with a small margin. {KEEP}

IMPORTANT CHANGE: she does NOT wear the hat and her silver hair is cut very short in this drawing, so the side of the costume and the back line of the dress are fully visible. The satchel hangs at the hip nearest to the viewer.

{FLAT}
```

### ref/lyra_back

첨부한 기준 그림: ref/lyra_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of the witch girl.

Redraw ONLY the straight BACK VIEW figure (the third one) as ONE single large full-body figure that fills almost the full height of the image, centered, from head top to boot soles with a small margin. {KEEP}

IMPORTANT CHANGE: she does NOT wear the hat and her silver hair is cut very short in this drawing, so the whole back of the costume is visible: high collar with gold edge, the back of the short purple capelet with its gold trim, the waist seam, belts, satchel, pleated skirt with the gold line and white petticoat frill.

{FLAT}
```

### ref/lyra_hair

첨부한 기준 그림: ref/lyra_turn, lyra

```text
Create one image: an orthographic HEAD AND HAIR MODEL SHEET for 3D modeling of the witch girl in the attached references. Head, neck and the complete long hair down to its tips.

LAYOUT: the same head with hair drawn four times side by side at exactly the same scale, eyes on the same horizontal line: (1) straight front view, (2) exact side profile facing left, (3) straight back view, (4) three-quarter front view. Orthographic.

IMPORTANT: she does NOT wear the hat, the monocle or any clothes accessories: bare neck and plain bare shoulders with a simple plain white undershirt neckline, so the complete hairstyle is visible: very long straight silver-white hair to the hips, center crown parting, pointed layered bangs over the forehead, two long tapered locks framing the face, long flowing back hair splitting into clearly readable pointed locks at the bottom. Calm gentle face, mouth closed, violet eyes.

{FLAT}
```

### ref/lyra_hat

첨부한 기준 그림: ref/lyra_turn, lyra

```text
Create one image: an orthographic PROP MODEL SHEET of only the purple witch hat that the girl wears in the attached turnaround sheet. No person.

LAYOUT: the same hat drawn four times side by side at exactly the same scale on the same base line: (1) front view, (2) side view facing left, (3) back view, (4) three-quarter view from slightly above.

DESIGN exactly as in the sheet: wide soft brim with gentle waves, stitched edge line, a crumpled conical crown with folds, the thin pointed tip bent over to one side, a wide brass hatband with rivets, and a small brass cogwheel emblem on the band.

{FLAT}
```

### ref/lyra_expr

첨부한 기준 그림: ref/lyra_turn, lyra

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the witch girl in the attached references (without her hat and without her monocle).

{FACES}

FACE: large softly glowing violet eyes with long lashes, thin silver-grey eyebrows; same drawing style and same facial features as the reference; simple small nose line. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/lyra_staff

첨부한 기준 그림: lyra, key_art, ref/lyra_turn

```text
Create one image: an orthographic PROP MODEL SHEET of the MAGIC STAFF of the witch girl in the attached references. No person.

LAYOUT: upper row: the complete staff drawn exactly horizontal, full length visible, staff head on the right. Lower row: three enlarged views of only the staff head side by side: (1) front view, (2) side view, (3) three-quarter view.

DESIGN: a long slender dark-violet lacquered wooden shaft with brass rings and a pointed brass foot; the staff head is an ornate brass armillary ring: a crescent-shaped brass arc and a thin toothed gear ring around a faceted glowing violet crystal that is held by three small brass claws, with two tiny hanging charms. Elegant, light, clockwork magic.

{FLAT}
```

### ref/tick_turn

첨부한 기준 그림: cograt_happy, cograt

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the clockwork rat in the attached reference images. Exact same creature design as the references: riveted copper body plates, brass cogwheel on the haunch, brass shoulder and elbow joints with slotted screws, black mechanical gaps between plates, big round notched ears, glowing ember-red round eyes, dark nose, whiskers, two front teeth, segmented copper tail, brass wind-up key in the back.

LAYOUT: the SAME creature drawn four times side by side, full body, all at exactly the same scale and on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Figures do not overlap.

POSE: neutral: sitting upright on its hind legs, back straight, two short front arms held slightly forward and apart, tail curving up behind. Mouth closed with the two front teeth visible, calm friendly face.

EXTRA: it wears a small bright red cloth scarf tied around the neck with two short ends.

{FLAT}
```

### ref/tick_front

첨부한 기준 그림: ref/tick_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a clockwork rat.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full image, centered, from ear tips to claws with a small margin. {KEEP_RAT}

IMPORTANT CHANGE: it does NOT wear the red scarf in this drawing, so the black mechanical neck joint and the whole chest are visible. Perfectly symmetrical pose.

{FLAT}
```

### ref/tick_side

첨부한 기준 그림: ref/tick_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a clockwork rat.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full image, centered, from ear tips to claws with a small margin. {KEEP_RAT}

IMPORTANT CHANGE: it does NOT wear the red scarf in this drawing, so the black mechanical neck joint and the whole chest are visible. The brass wind-up key in the back and the full segmented tail are completely visible.

{FLAT}
```

### ref/tick_back

첨부한 기준 그림: ref/tick_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a clockwork rat.

Redraw ONLY the straight BACK VIEW figure (the third one) as ONE single large full-body figure that fills almost the full image, centered, from ear tips to claws with a small margin. {KEEP_RAT}

IMPORTANT CHANGE: it does NOT wear the red scarf in this drawing.

{FLAT}
```

## 나머지 인물과 기령의 도면

바일, 마르타, 포피, 상점 주인은 네 방향을 한 장에 그린 `_turn`을 먼저 받고, 그것을 첨부해 정면, 옆면, 표정을 크게 다시 받았습니다(바일은 뒷면도). 기령과 피페는 `_turn` 한 장으로 만들었고, 태엽 기사의 할버드만 따로 한 장을 더 받았습니다. 기령의 `_turn`에는 앞서 쓰던 모델의 화면을 함께 첨부해 자세와 비율을 맞췄습니다.

되풀이되는 문단은 아래와 같습니다. `{FLAT}`은 [위의 것](#인물-모델의-도면)과 같습니다. 다만 `_turn`처럼 첨부한 그림이 여럿일 때는 `the reference` 자리에 `the references`나 `the first reference`를 넣었습니다.

**{LAYOUT4}**

```text
LAYOUT: the SAME character drawn four times side by side, full body from hair tip to boot soles, all at exactly the same scale and standing on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Comfortable margins, figures do not overlap.
```

**{LAYOUT4_M}**

```text
LAYOUT: the SAME creature drawn four times side by side, all at exactly the same scale and on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Comfortable margins, figures do not overlap.
```

**{LAYOUT4_K}**

```text
LAYOUT: the SAME creature drawn four times side by side, complete from top to bottom, all at exactly the same scale and on the same ground line: (1) straight front view, (2) exact side profile view facing left, (3) straight back view, (4) three-quarter front view. Orthographic, no perspective distortion. Comfortable margins, figures do not overlap.
```

**{GUIDE}**

```text
The SECOND attached image is an approved turnaround sheet of another character of the same game. Use it only as the guide for the layout, the pose, the drawing style and the line weight. Do NOT copy that boy, his clothes or his gear.
```

**{ROUGH}**

```text
The FIRST attached image shows the rough 3D blockout of this creature: take the pose, the proportions and the arrangement of its parts from it. The SECOND attached image is the finished character art of the same creature: take the materials, the ornaments, the wear and the ink drawing style from it.
```

**{KEEP_ALL}**

```text
Keep the design, proportions, pose and every costume detail of the sheet EXACTLY the same; only the drawing is larger and more finely detailed (crisp seams, stitches, folds, buckles, rivets, wear). Perfectly orthographic, no perspective.
```

**{POSE_A}**

```text
POSE: neutral A-pose. Standing straight, arms straight and held about 20 degrees away from the body, hands relaxed with separated fingers, legs straight and slightly apart, feet forward. Empty hands, no weapon.
```

**{INKED}**

```text
Drawn with crisp black ink outlines of varying weight, flat cel colors with a few hatching lines in the recesses, small scratches and worn edges.
```

**{EXPRESSIONS}**

```text
EXPRESSIONS, left to right: top row: (1) calm neutral with a faint closed-mouth smile; (2) battle-ready determined, brows lowered, mouth firmly closed; (3) joyful, eyes happily closed as upward arcs, big open smile; (4) eyes gently closed, neutral closed mouth. Bottom row: (5) hurt, one eye squeezed shut, teeth clenched; (6) sad and worried, inner brows raised, small downturned mouth; (7) talking, neutral eyes, mouth half open; (8) shocked, eyes wide open with small pupils, mouth open.
```

### ref/bail_turn

첨부한 기준 그림: 초상 bail, ref/kai_turn

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the young man in the FIRST attached image. Exact same character and costume design as that image.

{GUIDE}

{LAYOUT4}

{POSE_A}

PROPORTIONS: stylized RPG character about 6 heads tall, tall, lean and upright, broad shoulders, long legs, sturdy hands and boots.

COSTUME: short-cropped tousled silver-white hair with short bangs, ears visible; calm grey-violet eyes, thin dark grey eyebrows; a long silver-grey double-breasted military officer's greatcoat that reaches the middle of the shins, closed at the front from chest to waist, wide notched lapels and a high folded collar, two columns of dull steel buttons, stitched seams, a narrow half belt at the back of the waist, one long back vent, an epaulette strap on his right shoulder, turned-back cuff on the right sleeve; a white shirt with a high collar and a neatly tied white cravat; dark charcoal trousers; tall plain black leather boots with one steel buckle strap; a black leather glove on HIS RIGHT hand. HIS LEFT ARM (on the right side of the front view) is completely replaced by a heavy black-iron mechanical arm: two riveted black-iron shoulder plates with one small brass gear and six long thin black needles standing up out of the shoulder, ringed black-iron upper arm, round elbow joint with two thin brass tubes, a thick black-iron forearm gauntlet with four long needles lying along it and a brass wrist ring, black-iron articulated fingers. A brown leather strap with a buckle runs from that shoulder plate under the lapel. No brass on the coat.

{FLAT}
```

### ref/bail_front

첨부한 기준 그림: ref/bail_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a young officer.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

Arms straight in the same A-pose, both hands fully visible with separated fingers.

{FLAT}
```

### ref/bail_side

첨부한 기준 그림: ref/bail_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a young officer.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

{FLAT}
```

### ref/bail_back

첨부한 기준 그림: ref/bail_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a young officer.

Redraw ONLY the straight BACK VIEW figure (the third one) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

IMPORTANT CHANGE: draw his LEFT arm (on the left side of this back view) as the black-iron mechanical arm with the spiked shoulder plate, exactly as in the front view and in the side view, seen from behind. The other arm keeps the coat sleeve and the black glove.

{FLAT}
```

### ref/bail_expr

첨부한 기준 그림: ref/bail_front, 초상 bail

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the young officer in the attached references.

LAYOUT: exactly 8 heads in a strict grid of 4 columns and 2 rows. Every head is the SAME head in the exact same straight orthographic front view, exact same size, exact same position inside its cell, perfectly symmetrical, no tilt. All hair is completely hidden under a plain tight white cloth cap pulled back to the hairline, so the whole forehead and both complete eyebrows are visible. No goggles, no hat, no monocle, bare neck. Only the eyebrows, eyes and mouth change.

{EXPRESSIONS}

FACE: narrow calm grey-violet eyes, straight thin dark grey eyebrows; same drawing style and same facial features as the reference; long straight nose drawn with one simple line. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/marta_turn

첨부한 기준 그림: 초상 marta, ref/kai_turn

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the old woman in the FIRST attached image. Exact same character and costume design as that image.

{GUIDE}

{LAYOUT4}

{POSE_A}

PROPORTIONS: stylized RPG character about 5.5 heads tall, sturdy and upright, slightly wide shoulders and hips, strong hands and heavy boots.

COSTUME: 63-year-old chief of a courier branch, weathered tanned face with a few clear wrinkles, thick grey eyebrows; grey hair in a rough bun at the back of the crown with a few loose strands; brass goggles with clear lenses pushed up on the forehead on a brown leather strap; a worn dark brown leather postal coat down to just above the knees, wide notched lapels, worn open over a cream shirt with an open collar and a button placket, two columns of brass buttons, visible seams and scuffed edges, a back vent; a wide brown belt with a brass buckle; one broad leather satchel strap with a brass buckle running diagonally from HER LEFT shoulder across the chest to a square leather mail satchel on her right hip; dark grey-brown trousers; tall brown leather boots with folded cuffs and thick soles; her left hand is bare. HER RIGHT ARM (on the left side of the front view) is an old brass prosthetic: two rounded riveted brass shoulder plates, a brass upper arm with a cogwheel, a round elbow joint with a small white pressure gauge, a brass forearm tube with a thin copper pipe, ending NOT in a hand but in a gaslamp lighter's tool: a brass socket with one curved steel hook and a short thin nozzle.

{FLAT}
```

### ref/marta_front

첨부한 기준 그림: ref/marta_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of an old courier chief.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

Arms straight in the same A-pose, her bare left hand fully visible with separated fingers.

{FLAT}
```

### ref/marta_side

첨부한 기준 그림: ref/marta_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of an old courier chief.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

{FLAT}
```

### ref/marta_expr

첨부한 기준 그림: ref/marta_front, 초상 marta

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the old woman in the attached references.

LAYOUT: exactly 8 heads in a strict grid of 4 columns and 2 rows. Every head is the SAME head in the exact same straight orthographic front view, exact same size, exact same position inside its cell, perfectly symmetrical, no tilt. All hair is completely hidden under a plain tight white cloth cap pulled back to the hairline, so the whole forehead and both complete eyebrows are visible. No goggles, no hat, no monocle, bare neck. Only the eyebrows, eyes and mouth change.

{EXPRESSIONS}

FACE: brown-grey eyes, thick grey eyebrows, clear wrinkles beside the eyes, two smile lines from the nose to the mouth and a few forehead lines; same drawing style and same facial features as the reference. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/poppy_turn

첨부한 기준 그림: 초상 poppy, ref/kai_turn

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the little girl in the FIRST attached image. Exact same character and costume design as that image, but redrawn in the ink drawing style of the second image.

{GUIDE}

{LAYOUT4}

{POSE_A}

PROPORTIONS: stylized chibi-like child about 4 heads tall: big head, short body, short sturdy limbs, big boots.

COSTUME: cheerful 8-year-old village girl; bright ginger bob hair with choppy bangs and two short low pigtails tied with dark bands, one small loose curl on top; freckles on the cheeks, olive-green eyes, a happy smile; oversized brass goggles with dark lenses pushed up on the forehead on a leather strap; a mustard yellow work shirt with the sleeves rolled up above the elbows; blue denim overalls with a chest pocket, two shoulder straps with brass buckles, stitched seams, two side pockets and turned-up cuffs; a bright red neckerchief tied at the front of the neck with two short ends; brown leather ankle boots with thick soles and laces; bare hands. One small brass wrench hangs in a loop on her left hip.

{FLAT}
```

### ref/poppy_front

첨부한 기준 그림: ref/poppy_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a little village girl.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

Arms straight in the same A-pose, both bare hands fully visible with separated fingers.

{FLAT}
```

### ref/poppy_side

첨부한 기준 그림: ref/poppy_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a little village girl.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

{FLAT}
```

### ref/poppy_expr

첨부한 기준 그림: ref/poppy_front, 초상 poppy

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the little girl in the attached references.

LAYOUT: exactly 8 heads in a strict grid of 4 columns and 2 rows. Every head is the SAME head in the exact same straight orthographic front view, exact same size, exact same position inside its cell, perfectly symmetrical, no tilt. All hair is completely hidden under a plain tight white cloth cap pulled back to the hairline, so the whole forehead and both complete eyebrows are visible. No goggles, no hat, no monocle, bare neck. Only the eyebrows, eyes and mouth change.

{EXPRESSIONS}

FACE: big round olive-green eyes, thin ginger eyebrows, small freckles over the nose and cheeks, tiny simple nose; same drawing style and same facial features as the first reference. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/shopkeeper_turn

첨부한 기준 그림: 초상 shopkeeper, ref/kai_turn

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the merchant in the FIRST attached image. Exact same character and costume design as that image, but redrawn in the ink drawing style of the second image.

{GUIDE}

{LAYOUT4}

{POSE_A}

PROPORTIONS: stylized RPG character about 5 heads tall: portly middle-aged man with a big round belly, wide shoulders, thick forearms, short sturdy legs.

COSTUME: bald on top with fluffy brown hair around the sides and the back of the head, thick brown eyebrows, a big curled brown handlebar moustache, a jovial shrewd face, a round brass monocle over HIS LEFT eye with a thin chain to his waistcoat; a cream white shirt with a folded collar and the sleeves rolled up above the elbows, bare forearms; a red bow tie; a dark brown waistcoat; over it a beige canvas work apron from the chest down to the knees with stitched edges, held by two leather straps with brass buckles over the shoulders and a leather tie around the waist, a round brass emblem (a gear with a pair of balance scales) on the chest of the apron and one wide pocket with two small tools; dark brown trousers; brown leather shoes with thick soles; bare hands.

{FLAT}
```

### ref/shopkeeper_front

첨부한 기준 그림: ref/shopkeeper_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a portly merchant.

Redraw ONLY the straight FRONT VIEW figure (the first one on the left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

Arms straight in the same A-pose, both bare hands fully visible with separated fingers.

{FLAT}
```

### ref/shopkeeper_side

첨부한 기준 그림: ref/shopkeeper_turn

```text
Create one image, portrait orientation. The attached image is the approved turnaround sheet of a portly merchant.

Redraw ONLY the exact SIDE PROFILE figure (the second one, facing left) as ONE single large full-body figure that fills almost the full height of the image, centered, from hair tip to boot soles with a small margin. {KEEP_ALL}

{FLAT}
```

### ref/shopkeeper_expr

첨부한 기준 그림: ref/shopkeeper_front, 초상 shopkeeper

```text
Create one image: a FACE TEXTURE EXPRESSION SHEET for 3D modeling of the merchant in the attached references.

LAYOUT: exactly 8 heads in a strict grid of 4 columns and 2 rows. Every head is the SAME head in the exact same straight orthographic front view, exact same size, exact same position inside its cell, perfectly symmetrical, no tilt. He is completely bald and clean-shaven in this sheet: NO moustache, no beard, no side hair, no monocle, bare neck, so the whole forehead, both complete eyebrows, the upper lip and the whole mouth are visible. Only the eyebrows, eyes and mouth change.

{EXPRESSIONS}

FACE: small lively brown eyes, thick brown eyebrows, round cheeks, a broad round nose; same drawing style and same facial features as the first reference. The skin is ONE perfectly flat even color with no shading, no blush gradients and no shadow.

{FLAT}
```

### ref/knight_turn

첨부한 기준 그림: 앞서 쓰던 모델의 화면, 초상 knight

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the clockwork knight.

{ROUGH}

{LAYOUT4_M}

POSE: neutral A-pose, standing straight and symmetrical, legs slightly apart, arms held about 25 degrees away from the body, fists loosely closed. It holds NO weapon.

DESIGN: a heavy stout suit of living armour about 4 heads tall with broad shoulders: riveted black-iron plates with worn brass edges; bucket helm with a brass cross, two narrow glowing orange eye slits, a hinged visor with vertical breathing slits and a dark red crest; thick gorget; two overlapping domed pauldrons on each shoulder, brass above black iron, with a small gear boss; layered lames on the upper arms, round brass elbow cups, flared gauntlets with brass rims and black segmented fingers; breastplate with a torn dark red tabard that carries a brass gear emblem and hangs in rags to the knees at the front and at the back; wide belt; black-iron thigh plates, round brass knee cups, greaves and broad armoured boots with brass toe caps; black mechanical gaps between the plates; a big brass wind-up key in the middle of the back.

{FLAT}
```

### ref/knight_axe

첨부한 기준 그림: 초상 knight, ref/knight_turn

```text
Create one image, landscape orientation: an orthographic PROP MODEL SHEET of only the halberd of the clockwork knight in the attached references. Nothing else is drawn.

LAYOUT: one single large halberd lying exactly horizontal, seen exactly from the side, blade head on the right, filling almost the full width of the image.

DESIGN: a long dark red-brown wooden pole with leather wrapping in the middle and a brass spike cap at the left end; a riveted brass socket with a small gear; a long steel spear point; one big broad curved steel axe blade below and a short steel hook spike above; worn, nicked edges.

{FLAT}
```

### ref/carillon_turn

첨부한 기준 그림: 앞서 쓰던 모델의 화면, 초상 grand_carillon

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the giant living bell.

{ROUGH}

{LAYOUT4_M}

POSE: floating upright, symmetrical, both hammer arms hanging down at its sides.

DESIGN: a huge ancient cast-bronze bell with a face: dark aged bronze with green patina streaks, chipped flared rim, two engraved ornament bands with scrolls and unreadable runes, rows of rivets; a big round clock dial face in a thick riveted brass ring on the front of the bell, ivory dial, two keyhole-shaped eyes, clock hands like eyebrows; on the crown a brass collar, black-iron hanging loops and three gears; four striker hammers fanned out behind the top; two long black-iron arms with round screwed brass shoulder and elbow joints, pistons and cables, each ending in a massive black-iron hammer drum with brass rings; a brass pendulum with a gear disc hangs out of the bottom. A long thin black needle is stuck in the crown and drips black ink.

{FLAT}
```

### ref/beetle_turn

첨부한 기준 그림: 앞서 쓰던 모델의 화면, 초상 beetle

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the clockwork rhinoceros beetle.

{ROUGH}

{LAYOUT4_M}

POSE: standing low and horizontal on all six legs like a real beetle, body parallel to the ground, symmetrical.

DESIGN: a heavy six-legged mechanical rhinoceros beetle: two big domed wing cases of riveted hammered brass plates with a few copper repair patches, a raised centre seam and an engraved gear on each case; a separate brass collar plate (pronotum) with one short forward horn; a round head with two glowing emerald-green glass eyes in brass sockets, short black-iron jaws, and one long thick horn that rises from the nose, curves up and back and ends in a sharp bare steel tip with a copper ring; black-iron underside with visible springs; six jointed legs with brass upper plates, round screwed joints, black-iron shins and small claws.

{FLAT}
```

### ref/wisp_turn

첨부한 기준 그림: 앞서 쓰던 모델의 화면, 초상 wisp

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the winged lantern spirit.

{ROUGH}

{LAYOUT4_M}

POSE: floating upright, symmetrical, the two small wings spread to the sides.

DESIGN: a hexagonal ship lantern of aged riveted brass: stepped dome roof with a pierced chimney and a carrying ring, six curved brass bars with small pointed-arch tracery at the top of every glass pane, a stepped base with a round knob, tiny screws and engraved lines; the glass panes are EMPTY and dark (no flame, no face); one small gear and three to four overlapping copper feathers form a wing at each side. No orbit rings in this drawing.

{FLAT}
```

### ref/moth_turn

첨부한 기준 그림: 앞서 쓰던 모델의 화면, 초상 prism_moth

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of the clockwork moth, WITHOUT its wings.

{ROUGH}

{LAYOUT4_M}

POSE: floating upright, symmetrical, small arms folded in front of the chest. The four wings are NOT drawn at all, only their small round brass wing joints on the back are visible, so the whole body is visible.

DESIGN: round ivory-coloured metal head plates with two big round dark lens eyes in thick riveted brass rings, two thin feathery black-iron antennae with small curled tips, a fluffy collar made of overlapping ivory petals, a brass chest with a purple gem in a setting and visible small gears, four thin jointed brass arms with tiny claws, a fat striped abdomen of five overlapping brass rings that gets thinner towards a pointed tip and curves slightly forward.

{FLAT}
```

### ref/tortoise_turn

첨부한 기준 그림: 초상 strongbox_tortoise, 앞서 쓰던 모델의 화면

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of a mechanical strongbox tortoise.

The FIRST attached image is the finished character art: the design, the shapes, the materials, the ornaments and the friendly personality must match it. The SECOND attached image shows the rough 3D blockout of the same creature: take only the overall size, the four standing legs and the position of the head from it, NOT the box shape: the shell is the round dome of the first image.

{LAYOUT4_K}

POSE: standing on all four short thick legs, head stretched a little forward at half height, body symmetrical. It holds nothing. No smoke.

DESIGN: a heavy tortoise whose high domed shell is a round bank safe: riveted black-iron shell plates, broad brass bands with engraved scroll ornaments, a thick wavy brass rim along the lower edge, a brass fleur-de-lis finial on top; a big round brass combination dial with a ticked ring is set in the front of the shell above the head; on each flank a thick iron-and-brass hinge with a round pin; at the back a brass keyhole plate and a short stubby iron tail. The head is smooth dark steel with a blunt beak, riveted cheek plates and two sad glowing amber eyes; a short segmented neck; four thick legs of dark steel plates with rivets, brass ankle rings and blunt claws; a cream-coloured segmented belly plate.

{INKED}

{FLAT}
```

### ref/toad_turn

첨부한 기준 그림: 초상 bellows_toad, 앞서 쓰던 모델의 화면

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of a friendly clockwork frog automaton whose body is an accordion bellows.

The FIRST attached image is the finished character art: the design, the shapes, the materials, the ornaments and the friendly personality must match it. The SECOND attached image shows the rough 3D blockout of the same creature: take the overall size and the arrangement of its parts from it.

{LAYOUT4_K}

POSE: sitting low on its four short legs like a real frog, body symmetrical, looking straight ahead, the round copper horn of its mouth pointing straight forward.

DESIGN: a heavy wide clockwork frog about as high as it is wide. The body is one big round accordion bellows of dark red-brown leather with deep horizontal folds, held in a cage of riveted brass straps: a front hoop, one strap over each flank and a rear hoop. A broad brass head plate lies over the front top of the body; on it stand two big round pressure-gauge eyes in thick riveted brass housings, ivory dials with a thin red needle and half-closed brass eyelids. The mouth is a short wide round copper horn, like the bell of a tuba, with a rolled rim and a dark inside. On the back: a small vented brass box, a brass filler cap and a small valve wheel on a pipe. Four short stout brass legs with round screwed joints; every foot has three round brass toes with black rubber between them.

{INKED}

{FLAT}
```

### ref/golem_turn

첨부한 기준 그림: 초상 golem, 앞서 쓰던 모델의 화면

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of a giant furnace golem.

The FIRST attached image is the finished character art: the design, the shapes, the materials, the ornaments and the friendly personality must match it. The SECOND attached image shows the rough 3D blockout of the same creature: take the pose, the proportions and the arrangement of its parts from it.

{LAYOUT4_K}

POSE: neutral standing pose, legs slightly apart, arms hanging a little away from the body, big fists loosely closed, symmetrical except for the chimney. No smoke, no sparks.

DESIGN: a huge broad-shouldered automaton built like a locomotive boiler: riveted black-iron body with worn brass bands; a round furnace door with thick bars in the middle of the chest, a brass ring with screws around it, orange fire behind the bars; a tiny domed helmet head with a narrow glowing eye slit sunk between the shoulders; two enormous round shoulder shells of hammered brass and black iron; thick pistoned upper arms, massive forearm gauntlets with brass rims and small glowing vent slits, giant black-iron fists with square knuckles; a short waist with a brass belt; short heavy legs with round brass knee bolts and wide riveted iron boots with brass toe caps; a thick chimney with a brass collar behind HIS LEFT shoulder, a copper water tank and pipes on the back, small pressure gauges on the chest.

{INKED}

{FLAT}
```

### ref/pippe_turn

첨부한 기준 그림: 초상 pippe, 앞서 쓰던 모델의 화면

```text
Create one image: a professional 3D-modeling TURNAROUND SHEET (orthographic model sheet) of a living upright pipe organ with a friendly face.

The FIRST attached image is the finished character art: the design, the shapes, the materials, the ornaments and the friendly personality must match it. The SECOND attached image shows the rough 3D blockout of the same creature: take the overall size and the arrangement of its parts from it.

{LAYOUT4_K}

POSE: standing still, symmetrical. No smoke.

DESIGN: an old upright parlour organ of dark carved walnut wood that is alive. The upper case is the head: a gently rounded front with two round rose-window eyes of glowing warm yellow glass with thin tracery, small carved brass eyebrows and a brass ornament on the forehead; below the eyes a curved keyboard with ivory and black keys between two wooden lips forms a wide smiling mouth. Behind the head rises a fan of nine to eleven brass organ pipes with flue mouths and small engravings, the middle ones longest. Carved wooden volutes and rounded shoulders with brass edging at both sides. The lower case is a panelled walnut cabinet with brass scrollwork inlays, small brass knobs, a row of short wooden foot pedals sticks out at the bottom front, and the whole organ stands on four round brass ball feet. The back is a plain planked wooden wall with brass braces, a leather bellows and one gear.

{INKED}

{FLAT}
```
