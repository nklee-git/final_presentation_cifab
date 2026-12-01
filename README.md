# Si:FAB 최종 발표 합본

반도체 FAB 디지털 트윈 운영 플랫폼 **Si:FAB** (Microsoft Data School 5기 2팀) 최종 발표를 웹 페이지 하나로 만든 저장소입니다.

- **보기:** https://nklee-git.github.io/final_presentation_sifab/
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

### 브랜치에서 작업하고 미리보기 받기
`main`이 아닌 브랜치에 푸시하면 **공개 사이트는 그대로**이고, 대신 그 브랜치의 발표 페이지가 zip으로 만들어집니다.

1. 브랜치에 푸시합니다 (예: `feature/내-작업`).
2. 상단 **Actions** 탭 → **Branch preview (download)** → 방금 실행된 항목을 누릅니다 (2~3분).
3. 맨 아래 **Artifacts**에서 `preview-<브랜치 이름>`을 내려받습니다 (영상 포함 약 120MB, 14일 보관).
4. 압축을 풀고 `index.html`을 엽니다. `assets` 폴더를 같은 위치에 두어야 영상이 나옵니다.

다 되면 `main`으로 PR을 올리고, Merge 하면 그때 공개 사이트에 반영됩니다.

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
| `src/phone.css`, `src/phone.js` | 부록 현장 앱의 3D 폰 목업 — 폰 안 스크린샷 바꾸는 법은 [docs/phone-mockup.md](docs/phone-mockup.md) |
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

### 1번 인트로의 대시보드 주소·QR 바꾸기
1번 장면(`src/scenes/hook.html`)은 발표 전에 틀어 두는 인트로로, 대시보드 주소와 QR 코드(`assets/media/hook-qr.png`)를 보여 줍니다. 주소가 바뀌면 **둘을 함께** 바꿉니다.

1. QR 이미지 새로 만들기 — 둘 중 하나
   - 웹: 네이버 QR 등 QR 생성 사이트에서 새 주소로 PNG를 받아 `assets/media/hook-qr.png`에 덮어씁니다.
   - 파이썬:
     ```bash
     pip install qrcode pillow
     python -c "import qrcode; q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=2); q.add_data('https://새주소'); q.make(fit=True); q.make_image(fill_color='#04080C', back_color='white').save('assets/media/hook-qr.png')"
     ```
2. `src/scenes/hook.html`의 `hook-url` 줄에 적힌 주소 글자도 새 주소로 바꿉니다.
3. 휴대폰으로 화면의 QR을 찍어 새 주소가 열리는지 확인합니다.


## FAB Agent AI / FAB-timize 시연

실제 원본 영상 두 편을 연속 재생합니다. 녹화 영상의 안정된 구간에서만 원본 화면을 부드럽게 확대하고 다시 전체로 돌아갑니다. 별도의 네모 강조, 캡처 패널 또는 재구성 화면은 표시하지 않습니다. 제목·짧은 설명·조작은 영상 영역 밖에 배치합니다. FAB-timize는 모의 실행 및 예시 결과입니다.

- 화면/대본: `data/demo-cues.json`, 영상 시간별 확대: `data/demo-focus-tracks.json`.
- V 재생/정지, Z 자동 확대 켜기/끄기, R 처음, ←/→ 구간 이동, Shift+→ 다음 장면. G 발표자 창, F 전체화면.
- 영상이 끝나면 → 다음 장면. 발표자 창 대본은 영상 시간과 동기화됩니다.
- [연속 시연 대본](docs/demo-rehearsal.md). 원본 영상은 재인코딩하지 않습니다.
- `python tools/prepare_demo_media.py --check` → `python tools/gen_appendix.py` → `python tools/build.py` → Chrome 검증.
- 오프라인 발표: 생성된 index.html과 assets/video/를 같은 구조에 보존.

## 출처
- 회사 로고: Wikimedia Commons (`assets/logos/SOURCES.md`)
- 수치·연구 출처는 각 장면 하단 SOURCE 줄에 적혀 있습니다.
