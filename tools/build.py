"""Si:FAB 합본 HTML 빌드 v2 — 장면(scene) 구성.

덱 순서를 그대로 따르지 않고, 이야기 흐름(막 ACT)으로 다시 짠 장면 목록(SCENES)을 쓴다.
src/scenes/<id>.html 조각 + data/slides.json(발표자 노트) + src/shell.html -> index.html
조각이 없는 장면은 '제작 예정' 자리 표시로 만든다.
사용: python tools/build.py   (영상 경로를 바꾸려면 SIFAB_VIDEO 환경 변수)
"""
import html
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = {s["n"]: s for s in json.load(open(os.path.join(ROOT, "data", "slides.json"), encoding="utf-8"))}
VIDEO_SRC = os.environ.get("SIFAB_VIDEO", "assets/video/opening.mp4")

# 시연 영상 누락 상태로 Pages에 배포되지 않도록 사전 검증.
for demo_name in ("fab-agent-ai.mp4", "fab-timize.mp4"):
    demo_path = os.path.join(ROOT, "assets", "video", demo_name)
    if not os.path.isfile(demo_path) or os.path.getsize(demo_path) < 1024:
        raise SystemExit(f"필수 시연 영상 누락: assets/video/{demo_name}")
    with open(demo_path, "rb") as demo_file:
        if demo_file.read(8)[4:8] != b"ftyp":
            raise SystemExit(f"올바른 MP4 파일이 아닙니다: assets/video/{demo_name}")

# 막(ACT): (id, 번호, 제목, 한 줄, 상단 바 짧은 이름)
ACTS = [
    ("open", "00", "콜드 오픈", "", ""),
    ("pressure", "01", "왜 지금, 반도체 공장인가", "AI 수요는 늘어나는데, 새 공장은 2028년 이후에야 돈다", "시장"),
    ("enemy", "02", "FAB은 어떻게 돌아가는가", "가동률부터 공정 경로, 작업 순서, 디지털 트윈까지", "FAB 운영"),
    ("demo", "03", "공장 모니터링, 대시보드 하나로 끝까지", "공장 현황부터 지연 원인, 품질 예측까지 한 흐름으로 시연합니다", "추적"),
    ("future", "04", "결정하기 전에, 미래를 먼저 돌려 본다", "같은 가상 공장에서 정비 정책 A와 B를 비교한다", "시뮬레이션"),
    ("build", "05", "어떻게 만들었나", "시뮬레이터부터 클라우드까지, 하나의 데이터 흐름", "설계"),
    ("close", "06", "마무리", "", ""),
    ("appendix", "A", "부록", "근거 자료", "부록"),
]

