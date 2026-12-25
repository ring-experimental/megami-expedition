# 2D 에셋 제작 가이드 & 프롬프트

게임에 쓰는 2D 그림의 **목록 · 용도 · 규격**과, 첫 버전에서 남은 그림의 프롬프트입니다.
2026년 12월에 초상, 컷인, 아이콘, 하늘, 스틸 등 85장을 **잉크 그림체**로 새로 그렸습니다. 새 그림의 프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md)에 있습니다.

파일을 `public/art/` 아래 정해진 이름으로 넣기만 하면 게임에 바로 반영됩니다(개발 서버가 자동 새로고침). `.png`와 `.webp`를 모두 인식하고 대소문자는 가리지 않습니다. 같은 이름이 둘이면 `.png`를 먼저 쓰니 옛 파일은 지우세요. 없는 파일은 이니셜이나 이모지, 선 그림으로 표시됩니다(`scene/`만은 꼭 있어야 합니다).

그림은 모두 외부 이미지 모델로 만든 AI 생성 이미지입니다.

---

## 0. 전체 목록

### 새 잉크 그림체 (프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md))

| 파일 (`public/art/…`) | 개수 | 게임 어디에 나오나 | 크기 |
|---|---|---|---|
| `portraits/{kai, lyra, bail, marta}.webp`, `kai_serious`, `lyra_worried` | 6 | 전투 파티 카드 · 턴 순서 · 필드 대화 · 메뉴 | 600×800 |
| `portraits/{poppy, shopkeeper, pippe, verdi}.webp` | 4 | 필드 대화 | 600×800 |
| `portraits/{cograt, slime, wisp, beetle, knight, golem, prism_moth, bellows_toad, strongbox_tortoise, grand_carillon}.webp` + `_happy`, `_angry` | 30 | 전투 파티 카드 · 턴 순서 · 필드 대화 · 메뉴 · 협상 대화창과 반응 표정 · 도감 · 컷인(`_angry`) | 600×800 |
| `portraits/system.webp` | 1 | 지금은 나오는 화면이 없음(「시스템」 안내문은 초상 없이 뜸) | 600×800 |
| `portraits/cutin_{kai, lyra}.webp` | 2 | 기술과 COUNTER의 컷인 띠 | 1200×515 |
| `icons/cmd_{attack, skill, talk, item, flee, link}.webp` | 6 | 커맨드 링과 목록. 흰 모양만 쓰고 색은 게임이 칠함 | 160×160 |
| `icons/item_{tonic, hi_tonic, capsule, heart, crystal, gears}.webp` | 6 | 아이템 메뉴 · 소지품 · 전리품 · 기어 표시 | 160×160 |
| `icons/el_{phys, fire, frost, volt, aether}.webp` | 5 | 기술의 속성 · 약점과 내성 | 160×160 |
| `icons/st_{atkUp, defUp, haste, guard, burn, atkDown, enraged, overheat}.webp` | 8 | 상태 효과(약 15px, [§4-4](#4-4-상태-아이콘--st_webp-8개)) | 160×160 |
| `ui/ink_band.webp` | 1 | 컷인과 홀드업 뒤를 가로지르는 붓 획 | 1600×420 |
| `ui/ink_splat.webp` | 1 | PARRY · WEAK · BREAK 글자 뒤 얼룩, 전투 진입 연출 | 768×768 |
| `ui/feather.webp` | 1 | 영입 성공 때 떨어지는 여신의 깃털 | 201×640 |
| `ui/key_art.webp` | 1 | 로딩 화면 | 1600×1012 |
| `stills/{accident, canal, noon, silent}.webp` | 4 | 챕터 1의 이야기 스틸(화면 전체) | 1600×900 |
| `scene/sky_{dawn, noon, storm}.webp` | 3 | 3D 하늘 | 1800×864 |
| `scene/{tex_grass, tex_dirt}.webp` | 2 | 3D 땅의 무늬 | 1024×1024 |
| `scene/dec_{floor, belfry, clock, wing}.webp` | 4 | 전투 바닥의 문양, 종루 바닥, 탑의 문자판, 프리즘 나방의 날개 | 1024×1024, 768×768 |

### 첫 버전에서 남은 그림 (프롬프트는 이 문서)

그대로 쓰는 것 넷입니다. 다시 그릴 때는 [§1](#1-공통-규칙)의 새 그림체로 맞추세요.

| 파일 (`public/art/…`) | 개수 | 게임 어디에 나오나 | 프롬프트 |
|---|---|---|---|
| `ui/logo.png` | 1 | 타이틀 화면 | §2 |
| `ui/gear_ring.png` | 1 | 전투 커맨드 톱니 링(회전함) | §7-2 |
| `ui/target_blade.png` | 1 | 대상 선택 때 적 머리 위에 꽂히는 칼날 | §7-5 |
| `ui/ink_texture.png` | 1 | 먹색 패널 전체의 잉크 결(타일 반복) | §7-6 |

`portraits/cutin_{beetle, cograt, golem, knight, slime, wisp}.png` 6장은 저장소에 남아 있지만 쓰지 않습니다. 기령의 컷인에는 새 초상의 `_angry`가 나옵니다.

---

## 1. 공통 규칙

### 아트 디렉션
- **잉크 그림체.** 굵기가 변하는 검은 붓선, 넓게 눌러 칠한 검은 그림자, 평평한 셀 채색에 회화풍 하이라이트 몇 군데. 3D 모델도 같은 규칙(먹 외곽선 + 두 단계 음영)으로 그리므로 2D와 3D가 한 그림처럼 보여야 합니다.
- **색은 좁게.** 먹색, 오래된 황동, 따뜻한 뼈색에 대상의 고유색 하나를 더합니다.
- **빛은 하나.** 왼쪽 위의 따뜻한 금빛, 그리고 대상을 배경에서 떼어 놓는 가는 황동빛 테두리.
- 프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md#되풀이되는-문단)의 문단(`{INK}` `{MATCH}` `{BG}` `{FRAME_H}` `{FRAME_C}` `{NEG}`)을 그대로 넣어 씁니다. 3D 모델이 있는 대상은 `{MATCH}` 대신 `{SHEET}`를 쓰고 모델의 [도면](ART_PROMPTS.md#인물-모델의-도면)을 첫째로 첨부합니다. 이 문서에 남은 옛 프롬프트에서는 **무엇을 그리는지(생김새, 성격)만** 가져오고 화풍, 배경, 비율은 새 문단으로 바꾸세요.
- 기준 그림으로 `portraits/kai.webp`를 첨부하면 그림체가 잘 맞습니다. 이미 있는 인물은 그 인물의 초상도 함께 첨부합니다.

### 해상도 · 배경
| 종류 | 비율 | 저장 크기 | 배경 |
|---|---|---|---|
| 초상 | 3:4 | 600×800 | 거의 먹색에 가까운 짙은 갈색(`#16120d`) + 대상 뒤의 어두운 황동빛. **불투명** |
| 컷인(카이, 리라) | 21:9 | 가로 1200 | 불투명, 먹 바탕에 금빛과 뼈색의 사선 붓 획 |
| 스틸 | 16:9 | 1600×900 | 불투명, 뼈색 종이 |
| 아이콘 | 여섯 개(3:2)나 여덟 개(16:9)를 한 판에 | 160×160 | 검은 바탕으로 받으면 `tools/process-art.mjs`가 투명하게 뺌 |
| 로고 | 16:7 | 가로 1600 이하 | 투명 |

### 구도 규칙 (중요)
- **초상은 사선 창(평행사변형)으로 잘립니다.** 파티 카드, 턴 순서, 대화창, 도감이 같은 그림을 다른 크기로 자릅니다. 얼굴이 그림의 어디에 있는지는 `src/ui/art.ts`의 `FACE`에 `[가로, 세로, 확대]`로 적어 두고, 틀이 그 자리를 가운데에 맞춥니다. 여기 없는 초상은 투명한 정사각 그림으로 보고 틀을 꽉 채웁니다.
- 모든 초상은 **3/4 각도로 화면 오른쪽을 향하게** 통일합니다(대화창과 파티 카드가 왼쪽에 있어서 시선이 화면 중앙을 향함).
- **아이콘은 15~22px로 줄어듭니다.** 큰 실루엣 하나, 두꺼운 외곽선, 강한 대비. 글자·잔디테일·테두리 프레임 금지. 결과물을 축소해 24px에서 무엇인지 알아볼 수 있는지 꼭 확인하세요.

### 일관성 팁
1. 아이콘은 **종류별로 한 판에 묶어서** 받은 뒤 잘라내면 그림체가 맞습니다.
2. 표정은 새로 그리지 말고 **기본 초상을 첨부해 표정만 바꾸라고** 하세요("Change only the expression and mood").
3. 받은 그림에 서명, 글자, 워터마크가 없는지 확인합니다.

---

## 2. 타이틀 로고 — `ui/logo.png`

**어떤 이미지인가:** 타이틀 화면 정중앙에 뜨는 게임 제목 로고. 뒤에는 밝은 하늘과 초록 들판(3D)이 천천히 돌아가므로 **어두운 외곽선 + 그림자**로 어떤 배경에서도 읽혀야 합니다.
- 글자: `MEGAMI` (윗줄, 자간 넓게) / `EXPEDITION` (아랫줄, 더 크게). 고전 로마체 대문자(게임 UI 폰트 *Cinzel*과 같은 계열).
- 재질: 광택 나는 놋쇠를 새긴 듯한 금속 글자, 리벳, 베벨.
- 장식: 글자 뒤로 반쯤 보이는 커다란 톱니바퀴 링, 위쪽 중앙에 빛나는 시안색 에테르 결정과 은은한 후광(Megami = 여신), 가장자리에 하얀 증기 몇 가닥.
- **한글 부제(「증기와 에테르의 원정대」)는 넣지 마세요.** 게임이 로고 아래에 HTML로 따로 표시합니다.

```
Video game title logo. A wordmark that reads exactly "MEGAMI EXPEDITION" set in two lines: "MEGAMI" on top with wide letter spacing, "EXPEDITION" below and larger. Bold classical Roman serif capitals in the style of Cinzel ExtraBold, forged from polished engraved brass with beveled edges, small rivets and a warm gold gradient, thick dark bronze outline and a soft drop shadow so it stays legible over a bright sky and green fields. Behind the letters, a large thin brass cogwheel ring is partially visible. At the top center, a small glowing cyan aether crystal radiates a faint goddess-like halo of light rays. A few wisps of white steam curl around the edges. Steampunk fantasy, elegant and heroic, centered symmetrical composition, wide horizontal format 16:7, isolated on a transparent background. No other text, no subtitle, no watermark.
```

**글자가 깨질 때:** 글자 없이 엠블럼만 생성한 뒤(`...Do not include any lettering; leave a wide empty band in the middle for a title.`), 포토샵/피그마에서 *Cinzel ExtraBold* 글꼴에 금색 그라데이션 + 베벨 + 어두운 외곽선을 넣어 합성하는 것이 가장 확실합니다.

---

## 3. 캐릭터 초상화 — `portraits/<id>`

초상은 모두 새 그림입니다. 프롬프트는 [인물](ART_PROMPTS.md#인물)과 [기령](ART_PROMPTS.md#기령)에 있습니다. 새 인물을 더할 때 지킬 것은 셋입니다.

- **생김새는 3D 모델과 같게.** 도면(`ref/<이름>_turn` 또는 `_front`)과 그림체 기준이 될 초상 한 장을 함께 첨부합니다. 골렘, 두꺼비, 거북, 피페, 포피, 상점 주인을 이렇게 그렸습니다.
- **방향을 못 박기.** 도면의 3/4 그림이 왼쪽을 보고 있으면 초상도 왼쪽을 향해 나옵니다. `{RIGHT}` 문단을 넣으면 바로잡힙니다.
- **머리가 작은 대상은 특징까지.** 골렘은 머리와 가슴의 화로, 거북은 머리와 문자판이 함께 보이게 `FACE`의 자리를 둘 사이에 잡았습니다.

---

## 4. 아이콘 — `icons/<종류>_<id>`

아이콘은 모두 새 그림입니다. 프롬프트는 [화면 장식과 아이콘](ART_PROMPTS.md#화면-장식과-아이콘)에 있습니다.

### 4-4. 상태 아이콘 — `st_*.webp` (8개)
아군 카드와 적 HP바 아래에 남은 턴 수와 함께 **약 15px**로 표시됩니다. 가장 작으니 **실루엣 하나 + 강한 색**이 전부여야 합니다. 첫 버전의 둥근 메달 테두리는 이 크기에서 그림을 가려 없앴습니다. 이로운 효과인지 해로운 효과인지는 옆의 **턴 수 색**(금색, 진홍)이 알려 줍니다.

| 파일 | 상태 | 효과 | 심볼 / 색 |
|---|---|---|---|
| `st_atkUp` | 공격↑ | 공격력 1.3배 | 칼 + 굵은 위쪽 화살표 / 주홍 |
| `st_defUp` | 방어↑ | 받는 피해 감소 | 방패 + 위쪽 화살표 / 파랑 |
| `st_haste` | 가속 | 속도 1.5배 | 날개 달린 회중시계 / 초록 |
| `st_guard` | 도발 | 적의 공격을 끌어모음 | 한가운데 붉은 과녁이 그려진 단단한 방패 / 금색 |
| `st_burn` | 화상 | 턴마다 HP 감소 | 날름거리는 불꽃 / 주황-빨강 |
| `st_atkDown` | 공격↓ | 공격력 감소 | 부러진 칼 + 아래쪽 화살표 / 탁한 보라 |
| `st_enraged` | 격노 | 협상 실패로 화난 적, 공격력↑ | 만화식 분노 마크(💢) + 김 / 빨강 |
| `st_overheat` | 과열 | 카이의 열압이 가득 참. 공격력 1.35배, 턴마다 HP 감소 | 바늘이 붉은 칸에 닿은 압력계 + 아지랑이 / 주황 |

> 파일명 대소문자는 구분하지 않습니다 (`st_atkUp` / `st_atkup` 모두 인식).

---

## 5. 시스템 문장 — `portraits/system.webp`

협상을 안내하는 「시스템」의 문장(황동 톱니바퀴 가운데에 빛나는 시안색 에테르 눈)입니다. 지금 화면에서는 시스템 안내문이 초상 없이 뜨므로 **나오는 곳이 없습니다**. 다시 쓸 때를 위해 그림체만 맞춰 두었습니다([프롬프트](ART_PROMPTS.md#system)).

---

## 6. 협상 표정 변형 — `portraits/<몬스터>_happy`, `_angry`

여신전생식 협상에서 **좋아하는 대답을 하면 happy, 싫어하는 대답·거절·격노 시 angry** 초상화로 바뀝니다. `_angry`는 적의 턴 순서 칸과 컷인에도, `_happy`는 영입한 기령의 도감에도 나옵니다. 파일이 없으면 기본 초상화를 씁니다. 지금은 기령 열 종이 모두 두 표정을 갖고 있습니다([프롬프트](ART_PROMPTS.md#기령)).

**만드는 법:** 새로 생성하지 말고, 완성된 기본 초상화를 첨부한 뒤 `{MOOD}` 문단에 바꿀 표정과 효과만 이어 적습니다. 몸짓이 바뀌어 얼굴 자리가 움직이면 `FACE`에 `<id>_angry`처럼 따로 적습니다.

---

## 7. 전투 UI 에셋 (UI 바이블 기반) — `ui/*`, `portraits/cutin_*`

전투 화면은 [UI 바이블](ui/UI_BIBLE.md)에 따라 만들었습니다. 이 절의 그림이 없으면 CSS/SVG 대체물이 보이고, 파일을 넣으면 그 자리를 바로 대신합니다. 컷인 잉크 띠(`ink_band`), 잉크 얼룩(`ink_splat`), 깃털(`feather`)은 [새 그림](ART_PROMPTS.md#화면-장식과-아이콘)으로 바뀌었습니다.

### 7-0. 이 절의 공통 규칙
- **색은 딱 두 가지: 먹색(`#0b0907`) + 황금(`#d4a83a` ~ `#f2c94c`).** 시안·보라 마법광은 UI 프레임에 쓰지 않습니다. 진홍(`#c8283a`)은 적·위험 표시에만 씁니다.
- **재질 언어:** 상시 UI는 정밀한 **황동 기계**(톱니, 눈금, 리벳), 순간 연출은 깃펜의 **잉크**(날카로운 붓 획, 튀는 방울)입니다. 한 그림에 두 언어를 섞지 마세요.
- **글자 금지.** 모든 글자는 게임이 서체로 따로 그립니다.
- **배경 투명 필수.** 붓 획과 얼룩은 "흰 획, 검은 바탕"으로 받으면 `tools/process-art.mjs`가 밝기를 투명도로 바꾸고 먹색을 입힙니다.
- **기울기:** 화면의 기본 사선은 오른쪽 위로 6° 정도 올라가는 각도입니다. 게임이 돌려 놓으니 그림은 **수평·정면으로** 그립니다(컷인 초상만 예외).

### 7-1. 컷인 — `portraits/cutin_<id>`
**카이와 리라**는 화면을 가로지르는 띠를 채우는 **가로로 긴 얼굴 클로즈업**(21:9)입니다. 눈이 그림의 가운데 높이에 오고, 시선은 오른쪽(기술명 방향)을 향합니다. 프롬프트는 [`cut_kai`, `cut_lyra`](ART_PROMPTS.md#cut_kai)에 있습니다.
**기령**은 초상의 `_angry`를 띠에 넣습니다.

### 7-2. 톱니 링 (★1) — `ui/gear_ring.png`
**어디에:** 아군 차례에 캐릭터 옆에 뜨는 커맨드 링의 본체. 명령을 고를 때마다 **한 칸씩 회전**하고, 가운데 구멍 위에 게임이 AP 숫자와 눈금을 그립니다.
**주의:** 회전하므로 **빛 방향이 드러나지 않게**(고른 조명, 하이라이트는 원을 따라 균일하게). 정확히 원형·정중앙, **가운데 지름의 약 58%는 투명한 구멍**. 이빨은 12~16개.
**생성/저장:** 1024×1024 생성 → 512×512 저장.
```
A single ornate brass cogwheel ring seen perfectly flat from the front, for a game UI, isolated on a transparent background. Exactly circular and centered, 14 evenly spaced sharp teeth around the outside, a wide empty circular hole in the middle about 58% of the diameter (fully transparent). Engraved fine clock-dial tick marks running around the inner rim, a few rivets, subtle filigree etching. Polished warm brass and gold (#d4a83a to #f2c94c) with a thin dark ink-black outline, even soft lighting with no directional shadow so it can rotate freely, crisp clean edges, high contrast. Flat orthographic view, no perspective, no text, no background.
```

### 7-5. 대상 칼날 표식 (★2) — `ui/target_blade.png`
**어디에:** 공격 대상을 고를 때 선택된 적 머리 위에 꽂히는 작은 단검. 게임이 14° 기울여 그립니다.
**구도:** **세로로 곧게, 칼끝이 아래**. 짧은 십자 손잡이, 황금 칼날, 두꺼운 먹색 외곽선. 26×54px로 줄어도 형태가 보이게 단순하게.
**생성/저장:** 512×1024 생성 → 128×256 저장, 투명.
```
A small stylized dagger icon for a game target marker, pointing straight down, vertical and centered, simple bold silhouette: short cross-shaped brass hilt at the top, a sharp polished gold blade (#f2c94c) tapering to a point at the bottom, a thick black ink outline around everything, a single crisp highlight line down the blade. Flat game UI icon style, high contrast, readable when shrunk to 26x54 pixels, transparent background, no text, no shadow.
```

### 7-6. 잉크 결 텍스처 (★3) — `ui/ink_texture.png`
**어디에:** 커맨드 칼날, 파티 카드, 설명 띠 같은 **모든 먹색 패널**의 바탕에 반복해서 깔립니다. 거의 검은색이어야 글자가 읽힙니다.
**주의:** **이음매 없는(seamless) 타일.** 밝기 차이는 아주 작게(검정 `#0b0907` ~ 짙은 갈색 `#1c160f` 사이).
**생성/저장:** 1024×1024 → 256×256 저장, 불투명.
```
Seamless tileable texture of dried black sumi ink on handmade paper, very dark (between #0b0907 and #1c160f), subtle brush streaks and fine paper fibre grain, very low contrast so text on top stays readable, no visible seams, no spots brighter than dark brown, flat lighting, square 1:1, no text, no objects.
```

---

## 8. 적용 체크리스트

1. **변환**: 원화를 `art-src/`에 넣고 `npm run art`를 돌리면 크기와 형식을 맞춰 줍니다([방법](ART_PROMPTS.md#그림을-바꾸려면)). 직접 만들 때는 §1의 크기로 줄여 webp(품질 86쯤)로 저장합니다.
2. **축소 테스트**: 아이콘은 24px, 상태 아이콘은 16px로 줄여 보고 무엇인지 구분되는지 확인합니다.
3. **얼굴 자리**: 초상을 새로 넣거나 구도가 바뀌면 `src/ui/art.ts`의 `FACE`를 고치고, 파티 카드 · 턴 순서 · 필드 대화 · 협상 · 도감에서 얼굴이 잘리지 않는지 봅니다.
4. **옛 파일 삭제**: 같은 이름의 `.png`가 남아 있으면 그쪽이 먼저 쓰입니다.
5. **목록 갱신**: 이 문서 §0의 표를 고칩니다. 새 그림의 프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md)에 적습니다.
