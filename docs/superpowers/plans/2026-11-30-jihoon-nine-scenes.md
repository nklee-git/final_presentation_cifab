# 지훈 파트 9개 웹 장면 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 지훈 파트 PPT 9장을 기존 Si:FAB 발표 디자인의 독립 웹 장면 9개로 추가한다.

**Architecture:** 새 HTML 조각 9개와 전용 CSS 한 파일을 추가한다. `build.py`는 장면 순서와 CSS 로딩만 연결하고, `slides.json`에는 실제 PPT 노트만 반영한다.

**Tech Stack:** Python 표준 라이브러리 빌드, HTML, CSS, 기존 JavaScript 발표 런타임

**Spec:** `docs/superpowers/specs/2026-11-30-jihoon-nine-scenes-design.md`

## Global Constraints

- GitHub `main`에 푸시하지 않는다.
- 기존 팀 장면, `cloud.html`, 자동 생성 부록과 원본 앱 이미지를 보존한다.
- Azure AKS만 실제 배포·검증한 사실을 명시한다.
- 원본에 없는 앱 발표자 노트를 작성하지 않는다.
- 새 외부 의존성을 추가하지 않는다.

## Review Focus

- `gen_appendix.py` 재실행이 새 본편 장면을 삭제하지 않아야 한다.
- 장면 ID와 표시 순서가 정확하고 중복되지 않아야 한다.
- 기존 `cloud`와 부록 `app-69`~`app-71`은 보존되어야 한다.
- 발표자 노트가 잘못된 PPT 장면에 연결되지 않아야 한다.
- 16:9 발표 모드에서 텍스트와 앱 화면이 잘리거나 겹치지 않아야 한다.

---

### Task 1: 장면 계약 테스트

**Files:**
- Create: `tools/test_jihoon_scenes.py`

**Interfaces:**
- Consumes: `tools/gen_appendix.py`, `tools/build.py`, 생성될 장면 ID와 노트
- Produces: 부록 재생성·빌드·순서·노트·보존 조건을 검증하는 `unittest` 테스트

- [ ] 테스트가 새 장면이 없는 현재 상태에서 실패하도록 작성하고 실행한다.
- [ ] 실패 원인이 새 장면·순서·노트 누락인지 확인한다.

### Task 2: 인프라 장면 6개와 전용 CSS

**Files:**
- Create: `src/scenes/infra-docker.html`
- Create: `src/scenes/infra-local.html`
- Create: `src/scenes/infra-azure.html`
- Create: `src/scenes/infra-cost.html`
- Create: `src/scenes/infra-portability.html`
- Create: `src/scenes/infra-scale.html`
- Create: `src/scenes-jihoon.css`

**Interfaces:**
- Consumes: 기존 공통 클래스, 아이콘 토큰, PPT 41~46장
- Produces: 독립 장면 6개와 `jh-` 접두사의 격리된 스타일

- [ ] PPT의 시각 요소와 문구를 기존 웹 디자인으로 재구성한다.
- [ ] 이식성 장면에 Azure만 검증했다는 범위를 표시한다.

### Task 3: 모바일 앱 장면 3개

**Files:**
- Create: `src/scenes/mobile-maintenance.html`
- Create: `src/scenes/mobile-bm.html`
- Create: `src/scenes/mobile-pm.html`

**Interfaces:**
- Consumes: `assets/media/image110.webp`~`image117.webp`, 기존 단계 전환 런타임
- Produces: PPT 69~71장 기반 앱 본편 장면 3개

- [ ] 앱 화면을 실제 PPT 순서로 배치한다.
- [ ] PPT에 없는 설명이나 발표자 노트를 추가하지 않는다.

### Task 4: 빌드 순서와 발표자 노트 연결

**Files:**
- Modify: `tools/build.py`
- Modify: `data/slides.json`

**Interfaces:**
- Consumes: Task 2~3의 장면 파일과 CSS
- Produces: 본편 9개 연속 순서와 PPT 기반 발표자 노트

- [ ] `cloud` 한 장면을 인프라 6개로 교체하고 앱 3개를 이어 붙인다.
- [ ] `scenes-jihoon.css`를 빌드에 포함한다.
- [ ] 지훈 파트 PPT의 1~6장 노트를 `slides.json` 41~46장에 반영한다.
- [ ] 테스트를 실행해 통과를 확인한다.

### Task 5: 렌더링 및 전달본

**Files:**
- Build artifact: `index.html`
- Delivery: 작업 브랜치 소스 압축본과 로컬 미리보기

**Interfaces:**
- Consumes: 완성된 소스와 빌드 결과
- Produces: 시각 검토된 통합용 소스와 미리보기

- [ ] 부록 생성 후 빌드와 테스트를 다시 실행한다.
- [ ] 새 9개 장면을 16:9로 렌더링해 겹침·잘림을 확인한다.
- [ ] Git 상태와 diff를 검토하고 `main`에 푸시하지 않은 전달본을 만든다.