# 장면: (id, act, 짧은 이름, 덱 참조 장 번호들)  — id 순서가 곧 발표 순서
SCENES = [
    ("hook", "open", "LOT 7:355는 왜 멈췄나", [18]),
    ("film", "open", "오프닝 영상", [2]),
    ("title", "open", "Si:FAB", [1]),
    ("act-pressure", "pressure", "ACT 01", []),
    ("growth", "pressure", "매출 두 배", [3]),
    ("bigtech", "pressure", "빅테크 AI 투자", [4]),
    ("shortage", "pressure", "메모리 품귀", [5]),
    ("makers", "pressure", "투자 최대, 가동은 2028 이후", [6, 7]),
    ("act-enemy", "enemy", "ACT 02", []),
    ("terms", "enemy", "FAB 용어", []),
    ("kingman", "enemy", "가동률의 함정", [11]),
    ("steps", "enemy", "수백 단계 · 수개월", [8]),
    ("explode", "enemy", "최적해도, 만능 규칙도 없다", [9, 10]),
    ("simwhy", "enemy", "계산 대신 돌려 본다", []),
    ("twin", "enemy", "미리 돌려 보고 고른다", [12, 13]),
    ("act-demo", "demo", "ACT 03", []),
    ("factory3d", "demo", "3D 가상 공장", [14]),
    ("overview", "demo", "공장 현황", [15]),
    ("qtime", "demo", "Q-time 위반 상세", [16]),
    ("trace", "demo", "LOT 7:355 수사", [17, 18, 19, 20, 21]),
    ("predict", "demo", "두 가지 ML 예측", [22, 23, 24, 25]),
    ("recap", "demo", "정리", [26]),
    ("agent", "demo", "질문 하나로", [26, 27, 28]),
    ("agent-demo", "demo", "FAB Agent AI 실제 시연", []),
    ("act-future", "future", "ACT 04", []),
    ("bmpm", "future", "BM vs PM", [29, 30, 31]),
    ("fabtimize-demo", "future", "FAB-timize 정책 비교 및 화면 시연", [33]),
    ("result", "future", "+62 LOT", [32]),
    ("report", "future", "보고서로 결정", [33]),
    ("autosend", "future", "보고서 자동 발송", [34, 35]),
    ("act-build", "build", "ACT 05", []),
    ("arch", "build", "아키텍처", [36]),
    ("infra-docker", "build", "공통 Docker 환경", [41]),
    ("infra-local", "build", "로컬 검증", [42]),
    ("infra-azure", "build", "Azure 배포", [43]),
    ("infra-cost", "build", "반복 검증 비용", [44]),
    ("infra-portability", "build", "인프라 전환", [45]),
    ("infra-scale", "build", "노드 확장", [46]),
    ("field", "close", "팹 투어에서 배운 것", [47]),
    ("rai", "close", "책임 있는 AI", [48]),
    ("next", "close", "한계와 다음", [49]),
    ("solved", "close", "다시, LOT 7:355", [50]),
    ("thanks", "close", "감사합니다", [50]),

    ("app-51", "appendix", "부록", [51]),
    ("app-52", "appendix", "부록 바로가기", [52]),
    ("app-53", "appendix", "팀 구성", [53]),
    ("app-54", "appendix", "작업별 일정", [54]),
    ("app-55", "appendix", "팀원별 타임라인", [55]),
    ("app-57", "appendix", "근거 · 멈춤 줄이기", [57]),
    ("app-58", "appendix", "ST-AWFD 판정 과정", [58, 59]),
    ("app-58b", "appendix", "ST-AWFD 입출력·구조", []),
    ("app-60", "appendix", "ST-AWFD 성능", [60]),
    ("app-61", "appendix", "WM-811K 판단 과정", [61, 62]),
    ("app-63", "appendix", "웨이퍼맵 합성", [63]),
    ("app-64", "appendix", "시뮬레이터", [64]),
    ("trust", "appendix", "믿을 수 있는 데이터", [37, 38]),
    ("app-68", "appendix", "DB 설계", [68]),
    ("app-69", "appendix", "현장 앱", [69]),
    ("app-70", "appendix", "BM 프로세스", [70]),
    ("app-71", "appendix", "PM 프로세스", [71]),
    ("app-72", "appendix", "앱 기술 스택", [72]),
    ("app-73", "appendix", "앱 설계 이유", [73]),
    ("app-cost", "appendix", "운영 비용", []),
    ("app-74", "appendix", "Agentic RAG", [74]),
    ("app-75", "appendix", "RAG 검증", [75]),
    ("ai", "appendix", "AI 분석과 DB", [39, 40]),
    ("faq", "appendix", "예상 질문", [76]),
]


def flat(items):
    for it in items:
        if it["k"] == "group":
            yield from flat(it["items"])
        else:
            yield it


def deck_title(n):
    s = S[n]
    for it in flat(s["items"]):
        b = it.get("box") or [0, 99, 0, 0]
        for p in it.get("p", []):
            if b[1] < 22 and p.get("sz", 0) >= 16 and p.get("b"):
                return p["t"].strip()
    return ""


def read_scene(sid):
    p = os.path.join(ROOT, "src", "scenes", f"{sid}.html")
    if not os.path.exists(p):
        return None, {}
    txt = open(p, encoding="utf-8").read()
    meta = {}
    m = re.match(r"\s*<!--(.*?)-->", txt, re.S)
    if m:
        for line in m.group(1).strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        txt = txt[m.end():]
    txt = re.sub(r"\{\{LOGO:(\w+):([^}]+)\}\}", logo, txt)
    txt = re.sub(r"\{\{ICON:(\w+)\}\}", icon, txt)
    if "{{SIM_SRCDOC}}" in txt:
        sim = open(os.path.join(ROOT, "assets", "sim", "fab_map.html"), encoding="utf-8").read()
        txt = txt.replace("{{SIM_SRCDOC}}", html.escape(sim, quote=True))
    return txt.replace("{{VIDEO_SRC}}", VIDEO_SRC), meta


