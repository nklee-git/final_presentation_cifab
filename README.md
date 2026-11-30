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

담당 장면은 세 개입니다: `agent` 소개 → `agent-demo` (실제 녹화) → 기존 ACT 04 및 BM/PM 설명 → `fabtimize-demo` (정책 소개 + 모의 시연). 팀원 장면의 순서는 보존합니다.

| 장면 ID | 영상 파일 | 길이 / 단계 |
|---|---|---|
| `agent-demo` | `assets/video/fab-agent-ai.mp4` | 2:49.8 / 13단계 |
| `fabtimize-demo` | `assets/video/fab-timize.mp4` | 1:10.9 / 소개 포함 8단계 |

- 영상 원본은 재인코딩하지 않습니다. 공통 디자인을 유지하며 제목·영상·설명·조작을 서로 겹치지 않는 안전 영역에 배치합니다. 정지된 검증 프레임의 강조와 주변 문맥 전체가 화면 안에 들어오도록 확대하며, V로 연속 재생할 때에는 잘못된 강조를 피하기 위해 원본 전체 화면과 동기화된 설명·대본을 표시합니다. [최종 발표 대본](docs/demo-rehearsal.md).
- 단계 정보·확대 대상·대본: `data/demo-cues.json`. 타임코드는 녹화 화면을 표본 확인해 지정한 설명 기준입니다. 영상과 타이밍을 맞추려면 일시정지 또는 단계 이동을 활용합니다.
- 발표자 노트: `data/demo-notes.json`; 영상 장면에서는 현재 단계의 cue 대본을 우선 표시합니다.
- FAB-timize는 발표용 모의 실행과 예시 결과로 명시하며, 뒤의 실제 A/B 보고서와 구분합니다.

### 발표/프롬프터
| 키 | 동작 |
|---|---|
| G | 청중 화면에서 별도 발표자 창 열기 |
| V | 영상 재생 / 일시정지 |
| R | 영상 처음으로 (정지 상태) |
| Z | 현재 단계 확대·강조 / 전체 화면 영상 |
| ← / →, PgUp / PgDn | 설명 단계 우선 이동 |
| Shift+← / Shift+→ | 설명 단계를 건너뛰고 이전/다음 장면 |
| T (발표자 창) | 대본 전용 / 현재·다음 미리보기 전환 |
| + / − (발표자 창) | 대본 크기 조절 |
| ↑ / ↓ (발표자 창) | 대본 스크롤 |
| M (발표자 창) | 대본 좌우 반전 (반사형 프롬프터용, 기본 해제) |
| F | 현재 창 전체 화면 |

Windows에서 Win+P → 확장. 청중 화면에서 P → G, 새 창을 프롬프트 모니터에 이동한 뒤 F. 팝업 차단 시 허용. 단계·영상 시간은 청중 화면과 발표자 창 사이에서 동기화되며, 별도 창의 방향키와 영상 버튼도 청중 화면을 조작합니다. 발표자 미리보기는 영상 대신 자리표시를 사용하여 중복 재생을 방지합니다. 실제 발표 PC의 모니터 배치·리모컨·팝업·전체 화면은 사전 리허설에서 확인합니다.

### 검증 / 오프라인
```bash
python tools/prepare_demo_media.py --check
python tools/gen_appendix.py
python tools/build.py
node --check src/app.js
node --check src/demo.js
python -m pip install playwright
python tools/check_demo_playback.py
```
오프라인 백업에서는 생성된 index.html과 assets/video/를 같은 폴더 구조에 둡니다. 기존 폰트 CDN이 차단되면 시스템 글꼴을 사용합니다. 원본 두 영상 해시 검증과 브라우저 테스트는 PR CI에 기록합니다.

## 출처
- 회사 로고: Wikimedia Commons (`assets/logos/SOURCES.md`)
- 수치·연구 출처는 각 장면 하단 SOURCE 줄에 적혀 있습니다.
