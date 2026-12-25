# 에셋의 출처와 대응표

2026년 12월에 그림, 모델, 리깅을 새 잉크 그림체로 바꿨습니다. 이 문서는 무엇이 무엇으로 바뀌었는지, 어디서 온 것인지, 어떻게 다시 만드는지를 적습니다. 그림의 프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md)에 있습니다.

| 종류 | 자리 | 만든 방법 | 라이선스 |
| --- | --- | --- | --- |
| 배경 소품 | `public/models` | Poly Haven과 Poly Pizza의 모델을 고침 | CC0 ([표](#배경-소품의-출처)) |
| 인물, 기령, 무기 | `public/heroes` | 이 프로젝트에서 만듦 ([인물 모델](#인물-모델)) | 프로젝트의 것 |
| 첫 버전에서 남은 소품 | `public/models`의 `props.glb` `props2.glb` | Blender 스크립트로 만듦 ([목록](#첫-버전에서-남은-소품)) | 프로젝트의 것 |
| 그림 | `public/art` | AI로 생성 ([출처와 프롬프트](ART_PROMPTS.md)) | AI 생성 이미지 |

## 무엇이 무엇으로 바뀌었나

### 인물과 기령

첫 버전은 하나하나가 GLB였고 뼈대의 이름을 보고 움직였습니다. 지금은 모델마다 전용 뼈대와 자세가 있습니다(`src/models`). 이름과 크기를 잇는 곳은 `src/core/assets.ts`의 `ACTORS`입니다.

| 게임의 id | 첫 버전 (`public/models`) | 지금 (`public/heroes`) | 자세와 몸짓 (`src/models`) |
| --- | --- | --- | --- |
| `kai` | `kai.glb` | `kai.glb` `kai_sword.glb` | `heroes.ts`의 `Kai` |
| `lyra` | `lyra.glb` | `lyra.glb` `lyra_staff.glb` | `heroes.ts`의 `Lyra` |
| `cograt` (티크, 야생 톱니쥐) | `cograt.glb` | `tick.glb` | `creatures.ts`의 `CogRat` |
| `slime` (보일러 젤리) | `slime.glb` | `slime.glb` | `creatures.ts`의 `Jelly` |
| `wisp` (램프 위스프) | `wisp.glb` | `wisp.glb` | `creatures.ts`의 `Wisp` |
| `beetle` (놋쇠 딱정벌레) | `beetle.glb` | `beetle.glb` | `creatures.ts`의 `Beetle` |
| `prism_moth` (프리즘 나방) | `prism_moth.glb` | `moth.glb` | `creatures.ts`의 `Moth` |
| `knight` (태엽 기사) | `knight.glb` | `knight.glb` `knight_axe.glb` | `creatures.ts`의 `Knight` |
| `bellows_toad` (풀무 두꺼비) | `bellows_toad.glb` | `toad.glb` | `toad.ts` |
| `strongbox_tortoise` (금고 거북) | `strongbox_tortoise.glb` | `tortoise.glb` | `tortoise.ts` |
| `golem` (증기 골렘) | `golem.glb` | `golem.glb` | `golem.ts` |
| `grand_carillon` (그란 카리용) | `grand_carillon.glb` | `carillon.glb` | `creatures.ts`의 `Carillon` |
| `npc_bail` (바일) | `npc_bail.glb` | `bail.glb` | `heroes.ts`의 `Bail` |
| `npc_marta` (마르타) | `npc_marta.glb` | `marta.glb` | `heroes.ts`의 `Villager`와 `MARTA` |
| `npc_poppy` (포피) | `npc_poppy.glb` | `poppy.glb` | `heroes.ts`의 `Villager`와 `POPPY` |
| `npc_shopkeeper` (상점 주인) | `npc_shopkeeper.glb` | `keeper.glb` | `heroes.ts`의 `Villager`와 `KEEPER` |
| `npc_verdi` (베르디) | `wisp.glb` | `wisp.glb` | `verdi.ts` |
| `prop_organ` (피페) | `props2.glb`의 조각 | `pippe.glb` | `pippe.ts` |

### 배경

첫 버전의 소품은 `props.glb` 하나에 들어 있었습니다. 지금은 `src/models/props.ts`가 새 GLB의 조각으로 조립합니다. 지역 데이터(`src/data/zones`)가 쓰는 이름은 그대로입니다.

| 게임의 이름 | 지금 쓰는 모델 |
| --- | --- |
| `prop_lamp` | `lamp.glb` |
| `prop_rest` | `rest.glb` |
| `prop_chest` | `chest.glb` |
| `prop_crate` `prop_barrel` | `crates.glb` |
| `prop_fence` `prop_signpost` | `wood.glb` |
| `prop_pipe` | `pipes.glb` |
| `prop_crystal` | `crystals.glb` |
| `prop_rock_a` `prop_rock_b` | `rocks.glb` |
| `prop_tree` `prop_tree_b` `prop_bush` | `tree_a.glb` `tree_b.glb` `tree_c.glb` |
| `prop_clocktower` | `tower.glb` |
| 전투 아레나 (`arena.glb`) | `src/battle/stage.ts`의 무대 다섯 곳: 평원, 결정 숲, 굴뚝, 기관실, 종루 (`belfry.glb` `watch.glb`와 위의 소품) |

### 그림

첫 버전의 PNG 가운데 새 그림이 있는 것을 바꿨습니다. 새 그림은 모두 webp입니다. 파일마다의 표는 [2D_ASSET_PROMPTS.md](2D_ASSET_PROMPTS.md)에 있습니다.

## 첫 버전에서 남은 소품

짝이 되는 새 모델이 없어 모양을 그대로 쓰는 것입니다. 불러올 때 재질과 외곽선을 새 그림체로 바꿔 그립니다(`src/gfx/convert.ts`, `src/core/assets.ts`의 `KEPT`).

| 파일 | 내용 |
| --- | --- |
| `props.glb` | 비행선, 톱니 기념비, 배관 아치, 배기구 |
| `props2.glb` | 기관차 칸나, 집, 굴뚝, 구동축, 못판 |

모양은 `tools/blender`의 스크립트가 만들고(`npm run models:blender`), 규약은 [ASSET_SPEC.md](../tools/blender/ASSET_SPEC.md)에 있습니다.

색 하나로 칠해져 있던 면에는 벽돌, 나뭇결, 너와, 회벽, 돌, 이끼, 천의 무늬를 입혔습니다. 어느 재질에 어느 무늬를 쓸지는 `src/gfx/tiles.ts`에서 정합니다. 무늬 그림 `tiles.webp`는 내려받거나 AI로 만든 것이 아니라 `tools/models/tiles.py`가 계산해서 그린 것입니다. 고친 뒤에는 이 명령으로 다시 만듭니다(Blender 5.2 필요).

```bash
node tools/models/tiles.mjs
```

## 배경 소품의 출처

배경 소품은 [Poly Haven](https://polyhaven.com)과 [Poly Pizza](https://poly.pizza)의 무료 에셋을 게임에 맞게 고친 것입니다. 쓴 원본은 모두 **CC0**(퍼블릭 도메인)이라 상업적으로 쓰거나 고쳐도 되고 표기할 의무도 없습니다. 만든 사람은 감사의 뜻으로 적어 둡니다.

| 게임 속 소품 | 원본 | 만든 사람 |
| --- | --- | --- |
| 가스등 | [Street Lamp 01](https://polyhaven.com/a/street_lamp_01) | Josh Dean |
| 휴식 지점에 걸린 등, 종루의 등 | [Lantern 01](https://polyhaven.com/a/Lantern_01) | Rajil Jose Macatangay |
| 휴식 지점의 돌 받침 | [Stone Fire Pit](https://polyhaven.com/a/stone_fire_pit) | Sebastian Platen |
| 보물상자 | [Treasure Chest](https://polyhaven.com/a/treasure_chest) | Rico Cilliers |
| 나무 상자 | [Wooden Crate 01](https://polyhaven.com/a/wooden_crate_01), [02](https://polyhaven.com/a/wooden_crate_02) | James Ray Cock, Jurita Burger |
| 술통 | [Wine Barrel 01](https://polyhaven.com/a/wine_barrel_01) | James Ray Cock |
| 울타리, 이정표, 배관 받침, 종루의 대들보 | [Modular Wooden Pier](https://polyhaven.com/a/modular_wooden_pier) | Rico Cilliers |
| 배관, 탑의 구리관 | [Modular Industrial Pipes 01](https://polyhaven.com/a/modular_industrial_pipes_01) | Jorge Camacho |
| 평원 전투 무대에 묻힌 거대한 회중시계 | [Pocket Watch](https://polyhaven.com/a/pocket_watch) | PierreB3D |
| 〃 (무늬 있는 것) | [Vintage Pocket Watch](https://polyhaven.com/a/vintage_pocket_watch) | Tal Swicegood |
| 바위 여섯 가지 | [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen |
| 나무 (큰 것 둘), 덤불 | [Island Tree 01](https://polyhaven.com/a/island_tree_01), [02](https://polyhaven.com/a/island_tree_02) | Rob Tuytel, Rico Cilliers |
| 나무 (작은 것), 덤불 | [Tree Small 02](https://polyhaven.com/a/tree_small_02) | Rico Cilliers |
| 시계탑의 기단과 정문, 종루 무대 | [Modular Fort 01](https://polyhaven.com/a/modular_fort_01) | Rico Cilliers |
| 시계탑의 몸통, 창, 돌림띠 | [Modular Factory Facade](https://polyhaven.com/a/modular_factory_facade) | James Ray Cock |
| 시계탑의 벽 무늬 | [Large Sandstone Blocks 01](https://polyhaven.com/a/large_sandstone_blocks_01) | Rob Tuytel |
| 시계탑의 지붕 무늬 | [Roof Slates 03](https://polyhaven.com/a/roof_slates_03) | Rob Tuytel |
| 시계탑의 비계 | [Modular Fire Escape](https://polyhaven.com/a/modular_fire_escape) | Juniix |
| 시계탑의 문 | [Large Castle Door](https://polyhaven.com/a/large_castle_door) | Tina |
| 큰 톱니와 휴식 지점 기둥의 금속 무늬, 첫 버전 모델에 입힌 금속 무늬 | [Metal Plate 02](https://polyhaven.com/a/metal_plate_02) | Rob Tuytel |
| 노래하는 결정 | [nyCeR6poJX](https://poly.pizza/m/nyCeR6poJX) | iPoly3D |
| 결정 숲의 결정들 | [WzWPKHFMkL](https://poly.pizza/m/WzWPKHFMkL), [dxCmHfpqc5](https://poly.pizza/m/dxCmHfpqc5), [3saqXqoOti](https://poly.pizza/m/3saqXqoOti), [Wj8Qjq38T8](https://poly.pizza/m/Wj8Qjq38T8) | iPoly3D |

알맞은 모델이 없어 모양을 코드로 만든 것도 있습니다. 큰 톱니, 4분쉼표 모양 기둥, 탑의 문자판과 시곗바늘과 깃발, 정문의 봉인 문양, 종루의 사슬, 풀과 언덕입니다. 땅과 문자판에 입힌 그림은 [Gemini로 만든 것](ART_PROMPTS.md)입니다.

### 원본에서 바꾼 것

원본은 실사풍이고 무거워서 그대로 쓰지 않습니다. `tools/process-models.mjs`가 이렇게 바꿉니다.

- **색**: 사진 텍스처를 붓결로 뭉개고, 모서리는 밝게, 틈은 펜 선으로 어둡게 칠한 뒤 게임의 색조에 맞춥니다.
- **모양**: 멀리서 차이가 나지 않을 만큼 면을 줄입니다. 나무의 잎은 뭉치째 구운 그림을 판에 붙입니다.
- **조립**: 탑, 배관, 울타리, 이정표는 원본의 부품을 잘라 새로 짜 맞췄습니다. 멈춘 시계의 바늘은 모두 이야기 속 시각인 11시 47분으로 돌렸습니다.
- **글자**: 시계와 상자에 적혀 있던 상표와 글자는 지웠습니다.

결과는 `public/models`의 GLB 14개와 그림 1장(`metal.webp`)이고 모두 합쳐 약 5.7MB입니다. 외곽선과 셀 음영은 게임이 그립니다(`src/gfx/ink.ts`).

### 다시 만들기, 바꾸기

```bash
npm run models
```

원본(약 290MB)을 `node_modules/.cache/models-src`에 받아 새 소품 GLB를 다시 만듭니다. 받아 둔 것은 다시 받지 않습니다. 게임은 원본을 읽지 않으므로, 지금 모습 그대로 쓸 때는 돌릴 필요가 없습니다.

한 가지만 다시 만들 때는 이름을 적습니다.

```bash
node tools/process-models.mjs lamp rocks
```

다른 모델로 바꾸려면 이렇게 합니다.

1. `tools/fetch-models.mjs`의 `SOURCES`에 새 이름을 넣습니다. Poly Haven 주소의 끝부분을 그대로 쓰고, Poly Pizza는 앞에 `pp:`를 붙입니다.
2. `tools/process-models.mjs`의 해당 항목에서 원본 이름, 크기(`s`), 평균색(`mean`)을 고칩니다. `src/models/props.ts`와 `src/battle/stage.ts`가 조각 이름으로 꺼내 쓰므로 `name`은 그대로 둡니다.
3. `npm run models`를 실행하고 이 문서의 표를 고칩니다. CC0가 아닌 에셋이라면 표기 조건을 꼭 확인하세요.

## 인물 모델

인물과 기령, 이들이 든 무기는 받은 모델이 아니라 이 프로젝트에서 새로 만든 것입니다. Gemini로 만든 [도면 46장](ART_PROMPTS.md#인물-모델의-도면)에서 치수를 재어 Blender에서 코드로 빚고, 도면의 선과 색을 표면에 옮겼습니다. 보일러 젤리만 도면 없이 초상에서 비율과 색을 쟀습니다.

| 모델 | 면 (가까이 / 멀리) | 움직이는 방식 | 파일 |
| --- | --- | --- | --- |
| 카이 | 126,488 / 34,488 | 뼈 73 | `kai.glb` 1.94MB |
| 카이의 증기검 | 34,204 / 8,999 | 조각 1 | `kai_sword.glb` 0.38MB |
| 리라 | 127,744 / 37,670 | 뼈 154 | `lyra.glb` 1.96MB |
| 리라의 지팡이 | 22,210 / 8,123 | 조각 5 | `lyra_staff.glb` 0.46MB |
| 티크 (야생 톱니쥐도 같은 모델) | 63,999 / 27,995 | 뼈 42 | `tick.glb` 1.31MB |
| 바일 | 126,488 / 34,488 | 뼈 64 | `bail.glb` 2.12MB |
| 마르타 | 126,488 / 34,487 | 뼈 50 | `marta.glb` 2.00MB |
| 포피 | 118,311 / 36,312 | 뼈 65 | `poppy.glb` 1.87MB |
| 상점 주인 | 116,486 / 34,485 | 뼈 59 | `keeper.glb` 1.83MB |
| 피페 | 89,994 / 22,762 | 조각 12 | `pippe.glb` 1.46MB |
| 보일러 젤리 | 45,997 / 11,443 | 조각 9 | `slime.glb` 0.50MB |
| 램프 위스프 (베르디도 같은 모델) | 49,996 / 13,998 | 조각 4 | `wisp.glb` 0.87MB |
| 프리즘 나방 | 49,997 / 14,776 | 조각 10 | `moth.glb` 1.11MB |
| 풀무 두꺼비 | 69,992 / 19,432 | 조각 20 | `toad.glb` 1.33MB |
| 놋쇠 딱정벌레 | 79,995 / 19,991 | 조각 10 | `beetle.glb` 1.44MB |
| 금고 거북 | 84,995 / 21,584 | 조각 13 | `tortoise.glb` 1.51MB |
| 태엽 기사 | 89,999 / 21,998 | 뼈 68 | `knight.glb` 1.44MB |
| 태엽 기사의 할버드 | 26,000 / 6,999 | 조각 1 | `knight_axe.glb` 0.32MB |
| 증기 골렘 | 110,000 / 28,000 | 뼈 52 | `golem.glb` 1.78MB |
| 그란 카리용 | 109,991 / 30,099 | 조각 22 | `carillon.glb` 1.85MB |

파일은 `public/heroes`에 있고 모두 합쳐 약 27MB입니다. 화면에 보이는 키가 600화소보다 작아지면 면이 적은 쪽으로 바꿔 그립니다(`src/gfx/heroes.ts`의 `Detail`). 얼굴이 크게 잡히는 장면은 언제나 촘촘한 쪽입니다.

GLB에는 이 게임만의 약속이 몇 가지 있습니다.

- meshopt로 압축했고 그림은 WebP입니다. 다른 뷰어에서 열 때는 `EXT_meshopt_compression`과 `EXT_texture_webp`를 지원해야 합니다.
- 면이 적은 쪽(`이름__far`)은 정점을 함께 쓰고 면의 차례만 따로 있습니다.
- 정점 속성 `aON`에 외곽선을 밀어낼 방향과 굵기가 들어 있습니다.
- 자세와 몸짓은 GLB에 없습니다. 모델마다의 자리는 [위의 표](#인물과-기령)에 있습니다. 두 발로 서는 인물의 공통 뼈대와 표정은 `src/models/hero.ts`, 옷자락과 머리카락의 흔들림은 `src/models/springs.ts`가 맡습니다.
- GLB에 없고 게임이 그리는 부분도 있습니다. 보일러 젤리의 속과 입(`src/gfx/jelly.ts`), 램프 위스프의 불꽃과 유리(`src/gfx/flame.ts`), 프리즘 나방의 날개(`src/models/creatures.ts`의 `Moth`)입니다.
- 베르디는 램프 위스프의 `wisp.glb`를 함께 씁니다. 놋쇠에 앉은 녹청(`src/gfx/ink.ts`의 `PATINA`), 초록 불꽃과 엄한 얼굴, 금 간 유리, 부러진 날개, 둘레의 고리, 사슬에 매단 전신 키는 게임이 더합니다(`src/models/verdi.ts`). 색은 `Wisp`에 넘기는 `WispLook`에 있어서, 고쳐도 야생 램프 위스프는 바뀌지 않습니다.

### 참고한 외부 모델

도면에는 정면과 옆면만 있어서 볼이 얼마나 깊은지 알 수 없습니다. 그래서 카이와 리라의 얼굴 단면 비율을 무료 모델에서 쟀습니다. 바일, 마르타, 포피, 상점 주인의 얼굴은 카이의 얼굴을 틀로 삼아 치수를 바꾼 것입니다.

- 모델: [VRoid Studio CC0 Models](https://opengameart.org/content/vroid-studio-cc0-models)의 `Base_Male.vrm`, `Base_Female.vrm`
- 만든 곳: VRoid Project
- 라이선스: **CC0** ([공식 안내](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use))

잰 비율만 썼습니다. 정점이나 그림은 가져오지 않았고 파일도 이 저장소에 넣지 않았습니다.

### 인물 모델 다시 만들기

[Blender](https://www.blender.org/download/) 5.2와 도면(`art-src/ref`의 PNG 46장)이 필요합니다. 도면과 원화는 무거워서(약 400MB) 이 저장소에 넣지 않았습니다. 게임을 돌리거나 배포할 때는 둘 다 필요 없습니다.

```bash
npm run heroes
```

모두 만드는 데 개발한 PC에서 10분쯤 걸립니다. 도면과 스크립트가 같으면 결과도 바이트까지 같습니다. 몇 가지만 만들 때는 이름을 적습니다. 이름은 위 표의 파일 이름에서 `.glb`를 뺀 것입니다.

```bash
npm run heroes -- tick
```

Blender가 기본 자리(`C:\Program Files\Blender Foundation`)에 없으면 환경 변수 `BLENDER`에 실행 파일의 경로를 넣습니다. 면의 수만 바꿀 때는 `tools/heroes/pack.mjs`의 `SPEC`을 고치고 마지막 단계만 다시 돌리면 됩니다.

```bash
node tools/heroes/pack.mjs node_modules/.cache/heroes tick
```

| 고칠 것 | 파일 (`tools/heroes`) |
| --- | --- |
| 카이와 리라의 얼굴과 눈 | `head.py` `eyes.py` `kai_head.py` `lyra_head.py` |
| 카이와 리라의 옷과 장비 | `kai_body.py` `kai_gear.py` `lyra_body.py` `lyra_staff.py` |
| 티크의 몸 | `tick_body.py` |
| 바일, 마르타, 포피, 상점 주인 | `bail.py` `marta.py` `poppy.py` `keeper.py`, 넷이 함께 쓰는 얼굴과 몸은 `folk.py` |
| 기령과 피페 | 모델과 이름이 같은 파일(`golem.py` `slime.py` 등), 함께 쓰는 못·톱니·호스는 `machine.py` |
| 칠 | 카이, 리라, 티크는 `kai.py` `lyra.py` `tick.py`, 나머지는 자기 파일 안. 공통 도구는 `paint.py` |
| 뼈대, 옷자락과 머리카락의 흔들림 | `이름_rig.py` |
