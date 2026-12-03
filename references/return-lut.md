# 되돌림 LUT 만들기

## 방법

정방향 LUT의 각 출력 채널은 자기 입력 채널이 커지면 같이 커진다. 그래서 채널을 하나씩 번갈아 이분 탐색하면(G → B → R, 최대 14회) 지역 최솟값에 빠지지 않고, 정방향 LUT가 만들 수 없는 색에서도 값이 매끄럽게 이어진다. 회색은 정방향 LUT의 대각선을 직접 뒤집는다.

처음에는 최소제곱(Gauss–Newton)으로 풀었는데 평균 오차는 작아도 **짙은 초록에 얼룩**이 생겼다(E01 단상 왼쪽, 얼룩 부분 최대 39/255). 지금 방식으로 바꿔 없앴다.

```
python scripts/make_return_lut.py "<정방향.cube>" lut/flareu-shot-gamma.csv <출력 폴더> --name FlareU --black 0.092809
```

| 출력 | 내용 |
|---|---|
| `<name>_Rec709_to_LogC.cube` | 65³. 기술 변환만 되돌림. LogC Return 레이어 안에 들어가는 LUT |
| `by_shot/<컷>_AI_Rec709_to_LogC.cube` | 33³. 컷 감마까지 되돌림. 레이어 없이 한 장으로 쓸 때 |

`--black`은 장면 블랙의 로그 코드값이다. ARRI LogC3 EI 800은 0.092809. 다른 카메라 LUT면 그 로그의 블랙 값으로 바꾼다. 이 저장소에서 시험한 것은 ALEXA LogC뿐이다.

## 에펙에 있는 LUT 교체

Apply Color LUT의 파일은 스크립트로 지정할 수 없다. 프로젝트 **사본**을 열어 LogC Return의 Apply Color LUT에서 새 `.cube`를 손으로 고른 뒤, 사본을 `scripts/_copy.aep`로 두고 빈 인스턴스에서 다음을 실행하면 `lut/FlareU_LUT_layers.aep`가 다시 만들어진다.

```
AfterFX.com -m -noui -r "<저장소>\scripts\ae_export_lut_layers.jsx"
```

열린 프로젝트가 있는 인스턴스에서는 스크립트가 스스로 멈춘다.