LOGO_COLOR = {"amazon": "#FF9900", "alphabet": "#4285F4", "microsoft": "#00A4EF", "meta": "#0866FF",
              "tsmc": "#E60012", "samsung": "#1E4BD2", "skhynix": "#EA002C", "naver": "#03C75A", "skt": "#EA002C"}


def logo(m):
    key, name = m.group(1), m.group(2)
    for ext in ("svg", "png", "webp"):
        if os.path.exists(os.path.join(ROOT, "assets", "logos", f"{key}.{ext}")):
            return (f'<span class="logo-chip logo-{key}"><img class="logo-img" src="assets/logos/{key}.{ext}" '
                    f'alt="{html.escape(name)}"></span>')
    return (f'<span class="wordmark" style="--brand:{LOGO_COLOR.get(key, "#3CDBE9")}">'
            f'<i aria-hidden="true"></i>{html.escape(name)}</span>')


ICONS = {"react": 61, "unity": 62, "fabtimize": 63, "factory": 64, "kafka": 65, "flink": 66, "ml": 67, "fabric": 68,
         "postgres": 69, "fastapi": 70, "aoai": 71, "phone": 72, "powerbi": 73, "teams": 74, "agent": 75,
         "automate": 76, "sharepoint": 77, "docker": 84, "acr": 86, "files": 87, "aks": 88, "azure": 90,
         "k8s": 91, "node": 92, "sim": 45, "laptop": 83, "folder": 85}


def icon(m):
    return f'<img class="ic" src="assets/media/image{ICONS[m.group(1)]}.webp" alt="" aria-hidden="true">'


def act_card(act):
    aid, num, name, line, _ = act
    return (f'<span class="act-ghost" aria-hidden="true">{num}</span><div class="actcard"><p class="mono act-k">ACT {num}</p>'
            f'<h2 class="act-name rv">{html.escape(name)}</h2>'
            f'<p class="act-line rv" style="--i:1">{html.escape(line)}</p></div>')


def placeholder(label, refs):
    titles = " · ".join(f"{n}장 {deck_title(n)}" for n in refs)
    return (f'<div class="todo"><p class="mono todo-k">SCENE · 제작 예정</p>'
            f'<h2 class="todo-t">{html.escape(label or deck_title(refs[0]) if refs else label)}</h2>'
            f'<p class="todo-r">덱 {html.escape(titles)}</p></div>')


# 장면별 노트는 원본 덱 참조보다 우선한다. 다른 장면의 노트는 그대로 유지.
note_override_path = os.path.join(ROOT, "data", "demo-notes.json")
note_overrides = json.load(open(note_override_path, encoding="utf-8")) if os.path.exists(note_override_path) else {}
acts = {a[0]: a for a in ACTS}
parts, made = [], 0
total = sum(1 for s in SCENES if s[0] != "faq")
pos = 0
for sid, act, label, refs in SCENES:
    frag, meta = read_scene(sid)
    if sid.startswith("act-"):
        body = frag or act_card(acts[act])
        made += 1
    elif frag is not None:
        body = frag
        made += 1
    else:
        body = placeholder(label, refs)
    hidden = sid == "faq"
    if not hidden:
        pos += 1
    notes = "\n\n".join(S[n]["notes"] for n in refs if S[n]["notes"])
    notes = note_overrides.get(sid, notes)
    _nf = os.path.join(ROOT, "src", "notes", f"{sid}.txt")
    if os.path.exists(_nf):  # 장면별 발표자 노트 파일이 있으면 우선 사용
        notes = open(_nf, encoding="utf-8").read().strip()
    notes_html = html.escape(notes).replace("\n", "<br>")
    cls = ["scene"] + (["is-act"] if sid.startswith("act-") else []) + \
        (["is-todo"] if frag is None and not sid.startswith("act-") else []) + \
        ([meta["class"]] if meta.get("class") else [])
    attrs = (f'id="{sid}" class="{" ".join(cls)}" data-act="{act}" data-label="{html.escape(label)}" '
             f'data-refs="{",".join(map(str, refs))}"')
    attrs += " data-hidden" if hidden else f' data-pos="{pos}"'
    if meta.get("steps"):
        attrs += f' data-steps="{meta["steps"]}" data-every="{meta.get("every", 3200)}"'
    aria = label or (deck_title(refs[0]) if refs else sid)
    parts.append(f'<section {attrs} aria-label="{html.escape(aria)}"><div class="stage">{body}</div>'
                 f'<aside class="notes" hidden>{notes_html}</aside></section>')

