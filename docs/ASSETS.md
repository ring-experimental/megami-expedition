# 에셋의 출처와 대응표

2026년 12월에 그림, 모델, 리깅을 새 잉크 그림체로 바꿨습니다. 이 문서는 무엇이 무엇으로 바뀌었는지, 어디서 온 것인지, 어떻게 다시 만드는지를 적습니다. 그림의 프롬프트는 [ART_PROMPTS.md](ART_PROMPTS.md)에 있습니다.

| 종류 | 자리 | 만든 방법 | 라이선스 |
| --- | --- | --- | --- |
| 배경 소품 | `public/models` | Poly Haven과 Poly Pizza의 모델을 고침 | CC0 ([표](#배경-소품의-출처)) |
| 카이, 리라, 티크와 무기 | `public/heroes` | 이 프로젝트에서 만듦 ([인물 모델](#인물-모델)) | 프로젝트의 것 |
| 나머지 기령과 바일 | `src/models` | 코드로 만듦 | 프로젝트의 것 |
| 첫 버전에서 남은 모델 | `public/models` | Blender 스크립트로 만듦 ([목록](#첫-버전에서-남은-모델)) | 프로젝트의 것 |
| 그림 | `public/art` | AI로 생성 ([출처와 프롬프트](ART_PROMPTS.md)) | AI 생성 이미지 |

## 무엇이 무엇으로 바뀌었나

### 인물과 기령

첫 버전은 하나하나가 GLB였고 뼈대의 이름을 보고 움직였습니다. 지금은 모델마다 전용 뼈대와 자세가 있습니다(`src/models`). 이름과 크기를 잇는 곳은 `src/core/assets.ts`의 `ACTORS`입니다.

| 게임의 id | 첫 버전 | 지금 |
| --- | --- | --- |
| `kai` | `models/kai.glb` | `heroes/kai.glb` + `heroes/kai_sword.glb` |
| `lyra` | `models/lyra.glb` | `heroes/lyra.glb` + `heroes/lyra_staff.glb` |
| `cograt` (티크, 야생 톱니쥐) | `models/cograt.glb` | `heroes/tick.glb` |
| `slime` `wisp` `beetle` `knight` `prism_moth` `grand_carillon` | 같은 이름의 GLB | `src/models/creatures.ts` |
| `npc_bail` | `models/npc_bail.glb` | `src/models/heroes.ts`의 `Bail` |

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

## 첫 버전에서 남은 모델

짝이 되는 새 모델이 없어 남긴 것입니다. 불러올 때 재질과 외곽선을 새 그림체로 바꿔 그립니다(`src/gfx/convert.ts`, `src/core/assets.ts`의 `KEPT`).

| 파일 | 내용 |
| --- | --- |
| `golem.glb` `bellows_toad.glb` `strongbox_tortoise.glb` | 증기 골렘, 풀무 두꺼비, 금고 거북 |
| `npc_marta.glb` `npc_poppy.glb` `npc_shopkeeper.glb` | 마르타, 포피, 상점 주인 |
| `props.glb` | 비행선, 톱니 기념비, 배관 아치, 배기구 |
| `props2.glb` | 기관차 칸나, 집, 굴뚝, 구동축, 못판, 오르간 피페 |

`tools/blender`의 스크립트로 만들고, 규약은 [ASSET_SPEC.md](../tools/blender/ASSET_SPEC.md)에 있습니다.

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

카이, 리라, 티크와 무기는 받은 모델이 아니라 이 프로젝트에서 새로 만든 것입니다. Gemini로 만든 [도면 19장](ART_PROMPTS.md#인물-모델의-도면)에서 치수를 재어 Blender에서 코드로 빚고, 도면의 선과 색을 표면에 옮겼습니다.

| 모델 | 면 (가까이 / 멀리) | 뼈 | 파일 |
| --- | --- | --- | --- |
| 카이 | 126,488 / 34,488 | 73 | `kai.glb` 1.94MB |
| 카이의 증기검 | 34,204 / 8,999 | 없음 | `kai_sword.glb` 0.38MB |
| 리라 | 127,744 / 37,670 | 154 | `lyra.glb` 1.96MB |
| 리라의 지팡이 | 22,210 / 8,123 | 없음 | `lyra_staff.glb` 0.46MB |
| 티크 (야생 톱니쥐도 같은 모델) | 63,999 / 27,995 | 42 | `tick.glb` 1.31MB |

파일은 `public/heroes`에 있습니다. 화면에 보이는 키가 600화소보다 작아지면 면이 적은 쪽으로 바꿔 그립니다(`src/gfx/heroes.ts`의 `Detail`). 얼굴이 크게 잡히는 장면은 언제나 촘촘한 쪽입니다.

GLB에는 이 게임만의 약속이 몇 가지 있습니다.

- meshopt로 압축했고 그림은 WebP입니다. 다른 뷰어에서 열 때는 `EXT_meshopt_compression`과 `EXT_texture_webp`를 지원해야 합니다.
- 면이 적은 쪽(`이름__far`)은 정점을 함께 쓰고 면의 차례만 따로 있습니다.
- 정점 속성 `aON`에 외곽선을 밀어낼 방향과 굵기가 들어 있습니다.
- 자세와 몸짓은 GLB에 없습니다. 카이와 리라는 `src/models/heroes.ts`, 티크는 `src/models/creatures.ts`의 `RAT`에 있습니다. 표정은 `src/models/face.ts`, 옷자락과 머리카락의 흔들림은 `src/models/springs.ts`가 맡습니다.

### 참고한 외부 모델

도면에는 정면과 옆면만 있어서 볼이 얼마나 깊은지 알 수 없습니다. 그래서 카이와 리라의 얼굴 단면 비율을 무료 모델에서 쟀습니다.

- 모델: [VRoid Studio CC0 Models](https://opengameart.org/content/vroid-studio-cc0-models)의 `Base_Male.vrm`, `Base_Female.vrm`
- 만든 곳: VRoid Project
- 라이선스: **CC0** ([공식 안내](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use))

잰 비율만 썼습니다. 정점이나 그림은 가져오지 않았고 파일도 이 저장소에 넣지 않았습니다.

### 인물 모델 다시 만들기

[Blender](https://www.blender.org/download/) 5.2와 도면(`art-src/ref`의 PNG 19장)이 필요합니다. 도면과 원화는 무거워서(약 183MB) 이 저장소에 넣지 않았습니다. 게임을 돌리거나 배포할 때는 둘 다 필요 없습니다.

```bash
npm run heroes
```

모두 만드는 데 개발한 PC에서 3분쯤 걸립니다. 하나만 만들 때는 이름을 적습니다(`kai` `kai_sword` `lyra` `lyra_staff` `tick`).

```bash
npm run heroes -- tick
```

Blender가 기본 자리(`C:\Program Files\Blender Foundation`)에 없으면 환경 변수 `BLENDER`에 실행 파일의 경로를 넣습니다. 면의 수만 바꿀 때는 `tools/heroes/pack.mjs`의 `SPEC`을 고치고 마지막 단계만 다시 돌리면 됩니다.

```bash
node tools/heroes/pack.mjs node_modules/.cache/heroes tick
```

| 고칠 것 | 파일 (`tools/heroes`) |
| --- | --- |
| 얼굴과 눈 | `head.py` `eyes.py` `kai_head.py` `lyra_head.py` |
| 옷과 장비 | `kai_body.py` `kai_gear.py` `lyra_body.py` `lyra_staff.py` |
| 티크의 몸 | `tick_body.py` |
| 칠 | `kai.py` `lyra.py` `tick.py` `paint.py` |
| 뼈대, 옷자락과 머리카락의 흔들림 | `kai_rig.py` `lyra_rig.py` `tick_rig.py` |
