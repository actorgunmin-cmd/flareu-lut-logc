---
name: flareu-lut-logc
description: LogC 원본 플레이트에 LUT와 컷별 색감을 올려 AI 입력용 Rec.709로 통일하고, AI 결과나 합성 결과를 다시 원본과 같은 LogC로 되돌린다. LUT 두 레이어 설치, 컷별 색 맞추기, Rec.709→LogC 되돌림 LUT 제작, LogC 컴프 안에 그림자·인물 색·번짐·그레인 넣기, 로그 납품, 왕복 검수를 할 때 사용한다.
---

# LUT 올리기 → 다시 LogC로 빼기

두 레이어가 전부다. 위에서 아래 순서:

| 레이어 | 기본 | 효과 순서 |
|---|---|---|
| `LogC Return \| AI Rec.709 to LogC` | **끔** | Levels `Undo Shot Match \| RGB`(감마 1/g) → Apply Color LUT `FlareU_Rec709_to_LogC` |
| `AI Input \| LogC to Rec.709 + Shot Match` | **켬** | Lumetri 입력 LUT `ALEXA_Default_LogC2Rec709` → Levels `Shot Match \| RGB`(컷별 감마 g) |

되돌림은 **정방향의 역순**이다. 정방향이 LUT → 컷 감마이므로, 되돌림은 컷 감마를 먼저 풀고 LUT를 되돌린다.

## 1. 원본 확인

- 플레이트가 LUT가 구워지지 않은 **LogC 원본 MOV**인지 본다. 이미 LUT가 입혀진 프록시·출력본이면 멈추고 원본을 요청한다. 효과를 꺼도 원본 색이 나오지 않으면 구워진 것이다.
- 카메라 Log 종류를 확인한다. 이 저장소의 LUT는 **ALEXA LogC(LogC3)** 기준이다. LogC4 등은 4번에서 LUT를 새로 만든다.
- 씬 컴프와 마스터를 모두 열어 **같은 LUT가 두 번 걸려 있지 않은지** 본다.

## 2. 두 레이어 올리기

1. `lut/flareu-shot-gamma.csv`에 컷이 있는지 본다. 없으면 3번을 먼저 한다.
2. 씬 컴프를 활성화하고 `scripts/ae_lut_layers.jsx` 실행. `FlareU_A-X01.mov` 같은 레이어 이름으로 컷과 시작 시간을 찾아 두 레이어를 맨 위에 올리고 컷마다 **Hold 키**를 쓴다.
3. 로그 `ae_lut_layers_log.txt`에서 컷 수와 시작 시간을 확인한다. `NO GAMMA`가 있으면 그 컷은 감마 1로 들어간 것이다.

스크립트는 프로젝트를 저장하지 않는다. 작업자가 새 버전으로 저장한다.

## 3. 컷별 색감 맞추기

`references/shot-match.md`. 피부·중성 소품·같은 의상으로 채널별 감마 하나씩 정해 CSV에 적는다. 그린스크린 평균으로 맞추지 않는다.

## 4. 되돌림 LUT (새 컷이 생겼거나 정방향 LUT가 다를 때만)

```
python scripts/make_return_lut.py "<정방향.cube>" lut/flareu-shot-gamma.csv <출력 폴더>
python scripts/check_lut.py "<정방향.cube>" <출력 폴더>
```

출력 폴더에 감마 CSV도 복사해 두어야 `check_lut.py`가 읽는다. 정방향 LUT를 바꿨으면 `.aep` 안의 LUT도 바꿔야 한다 → `references/return-lut.md`.

## 5. 로그로 빼기

`references/usage.md`의 표에서 상황을 고른다. 요점:

- AI 결과(이미 Rec.709)는 **AI Input 레이어 위, LogC Return 아래**에 놓고 LogC Return을 켠다. AI Input 아래에 놓으면 색이 두 번 먹는다.
- 합성에 섞을 배경처럼 AI Input 아래에 꼭 있어야 하는 판은 LogC Return을 **복제해 소스만 바꾸고 조정 레이어를 끈** 레이어로 넣는다.
- 두 레이어와 컷별 LUT를 **같이 쓰지 않는다.** 되돌림이 두 번 걸린다.

## 6. AI Input 아래에 효과 넣기 (그림자, 인물 색, 번짐, 그레인)

AI Input 아래는 LogC다. 화면에서 원하는 변화를 LogC 값의 변화로 바꿔 넣는다 → `references/composite-in-logc.md`.

- **그림자:** 선형 곱하기(그림자가 남기는 빛)를 컷별 되돌림 LUT로 LogC에 옮겨 채널별 Levels로 맞춘다. `python scripts/logc_levels.py lut/by_shot/<컷>_AI_Rec709_to_LogC.cube r g b <판.png> [<매트.png>]` → 조정 레이어 + 루마 매트, 세기 = 불투명도. 검은 단색을 불투명도로 얹지 않는다.
- **Linear Light 보정 영상**(번짐, 그레인)은 16bpc 중립 **127/255** 둘레로 만든다.
- 판이나 컷 감마가 바뀌면 그 컷의 값도 다시 잰다.

## 7. 검수 (통과 전에는 완료가 아니다)

1. 씬 컴프에서 `scripts/ae_roundtrip_frames.jsx` → 컷마다 원본 LogC / 입력 Rec.709 / 되돌린 LogC 세 장.
2. `python scripts/qc_frames.py <프레임 폴더>` → 전 컷 `OK`.
3. `qc_sheet.jpg`를 **확대해서 눈으로** 본다: 짙은 초록·파랑, 어두운 소품, 하이라이트의 얼룩과 계조. 평균 수치만으로 통과시키지 않는다.

기준은 `references/qc.md`. 저장본은 AI Input 켬, LogC Return 끔 상태로 둔다.

## 보고

저장한 `.aep` 이름 / 두 레이어의 켜짐 상태 / 컷 수 / `qc_frames.py` 결과 / 눈으로 본 컷 / 남은 차이(클리핑된 색, 하이라이트).
