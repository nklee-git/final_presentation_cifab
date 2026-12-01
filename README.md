# Si:FAB 최종 발표 합본

반도체 FAB 디지털 트윈 운영 플랫폼 **Si:FAB** (Microsoft Data School 5기 2팀) 최종 발표를 웹 페이지 하나로 만든 저장소입니다.

- **보기:** https://nklee-git.github.io/final_presentation_cifab/
- 스크롤하면 문서처럼 읽히고, **P** 키를 누르면 발표 모드가 됩니다.

| 키 | 동작 |
|---|---|
| `P` | 발표 시작 / 끝내기 |
| `→` `Space` `PgDn` / `←` `PgUp` | 다음 / 이전 (단계가 있는 장면은 단계부터) |
| `F` | 전체화면 |
| `N` | 발표자 노트 |
| 숫자 + `Enter` | 해당 장면으로 이동 |
| `Esc` | 문서 모드로 |

발표자 창(노트 + 다음 장면 미리보기)은 발표 모드 하단 메뉴의 **발표자 창** 버튼으로 엽니다. 듀얼 모니터용입니다.

## 고치는 법 (팀원용)

`index.html`은 빌드 결과물이라 저장소에 없습니다. **장면 파일을 고쳐 `main`에 올리면 GitHub Actions가 자동으로 빌드해서 몇 분 뒤 링크에 반영합니다.**

### 웹에서 바로 고치기
1. `src/scenes/` 에서 고칠 장면 파일을 엽니다 (아래 표 참고).
2. 연필 아이콘으로 고치고 **Commit changes**.
3. 상단 **Actions** 탭에서 초록 체크가 뜨면 반영 완료 (2~3분).

### 내 PC에서 보기
```bash
git clone https://github.com/nklee-git/final_presentation_cifab.git
cd final_presentation_cifab
python tools/gen_appendix.py   # 부록 장면 생성
python tools/build.py          # index.html 생성
```
만들어진 `index.html`을 크롬·엣지로 엽니다. 파이썬 표준 라이브러리만 씁니다.

## 폴더 구조

| 경로 | 내용 |
|---|---|
| `src/scenes/*.html` | 본편 장면 하나당 파일 하나 (예: `hook.html` 첫 장면, `trace.html` LOT 수사) |
| `src/scenes/app-*.html` | 부록 장면 — **직접 고치지 말고** `tools/gen_appendix.py`를 고친 뒤 다시 생성 |
| `src/style.css`, `src/scenes*.css` | 디자인 |
| `src/app.js` | 발표 모드, 애니메이션, 인터랙션 |
| `src/shell.html` | 페이지 뼈대 |
| `tools/build.py` | 장면 순서(`SCENES`), 막(ACT) 제목, 빌드 |
| `tools/gen_appendix.py` | 부록 내용 |
| `data/slides.json` | 원본 덱에서 뽑은 발표자 노트·제목 |
| `assets/media`, `assets/logos` | 이미지 (빌드 때 index.html 안에 들어감) |
| `assets/video` | 영상 (옆 파일로 배포) |
| `assets/sim/fab_map.html` | 부록 시뮬레이터 장면의 OHT 운송 재생 지도 |

### 장면 순서 바꾸기·추가하기
`tools/build.py`의 `SCENES` 목록 순서가 발표 순서입니다. 새 장면은 `src/scenes/<id>.html` 파일을 만들고 `SCENES`에 한 줄 추가합니다.

### 장면 파일에 쓸 수 있는 표시
- `{{ICON:kafka}}` — 덱의 서비스 아이콘 (이름 목록은 `build.py`의 `ICONS`)
- `{{LOGO:samsung:Samsung}}` — 회사 로고 (`assets/logos/`)
- 파일 맨 위 `<!-- steps: 3 -->` — 발표 중 → 키로 넘기는 단계 수


## FAB Agent AI / FAB-timize 시연

담당 장면만 실제 녹화 원본의 스토리보드로 재구성합니다. 팀원 장면 및 순서는 변경하지 않습니다. **실시간 시스템 실행이 아닌 원본 녹화 화면 기반 단계별 설명**입니다. FAB-timize의 실행과 결과는 발표용 모의 화면·예시입니다.

- `agent-demo`: 13단계 / `fabtimize-demo`: 소개 포함 8단계
- 실제 녹화 원본의 고정 프레임과 영역별 원본 크롭을 사용합니다. 화면을 덮는 강조 네모 대신 실제 캡처·확대·수치 카드의 애니메이션으로 전환합니다.
- 단계별 이미지 출처, 타임코드, 크롭: `data/demo-storyboard.json`, SHA-256 및 픽셀 범위: `assets/media/demo-storyboard/manifest.json`.
- 화면·대본: `data/demo-cues.json`; [발표자 리허설 대본](docs/demo-rehearsal.md).
- 빌드된 index.html에 이미지가 포함되므로 기본 시연은 원본 MP4 네트워크 로딩 없이 실행됩니다.

| 키 | 동작 |
|---|---|
| ← / →, PgUp / PgDn | 설명 단계 우선 이동 |
| G | 별도 발표자 창 (프롬프터) |
| V | 해당 단계 원본 영상 재생/정지 (선택 사용) |
| Z | 실제 전체 화면 / 상세 화면 전환 (영상 중에는 스토리보드 복귀) |
| R | 해당 시연의 처음으로 |
| Shift+← / Shift+→ | 이전/다음 장면 |
| T (발표자 창) | 대본 전용 / 미리보기 |
| + / −, ↑ / ↓ (발표자 창) | 글자 크기 / 스크롤 |
| M (발표자 창) | 좌우 반전 |
| F | 현재 창 전체 화면 |

Windows에서 Win+P → 확장. P → G, 새 창을 프롬프트 모니터로 이동. 각각 F로 전체 화면. 팝업이 차단되면 허용합니다.

### 원본과 빌드 검증
```bash
python tools/prepare_demo_media.py --check
python tools/prepare_demo_storyboard.py --check
python tools/gen_appendix.py
python tools/build.py
node --check src/demo.js
python -m pip install playwright
python tools/check_demo_playback.py
```
캡처 재생성(원본 MP4 + ffmpeg 필요): `python tools/prepare_demo_storyboard.py`. 생성된 WebP 자산은 Git에 보존하며, 평상시 빌드는 ffmpeg 없이 가능합니다. 원본 영상 재생을 위한 오프라인 백업은 index.html과 assets/video/를 함께 보존합니다.

## 출처
- 회사 로고: Wikimedia Commons (`assets/logos/SOURCES.md`)
- 수치·연구 출처는 각 장면 하단 SOURCE 줄에 적혀 있습니다.