nav = "".join(f'<a href="#act-{a[0]}" data-act-link="{a[0]}"><span class="mono">{a[1]}</span>{html.escape(a[4])}</a>'
              for a in ACTS if a[0] not in ("open", "close", "appendix"))
acts_json = json.dumps([{"id": a[0], "num": a[1], "name": a[4] or a[2]} for a in ACTS], ensure_ascii=False)
shell = open(os.path.join(ROOT, "src", "shell.html"), encoding="utf-8").read()
import base64

# 한 파일로 묶기: CSS·JS·장면 이미지를 index.html 안에 넣어, 어디서 열어도(더블클릭, 앱 미리보기, 메일 첨부) 깨지지 않게 한다.
css = open(os.path.join(ROOT, "src", "style.css"), encoding="utf-8").read()
for extra in ("scenes.css", "scenes2.css", "scenes3.css", "scenes4.css", "demo.css", "scenes-jihoon.css", "phone.css"):
    if os.path.exists(os.path.join(ROOT, "src", extra)):
        css += "\n" + open(os.path.join(ROOT, "src", extra), encoding="utf-8").read()
demo_cues = json.load(open(os.path.join(ROOT, "data", "demo-cues.json"), encoding="utf-8"))
focus_tracks = json.load(open(os.path.join(ROOT, "data", "demo-focus-tracks.json"), encoding="utf-8"))
js = ("window.SIFAB_DEMO_CUES = " + json.dumps(demo_cues, ensure_ascii=False) + ";\n"
      + "window.SIFAB_FOCUS_TRACKS = " + json.dumps(focus_tracks, ensure_ascii=False) + ";\n"
      + open(os.path.join(ROOT, "src", "demo.js"), encoding="utf-8").read() + "\n"
      + open(os.path.join(ROOT, "src", "app.js"), encoding="utf-8").read() + "\n"
      + open(os.path.join(ROOT, "src", "phone.js"), encoding="utf-8").read()).replace("</script", "<\\/script")  # 3D 폰 목업 (nk-phone-mockup)
shell = shell.replace('<link rel="stylesheet" href="src/style.css">', f"<style>\n{css}\n</style>")
shell = shell.replace('<script src="src/app.js"></script>', f"<script>\n{js}\n</script>")
out = (shell.replace("{{SCENES}}", "\n".join(parts)).replace("{{NAV}}", nav)
       .replace("{{TOTAL}}", str(total)).replace("{{ACTS_JSON}}", acts_json))
MIME = {"webp": "image/webp", "png": "image/png", "gif": "image/gif", "svg": "image/svg+xml", "jpg": "image/jpeg"}


def inline_img(m):
    attr, rel = m.group(1), m.group(2)
    path = os.path.join(ROOT, *rel.split("/"))
    if not os.path.exists(path):
        print("  ! 이미지 없음:", rel)
        return m.group(0)
    data = base64.b64encode(open(path, "rb").read()).decode()
    return f'{attr}="data:{MIME[rel.rsplit(".", 1)[-1].lower()]};base64,{data}"'


# 이미지는 index.html 안에 넣고, 영상(assets/video)은 용량이 커서 옆 폴더 파일로 둔다
out = re.sub(r'(src|poster)="(assets/(?:media|logos)/[^"]+)"', inline_img, out)
assert "src/style.css" not in out and "src/app.js" not in out, "CSS/JS 인라인 실패"
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(out)
print(f"  한 파일 크기: {len(out.encode('utf-8')) / 1e6:.2f} MB")
print(f"index.html: 장면 {len(SCENES)}개 (발표 {total}), 제작 {made} / 자리표시 {len(SCENES) - made}")
