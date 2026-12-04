# [색보정] 플레어유 LUT·로그 왕복 스킬 (색 올리기 → 다시 로그로 빼기)

LogC 원본 플레이트에 **LUT와 컷별 색감을 올려 Rec.709로 만들고**(AI 영상 입력용, 컷끼리 같은 색), AI 결과나 합성 결과를 **다시 원본과 같은 LogC로 빼는** 작업의 스킬·문서·LUT·검수 스크립트다. E·G·H 씬 22컷이 완성 예제이고 다른 씬에도 같은 순서로 쓴다.

```
원본 LogC ──[AI Input 레이어]──▶ Rec.709 (컷별 색 통일) ──▶ AI 영상 / 배경 작업
                                                          │
원본과 같은 LogC ◀──[LogC Return 레이어]◀─────────────────┘
```

## 처음이면 이 순서

1. [SKILL.md](SKILL.md) — 작업 순서 (사람도 에이전트도 이대로)
2. [references/usage.md](references/usage.md) — 에펙에서 무엇을 켜고 AI 결과를 어디에 넣는지
3. [references/qc.md](references/qc.md) — 합격 기준과 실제 측정값
4. 막히면 [references/pitfalls.md](references/pitfalls.md)

AI 에이전트(Codex, Claude 등)는 [AGENTS.md](AGENTS.md)부터 읽는다.

## 지금 바로 쓰기

| 하고 싶은 것 | 쓰는 파일 |
|---|---|
| 에펙 씬 컴프에 두 레이어 올리기 | 컴프를 열고 `scripts/ae_lut_layers.jsx` 실행 |
| 레이어를 손으로 복사해서 쓰기 | `lut/FlareU_LUT_layers.aep`를 Import → 컴프 `LUT_LAYERS_E/G/H` |
| 컷 하나만 LUT 한 장으로 LogC로 되돌리기 | `lut/by_shot/<컷>_AI_Rec709_to_LogC.cube` |
| 컷 보정 없는 Rec.709 → LogC | `lut/FlareU_Rec709_to_LogC.cube` |
| 새 컷·다른 카메라 LUT로 되돌림 LUT 만들기 | `scripts/make_return_lut.py` |
| 그림자(어둡게 하기)를 LogC 컴프 안에 넣기 | `scripts/logc_levels.py` → Levels 조정 레이어 + 루마 매트 |
| 인물 색·초록 번짐·그레인을 AI Input 아래에 넣기 | [references/composite-in-logc.md](references/composite-in-logc.md) |

## 구조

| 경로 | 내용 |
|---|---|
| `SKILL.md` / `AGENTS.md` / `CLAUDE.md` | 스킬 / 에이전트 지침 / Claude 진입점 |
| `STATUS.md` | 확인된 것, 확인 안 된 것 |
| `lut/` | 두 레이어 `.aep`, 공통 되돌림 LUT(65³), 컷별 되돌림 LUT 22개(33³), 컷별 감마표 |
| `scripts/` | 에펙 스크립트 3개, LUT 생성, LUT 검사, 프레임 검수, LogC 그림자 Levels 맞추기 |
| `references/` | 사용법, 컷별 색 맞추기, 되돌림 LUT 만들기, LogC 컴프 안 합성 효과, 검수, 문제 해결 |
| `templates/task-brief.md` | 새 씬 작업 지시서 |

## 필요한 것

After Effects 2027. LUT 생성·검수는 Python 3.12 + `numpy`(프레임 검수는 `opencv-python`도).

정방향 LUT인 ARRI `ALEXA_Default_LogC2Rec709.cube`는 **이 저장소에 없다.** ARRI 파일이고 After Effects에 기본으로 들어 있다.
`C:\Program Files\Adobe\Adobe After Effects 2027\Support Files\Lumetri\LUTs\Technical\ALEXA_Default_LogC2Rec709.cube`

## 올리지 않는 것

인물이 보이는 프레임·비교 시트, 촬영 원본, 키 영상, 프레임에서 뽑은 픽셀 표, 계정·서버 주소.
3D 배경 작업은 별도 저장소 [flareu-bg3d](https://github.com/actorgunmin-cmd/flareu-bg3d)에 있다.
