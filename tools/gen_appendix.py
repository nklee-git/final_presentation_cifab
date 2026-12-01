"""부록 장면(src/scenes/app-*.html) 생성기 v2.

덱 51~76장 내용을 새 디자인으로 다시 짠다. 이미지를 그대로 붙이지 않고 HTML·SVG·canvas로 다시 그린다.
(앱 화면·보고서처럼 원래 화면 캡처인 것만 이미지로 쓴다.)
사용: python tools/gen_appendix.py && python tools/build.py
"""
import glob
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "scenes")


def head(k, title, sub=""):
    s = ('<p class="k rv">APPENDIX · ' + k + '</p>'
         '<h2 class="h-m rv ap-title" style="--i:1">' + title + '</h2>')
    if sub:
        s += '<p class="p-s rv ap-sub" style="--i:2">' + sub + '</p>'
    return s


def page(k, title, body, sub="", src="", meta="", sowhat=""):
    m = ("<!--\n" + meta + "\n-->\n") if meta else ""
    s = m + '<div class="pad ap">' + head(k, title, sub) + '<div class="ap-body rv" style="--i:3">' + body + '</div>'
    if sowhat:
        s += '<p class="sowhat rv" style="--i:5;margin-top:calc(var(--u)*18)"><span class="mono">SO WHAT</span>' + sowhat + '</p>'
    s += '</div>'
    if src:
        s += '<p class="src">' + src + '</p>'
    return s


P = {}

# ---------------------------------------------------------------- 표지 · 바로가기
P["app-51"] = ('<span class="act-ghost" aria-hidden="true">A</span><div class="actcard"><p class="mono act-k">APPENDIX</p>'
               '<h2 class="act-name rv">부록</h2><p class="act-line rv" style="--i:1">팀 · 근거 · ML 모델 · 시뮬레이터 · DB · 현장 앱 · 운영 비용 · RAG 에이전트</p></div>')

P["app-51"] += (
    '<a class="appendix-qr" href="#app-52" data-jump="app-52">'
    '<img src="assets/media/appendix-qr.png" alt="발표 자료 부록 목차로 이동하는 QR 코드">'
    '<span>부록 목차 열기</span></a>'
)

toc = [("01", "팀 · 일정", "app-53"), ("02", "근거 자료", "app-57"), ("03", "ML · 공정 이상 탐지", "app-58"),
       ("04", "ML · 웨이퍼 불량 패턴", "app-61"), ("05", "시뮬레이터", "app-64"), ("06", "DB 설계", "app-68"),
       ("07", "현장 앱", "app-69"), ("08", "운영 비용", "app-cost"), ("09", "RAG 에이전트", "app-74")]
P["app-52"] = page("바로가기", "필요한 근거로 바로 이동하세요",
                   '<div class="ap-toc">' + "".join('<a class="panel" href="#' + h + '" data-jump="' + h + '"><span class="n">' + n + '</span><b>' + t + '</b><i aria-hidden="true">→</i></a>' for n, t, h in toc) + '</div>')

# ---------------------------------------------------------------- 팀 (조직도)
def person(role, name, task, tone):
    return ('<div class="org-card ' + tone + '"><span class="org-role mono">' + role + '</span><b>' + name + '</b><small>' + task + '</small></div>')


P["app-53"] = page("팀", "7명이 하나의 데이터 흐름을 나눠 맡았습니다",
                   '<div class="org">'
                   '<div class="org-row one">' + person("BUSINESS &amp; DATA ANALYSIS", "이나경", "요구사항 · 비용 분석 · ECO · BI", "gray") + '</div>'
                   '<div class="org-row three">' + person("WEB APPLICATION", "김이레", "공정 모니터링 대시보드", "blue") +
                   person("MOBILE APPLICATION &amp; API", "이지훈", "현장 장애 대응 앱 및 백엔드", "blue") +
                   person("3D VISUALIZATION &amp; MEDIA", "최형찬", "Unity 3D 배치도 및 영상 편집", "blue") + '</div>'
                   '<div class="org-row two">' + person("MACHINE LEARNING", "김지수", "ML 모델 서빙 및 추론 데이터", "violet") +
                   person("AGENTIC AI", "김창연", "Agentic RAG 및 AI 분석", "violet") + '</div>'
                   '<div class="org-row one">' + person("DATA PLATFORM &amp; CLOUD INFRASTRUCTURE", "박준용", "Simulator · Kafka · Flink · PostgreSQL · ACR · AKS", "teal") + '</div>'
                   '</div>')

# ---------------------------------------------------------------- 일정 (간트)
WEEKS = ["10/29~11/04", "11/05~11/11", "11/12~11/18", "11/19~11/25", "11/26~12/01"]


def gantt(rows, weeks=WEEKS, end_label="12/01 프로젝트 종료", end_pos=95.7):
    head_ = '<div class="gt-head"><span></span>' + "".join('<span class="mono">' + w + '</span>' for w in weeks) + '</div>'
    body = ""
    for i, (label, sub, bars) in enumerate(rows):
        bs = "".join('<i class="gt-bar ' + c + '" style="--l:' + str(l) + ';--w:' + str(w) + ';--i:' + str(i) + '">' + (t or '') + '</i>' for l, w, c, t in bars)
        body += ('<div class="gt-row"><span class="gt-label"><b>' + label + '</b>' + (('<small>' + sub + '</small>') if sub else '') + '</span>'
                 '<span class="gt-track">' + bs + '</span></div>')
    return ('<div class="gantt" style="--cols:' + str(len(weeks)) + '">' + head_ + body +
            '<span class="gt-end" style="--x:' + str(end_pos) + '"><b class="mono">◆ ' + end_label + '</b></span></div>')


sched = [("요구사항 및 시스템 설계", "", [(0, 20.0, "plan", "")]),
         ("웹 모니터링 대시보드", "", [(0, 74.3, "dev", "")]),
         ("ML 모델 서빙 및 데이터 생성", "", [(0, 60.0, "dev", "")]),
         ("Agentic RAG 개발 및 연동", "", [(0, 77.1, "dev", "")]),
         ("시뮬레이터 및 디지털 트윈", "", [(14.3, 48.6, "dev", "")]),
         ("iOS 앱 및 장애 대응 API", "", [(14.3, 68.6, "dev", "")]),
         ("비용 산정 및 ECO 분석", "", [(14.3, 48.6, "dev", "")]),
         ("Azure ACR·AKS 마이그레이션", "", [(40.0, 42.9, "int", "")]),
         ("서비스 통합 및 검증", "", [(42.9, 40.0, "int", "")]),
         ("발표자료 제작 및 취합", "", [(71.4, 11.4, "pres", "")]),
         ("최종 발표 준비", "", [(83.3, 14.3, "pres", "")])]
P["app-54"] = page("일정", "5주 동안 설계 → 개발 → 통합 → 발표 순으로 겹쳐 달렸습니다",
                   gantt(sched) +
                   '<div class="gt-legend"><span><i class="plan"></i>설계</span><span><i class="dev"></i>개발</span><span><i class="int"></i>통합·이식</span><span><i class="pres"></i>발표</span></div>')

T = [(0, 20.0), (20.0, 20.0), (40.0, 40.0)]
members = [("김이레", "Frontend", ["지표 설계", "대시보드 개발", "UI/UX 고도화"]),
           ("김지수", "Machine Learning", ["모델 서빙", "합성 데이터 생성", "ML 분석 및 검증"]),
           ("김창연", "Agentic AI", ["RAG 설계", "Agentic RAG 개발", "데이터 연동 및 통합"]),
           ("박준용", "Data Platform", ["아키텍처 설계", "시뮬레이터 개발", "서비스 통합 및 AKS 배포"]),
           ("이나경", "Business Analysis", ["요구사항 분석", "비용계산 엔진", "비용 검증 및 BI"]),
           ("이지훈", "Backend &amp; Mobile", ["앱·API 설계", "iOS 및 API 개발", "클라우드 이식·앱 연동"])]
rows = [(n, r, [(T[k][0], T[k][1], ["plan", "dev", "int"][k], t) for k, t in enumerate(ts)]) for n, r, ts in members]
rows.append(("최형찬", "3D Visualization &amp; Media", [(0, 59.4, "dev", "Unity 기반 FAB 3D 배치도 제작"), (60.0, 20.0, "int", "영상 제작·편집")]))
P["app-55"] = page("일정", "팀원별로는 이렇게 흘러갔습니다",
                   '<div class="gt-wrap">' + gantt(rows, weeks=["10/29~11/04", "11/05~11/11", "11/12~11/18", "11/19~11/26", "11/27~12/01"], end_pos=99) +
                   '<span class="gt-all" aria-hidden="true"><b>최종 발표 준비</b><small>전원 공통</small></span></div>')

# ---------------------------------------------------------------- 근거 (덱 57)
P["app-57"] = page("근거 자료", "멈추는 시간을 줄이면, 같은 장비로 더 많이 만듭니다",
                   '<div class="ev">'
                   '<div class="panel ev-card"><span class="n">연구 ① · 예방정비 대상 조정 + 실시간 모니터링</span>'
                   '<div class="ev-pair"><div><small>이전</small><b class="num">13.6<i>%</i></b></div><span class="ev-arrow"></span><div><small>이후</small><b class="num hl">11.3<i>%</i></b></div></div>'
                   '<div class="ev-meter"><i style="--w:100"></i><i class="after" style="--w:83"></i></div>'
                   '<p>비계획 정지율 <b class="hl">−2.3%p</b> · 세비야대 학위논문</p></div>'
                   '<div class="panel ev-card"><span class="n">연구 ② · 조치 절차 개선 (웨이퍼 프로빙)</span>'
                   '<div class="ev-pair"><div><small>이전</small><b class="num">1,980<i>분</i></b></div><span class="ev-arrow"></span><div><small>이후</small><b class="num hl">580<i>분</i></b></div></div>'
                   '<div class="ev-meter"><i style="--w:100"></i><i class="after" style="--w:29"></i></div>'
                   '<p>이상 발생 시 평균 정지시간 <b class="hl">−71%</b> · Sensors, 2024</p></div>'
                   '<div class="panel ev-card link"><span class="n">그래서 Si:FAB은</span>'
                   '<p class="ev-big">고장 후 정비(BM)를<br><span class="hl">예방정비(PM)</span>로 바꾸면<br>얼마나 나아지는지<br>미리 돌려 봤습니다</p>'
                   '<a class="ev-go" href="#result" data-jump="result">본편 결과 +62 LOT →</a></div>'
                   '</div>',
                   sub="오프닝 영상과 본편 “예방정비 A/B” 장면의 근거입니다.",
                   src="SMT2020 기반 FAB 모델에 실시간 스케줄러·디스패처를 연계해 생산량과 납기를 개선한 연구도 있습니다 (한국CDE학회, 2025)")

# ---------------------------------------------------------------- ML ① ST-AWFD 판정 과정
SENS = ""
import math
for k in range(6):
    pts = []
    for x in range(0, 101):
        base = 50 + 9 * math.sin(x / 9 + k) + 4 * math.sin(x / 3.1 + k * 2)
        if k == 2 and 58 < x < 80:
            base += 34 * math.sin((x - 58) / 22 * math.pi)
        pts.append(f"{x * 8:.0f},{(base + k * 3):.1f}")
    SENS += '<polyline class="sl' + (' bad' if k == 2 else '') + '" style="--i:' + str(k) + '" points="' + " ".join(pts) + '"/>'
P["app-58"] = page("ML · 공정 이상 탐지 (ST-AWFD)", "센서 20개가 평소와 다르게 움직이면, 출고 전에 잡아냅니다",
                   '<div class="aw">'
                   '<div class="panel aw-chart"><span class="n">공정 실행 1건 · 센서 신호 (개념 그림)</span>'
                   '<svg viewBox="0 0 800 140" preserveAspectRatio="none" class="aw-svg" role="img" aria-label="정상 범위 띠 안에서 움직이던 센서 하나가 중간에 범위를 크게 벗어나는 개념 그림">'
                   '<rect class="band" x="0" y="34" width="800" height="62"/><text x="6" y="30">정상 범위 (학습 정상 데이터 3σ)</text>' + SENS +
                   '<rect class="hit" x="470" y="0" width="170" height="140"/></svg>'
                   '<div class="aw-steps">'
                   '<div class="aw-step"><span class="mono">01 입력</span><b>센서 20개 + 경과 시간</b><small>Step 1·2 기록</small></div>'
                   '<div class="aw-step"><span class="mono">02 단변량</span><b>3σ 벗어난 개수</b><small>평균·편차·범위·최소·최대</small></div>'
                   '<div class="aw-step"><span class="mono">03 다변량</span><b>정상 영역 밖 비율</b><small>OCSVM · 6σ 넘으면 경보</small></div>'
                   '</div></div>'
                   '<div class="panel aw-score"><span class="n">04 · 판정</span>'
                   '<div class="aw-gauge" role="img" aria-label="점수가 임계값 115.84를 넘으면 이상"><i class="aw-fill"></i><span class="aw-th"><b>임계값 115.84</b></span></div>'
                   '<div class="aw-out"><span><b class="mono">0</b>정상</span><span class="bad"><b class="mono">1</b>이상</span><span><b class="mono">−1</b>판정 불가</span></div>'
                   '<p>임계값 = 학습 정상 데이터 점수의 <b>99% 분위수</b>.<br>점수는 확률이 아닙니다.</p></div>'
                   '</div>',
                   sowhat="불량 웨이퍼가 다음 공정으로 넘어가기 전에, 이상한 공정 실행을 자동으로 걸러 냅니다.",
                   src="UVA+MVA 앙상블 · Furnari et al., Sensors 2021 · STMicroelectronics 공개 데이터 · 위 신호 그래프는 원리 설명용 개념 그림")

# ---------------------------------------------------------------- ML ①-2 ST-AWFD 입출력·구조 명세
P["app-58b"] = page("ML · 공정 이상 탐지 (ST-AWFD)", "센서 20개를 입력받아 정상 · 이상 · 판정 불가를 출력합니다",
                    '<div class="awf">'
                    '<div class="awf-node"><span class="mono">01 입력</span><b>공정 실행 1건</b><small>Step 1·2 센서 기록</small></div><i class="ap-arrow awf-a"></i>'
                    '<div class="awf-node"><span class="mono">02 전처리</span><b>시간순 정렬</b><small>거의 상수인 변수 제외</small></div><i class="ap-arrow awf-a"></i>'
                    '<div class="awf-col">'
                    '<div class="awf-node"><span class="mono">03 UVA · 변수 하나씩</span><b>정상 기준 3σ 이탈 개수</b><small>평균 · 표준편차 · 범위 · 최솟값 · 최댓값</small></div>'
                    '<div class="awf-node"><span class="mono">03 MVA · 변수 전체</span><b>단계별 One-Class SVM</b><small>영역 밖 행 비율이 정상보다 6σ 초과 시 경보</small></div></div><i class="ap-arrow awf-a"></i>'
                    '<div class="awf-node"><span class="mono">04 앙상블</span><b>두 결과를 합친 총점</b><small>anomaly_score</small></div><i class="ap-arrow awf-a"></i>'
                    '<div class="awf-node dec"><span class="mono">05 판정</span><b>총점 &gt; 임계값</b><small>학습 정상의 99% 분위수</small></div><i class="ap-arrow awf-a"></i>'
                    '<div class="awf-col out"><div class="awf-out bad"><b class="mono">1</b>이상</div><div class="awf-out"><b class="mono">0</b>정상</div></div>'
                    '</div>'
                    '<p class="awf-skip"><span class="mono">예외</span>입력에 Step 1 또는 2 기록이 없으면 <b>−1 판정 불가</b>로 처리합니다.</p>'
                    '<div class="ap-grid2" style="margin-top:calc(var(--u)*18)">'
                    '<div class="panel" style="padding:calc(var(--u)*14) calc(var(--u)*20)"><span class="n">입력</span>'
                    '<table class="ap-tbl wide"><thead><tr><th>항목</th><th>뜻</th></tr></thead><tbody>'
                    '<tr><td>MaterialID</td><td>한 번의 공정 실행 단위 번호 (익명화된 정수)</td></tr>'
                    '<tr><td>StepID</td><td>공정 단계 (1 또는 2)</td></tr>'
                    '<tr><td>duration_ms</td><td>공정 전체 기준 0~1로 정규화된 경과 시간</td></tr>'
                    '<tr><td>feature_1 ~ 20</td><td>센서 변수 20개 (의미 비공개, 표준화된 값)</td></tr></tbody></table></div>'
                    '<div class="panel" style="padding:calc(var(--u)*14) calc(var(--u)*20)"><span class="n">출력</span>'
                    '<table class="ap-tbl wide"><thead><tr><th>값</th><th>뜻</th></tr></thead><tbody>'
                    '<tr><td class="mono">0</td><td>정상</td></tr>'
                    '<tr><td class="mono">1</td><td>이상</td></tr>'
                    '<tr><td class="mono">−1</td><td>판정 불가 (Step 1 또는 2 기록 없음)</td></tr></tbody></table></div>'
                    '</div>',
                    src="UVA+MVA 앙상블 · Furnari et al., Sensors 2021 · STMicroelectronics 공개 데이터")

# ---------------------------------------------------------------- ML ② 성능 (604건 점)
P["app-60"] = page("ML · 공정 이상 탐지 (ST-AWFD)", "이상 367건은 하나도 놓치지 않았고, 오경보는 12건이었습니다",
                   '<div class="dots-wrap">'
                   '<div class="panel dots-card"><span class="n">평가 604건 · 점 하나가 공정 실행 1건</span>'
                   '<div class="dotgrid" data-dots="367,0,12,225" role="img" aria-label="실제 이상 367건 모두 탐지, 놓친 이상 0건, 실제 정상 237건 중 12건 오경보, 225건 정상 판정"></div>'
                   '<div class="dot-legend"><span><i class="tp"></i>이상을 이상으로 · 367</span><span><i class="fn"></i>놓친 이상 · 0</span><span><i class="fp"></i>정상인데 경보 · 12</span><span><i class="tn"></i>정상을 정상으로 · 225</span></div></div>'
                   '<div style="display:grid;gap:calc(var(--u)*14);align-content:center">'
                   '<div class="stat"><p class="v num hl">100<small>%</small></p><p class="l">이상 탐지율 · 모든 시드에서 100%</p></div>'
                   '<div class="stat"><p class="v num">5.1<small>%</small></p><p class="l">오경보율 12 / 237 (seed 0)</p><p class="mono" style="margin:calc(var(--u)*4) 0 0;font-size:calc(var(--u)*17);color:var(--ink-3)">95% 구간 2.9 ~ 8.6%</p></div>'
                   '<div class="panel" style="padding:calc(var(--u)*16) calc(var(--u)*18)"><span class="n">시드 0~7 반복 시 오경보율</span>'
                   '<div class="range"><span class="rg-bar" style="--a:3.8;--b:15.2"></span><span class="rg-med" style="--m:12.7"></span></div>'
                   '<p class="mono" style="margin:calc(var(--u)*6) 0 0;font-size:calc(var(--u)*17);color:var(--ink-2)">3.8% ─ 중앙값 12.7% ─ 15.2%</p>'
                   '<p class="mono" style="margin:calc(var(--u)*4) 0 0;font-size:calc(var(--u)*16);color:var(--ink-3)">임계값 81.7 ~ 151.9 · AUROC 0.993 ~ 0.994</p></div>'
                   '<p class="mono" style="margin:0;font-size:calc(var(--u)*17);color:var(--ink-3)">F1 0.984 · 정확도 0.980<br>AUROC 0.993 · 정밀도 0.968</p></div>'
                   '</div>',
                   sowhat="놓치는 이상은 없게 맞췄고, 대신 생기는 몇 건의 오경보는 담당자가 확인합니다.")

# ---------------------------------------------------------------- ML ③ WM-811K 판단 과정 (선택한 패턴으로 특징을 실제 계산)
wm = ["Center", "Donut", "Edge-Loc", "Edge-Ring", "Loc", "Near-full", "Random", "Scratch"]
wmd = ["중앙에 집중", "안쪽 고리 형태", "가장자리 한쪽", "가장자리 고리", "특정 영역에 국소", "거의 전부 불량", "불규칙하게 흩어짐", "선·긁힌 자국"]
P["app-61"] = page("ML · 웨이퍼 불량 패턴 (WM-811K)", "불량이 찍힌 모양을 숫자로 바꿔, 8가지 중 하나로 읽습니다",
                   '<div class="wmx" data-wmx>'
                   '<div class="wmx-pick" role="group" aria-label="불량 패턴 고르기">' + "".join('<button type="button" class="wm-thumb" data-wm="' + t + '" data-desc="' + d + '"><canvas aria-hidden="true"></canvas><span>' + t + '</span></button>' for t, d in zip(wm, wmd)) + '</div>'
                   '<div class="wmx-flow">'
                   '<div class="panel wmx-step"><span class="mono n">01 입력 · 웨이퍼맵</span><canvas class="wmx-map" aria-hidden="true"></canvas><p class="wmx-name">Edge-Loc</p></div><span class="ap-arrow"></span>'
                   '<div class="panel wmx-step"><span class="mono n">02 특징 59개</span>'
                   '<div class="feat"><small>영역별 불량 밀도 · 13</small><div class="wmx-dens"></div></div>'
                   '<div class="feat"><small>방향별 투영 (Radon) · 40</small><svg class="wmx-radon" viewBox="0 0 200 60" preserveAspectRatio="none" aria-hidden="true"><polyline/></svg></div>'
                   '<div class="feat"><small>형태 (Geometry) · 6</small><div class="wmx-geo mono"></div></div></div><span class="ap-arrow"></span>'
                   '<div class="panel wmx-step"><span class="mono n">03 앙상블 · Soft Voting</span>'
                   '<div class="vote"><span>LR</span><span>RF</span><span>GB</span></div><p class="wmx-arrow">↓ 클래스별 확률을 가중 합산</p>'
                   '<p class="wmx-out"><span class="mono">출력</span><b class="wmx-name2">Edge-Loc</b></p></div>'
                   '</div></div>',
                   sowhat="모양이 다르면 의심할 공정이 달라집니다. 엔지니어가 원인 공정을 좁히는 출발점이 됩니다.",
                   src="왼쪽 8개는 패턴 설명용 합성 맵 · 밀도·투영·형태 값은 고른 맵에서 바로 계산 · 학습 데이터 811,457장 (Wu et al., IEEE TSM 2015)")

# ---------------------------------------------------------------- ML ④ 웨이퍼맵 합성 (단계 연출)
synth = [("01", "원본에서 웨이퍼 영역·불량 분포 선택"), ("02", "같은 형태 그룹에서 불량 밀도 결정"),
         ("03", "공간 분포대로 불량이 모이는 영역 생성"), ("04", "나머지 불량 칩을 위치별 가중치로 배치"),
         ("05", "빈 영역은 정상 칩으로 채우기"), ("06", "완성된 맵을 WM 모델에 입력")]
P["app-63"] = page("ML · 웨이퍼맵 합성", "FAB 이벤트마다, 실제 분포를 닮은 새 웨이퍼맵을 만듭니다",
                   '<div class="syn">'
                   '<div class="panel syn-canvas"><canvas data-synth aria-label="웨이퍼맵이 단계별로 합성되는 과정" role="img"></canvas><span class="syn-tag mono"></span></div>'
                   '<div class="clues syn-list">' + "".join('<button class="clue" type="button" data-goto="' + str(i) + '"><span class="no">' + n + '</span><span><b>' + t + '</b></span></button>' for i, (n, t) in enumerate(synth)) + '</div>'
                   '</div>',
                   meta="steps: 5\nevery: 1700",
                   sowhat="무작위로 찍지 않고 원본의 공간 분포를 따라가서, 불량 모양이 살아 있는 맵이 모델에 들어갑니다.",
                   src="최종 클래스는 WM 모델이 판단합니다 · 그림은 합성 과정을 단계별로 보여 주는 재현")

# ---------------------------------------------------------------- 시뮬레이터 (팀 공정지도 HTML)
P["app-64"] = ('<div class="pad ap sim-pad"><p class="k rv">APPENDIX · 시뮬레이터</p>'
               '<h2 class="h-m rv ap-title" style="--i:1">연구용 표준 공장 “SMT2020”을<br><span class="hl">움직이는 가상 FAB</span>으로</h2>'
               '<div class="sim-note rv" style="--i:2">'
               '<p class="mono n">SMT2020이 뭔가요?</p>'
               '<p>반도체 스케줄링 연구에서 함께 쓰는 <b>표준 가상 공장 데이터</b>입니다. 제품별 공정 경로, 장비 그룹, 정비 규칙이 정해진 “룰북”이에요 <span class="dim">(IEEE TSM, 2020)</span>.</p>'
               '<p>공장 배치와 OHT 레일은 <b>SMAT2022</b> <span class="dim">(WSC, 2022)</span>를 따랐습니다.</p>'
               '<div class="sim-stats"><span><b>1,045</b>장비</span><span><b>200</b>OHT</span><span><b>11km</b>레일</span><span><b>300×153m</b>공장</span></div>'
               '<p class="mono" style="color:var(--ink-3);font-size:calc(var(--u)*16)">오른쪽 지도: 실제 시뮬레이션 기록 재생 · 직접 조작 가능</p></div></div>'
               '<div class="sim-box rv" style="--i:3"><iframe class="sim-frame" title="FAB 설계도 OHT 운송 재생" srcdoc="{{SIM_SRCDOC}}" loading="lazy"></iframe></div>')

# ---------------------------------------------------------------- DB
dbs = [("fab_ops", "공장에서 지금 벌어지는 일", "Flink · ML", "웹 API · RAG · 앱 Poller",
        ["lot_state · lot_events", "visits · executions", "tool_state · vehicle_state", "transfers · oht_blocked_intervals", "daily_lot_flow · daily_queue · daily_oht", "ml_prediction_jobs · ml_generated_inputs"]),
       ("fab_rag", "AI가 근거로 쓰는 문서와 기록", "RAG 에이전트", "RAG 에이전트",
        ["documents (SOP·매뉴얼)", "query_log · query_sources", "investigation_snapshots", "historical_lots", "analysis_observations"]),
       ("incident_app", "현장 장애 대응 업무", "앱 API · Poller", "장애관리 앱",
        ["장애 이벤트 · 작업 배정", "정비 결과 보고 · 체크리스트", "관리자 승인 · 반려 이력", "RAG 연결: incident_binding"]),
       ("fab_ab", "A/B 시나리오 결과 (AB Gold)", "시나리오 파이프라인", "Fabric(읽기 전용) · RAG",
        ["gold_daily_kpi · gold_ab_summary", "gold_cqt_kpi · gold_waiting_kpi", "gold_maintenance_kpi", "gold_product_output", "gold_ab_value · load_log"])]
P["app-68"] = page("DB 설계", "PostgreSQL 한 서버, 용도가 다른 DB 4개",
                   '<div class="dbx">' + "".join(
                       '<div class="panel dbx-col" style="--i:' + str(i) + '">'
                       '<div class="dbx-h">{{ICON:postgres}}<span><b class="mono">' + n + '</b><small>' + d + '</small></span></div>'
                       '<div class="dbx-io"><span class="w">쓰기</span>' + w + '</div>'
                       '<ul class="dbx-t mono">' + "".join('<li>' + t + '</li>' for t in ts) + '</ul>'
                       '<div class="dbx-io"><span class="r">읽기</span>' + r + '</div></div>' for i, (n, d, w, r, ts) in enumerate(dbs)) + '</div>',
                   sub="Azure Database for PostgreSQL 17.11 · 쓰는 쪽과 읽는 쪽을 DB마다 나눠, 서로의 변경이 번지지 않게 했습니다.",
                   src="테이블명: 팀 저장소 database/migrations, services/rag/sql, analytics/ab-gold DDL 기준 · incident_app은 앱 백엔드 스키마 요약")


# ---------------------------------------------------------------- 현장 앱 (3D 폰 목업 · nk-phone-mockup)
# 폰은 src/phone.css·phone.js 가 그리는 3D 물체: 들어올 때 움직임(data-from), 떠 있기(float), 마우스 기울기(tilt),
# 발표 단계(→ 키)마다 화면 전환(data-only) + 각도 전환(data-step-angles), 탭 위치 표시(ph-tap)
def bigphone(screens, steps, title, sub, meta_every=2600, sowhat="", angles="hero", enter="rise", finish="black", back=None):
    imgs = "".join('<img data-only="' + ",".join(map(str, only)) + '" src="assets/media/' + img + '" alt="' + alt + '">' for img, alt, only in screens)
    taps = "".join('<i class="ph-tap" data-only="' + str(k) + '" style="--x:' + str(x) + ';--y:' + str(y) + '"></i>' for k, (x, y) in enumerate(s[2] for s in steps) if x is not None)
    lst = "".join('<button class="clue" type="button" data-goto="' + str(i) + '"><span class="no">' + str(i + 1) + '</span><span><small class="mono who">' + who + '</small><b>' + t + '</b><small>' + d + '</small></span></button>'
                  for i, (who, (t, d), _) in enumerate((s[0], s[1], s[2]) for s in steps))
    first = angles.split(",")[0].strip()
    # 뒤에 한 대 더(분위기용): 다른 각도의 은색 폰, 첫 화면 고정
    behind = ('<div class="ph ph-native-shot app-ph-back" data-angle="' + back[1] + '" data-from="far" data-delay="500" data-motion="float" data-finish="silver" data-shadow="none" aria-hidden="true">'
              '<img src="assets/media/' + back[0] + '" alt=""></div>') if back else ''
    return ("<!--\nsteps: " + str(len(steps) - 1) + "\nevery: " + str(meta_every) + "\n-->\n"
            '<div class="pad ap app-phone"><p class="k rv">APPENDIX · 현장 앱</p><h2 class="h-m rv ap-title" style="--i:1">' + title + '</h2>'
            '<p class="p-s rv ap-sub" style="--i:2">' + sub + '</p>'
            '<div class="clues phone-steps rv" style="--i:3">' + lst + '</div>' +
            (('<p class="sowhat rv" style="--i:4;margin-top:auto;max-width:calc(var(--u)*780)"><span class="mono">SO WHAT</span>' + sowhat + '</p>') if sowhat else '') +
            '</div>' + behind +
            '<div class="ph ph-native-shot app-ph" data-angle="' + first + '" data-step-angles="' + angles + '" data-from="' + enter + '" data-tilt="10" data-motion="float" '
            'data-finish="' + finish + '" data-change="slide" aria-hidden="true">' + imgs + taps + '</div>')


P["app-69"] = bigphone(
    [("image110.webp", "홈 화면", [0, 1]), ("image111.webp", "장애 이벤트 목록", [2, 3])],
    [("작업자 · 관리자", ("홈 화면", "오늘 처리할 장애와 작업을 한눈에"), (None, None)),
     ("실시간", ("고장 알림", "설비 고장이 감지되면 바로 목록에"), (50, 40)),
     ("작업자", ("장애 이벤트 목록", "설비 · 고장 유형 · 경과 시간"), (None, None)),
     ("작업자 · 관리자", ("사후정비 · 예방정비", "같은 앱에서 두 흐름 모두"), (50, 30))],
    "설비 고장 감지에서 현장 정비 업무까지, 폰 하나로", "모바일 기반 설비 정비 관리 · SwiftUI · Auth0",
    sowhat="대시보드는 관리자의 눈, 앱은 현장 작업자의 손입니다.",
    angles="hero, hero-r, hero, front", enter="spinin", back=("image113.webp", "hero-r"))

P["app-70"] = bigphone(
    [("image111.webp", "작업 확인 화면", [0]), ("image112.webp", "설비 위치 화면", [1]), ("image113.webp", "정비 결과 보고 화면", [2]), ("image114.webp", "관리자 승인 화면", [3])],
    [("작업자", ("작업 확인", "고장 정보를 보고 작업을 수락"), (50, 86)),
     ("작업자", ("설비 위치 확인", "FAB 안 대상 설비를 지도에서"), (50, 86)),
     ("작업자", ("정비 및 결과 보고", "고장 유형별 체크리스트"), (50, 86)),
     ("관리자", ("승인 · 반려", "장애 조치 내역을 검토"), (50, 86))],
    "사후정비(BM): 고장이 난 뒤, 현장에서 끝까지", "작업자 → 관리자 · 한 장면씩 눌러 넘어갑니다",
    sowhat="누가, 언제, 무엇을 했는지가 기록으로 남아 인수인계와 검토가 쉬워집니다.",
    angles="hero, hero-r, hero, front", enter="rise")

P["app-71"] = bigphone(
    [("image116.webp", "작업 이력 화면", [0]), ("image115.webp", "예방정비 요청 화면", [1]), ("image117.webp", "정비 일정 등록 화면", [2])],
    [("작업자 · 관리자", ("작업 이력 확인", "설비별 정비 기록을 보고"), (50, 86)),
     ("작업자 · 관리자", ("예방정비 요청", "고장 전에 정비를 요청"), (50, 86)),
     ("관리자", ("승인 · 일정 등록", "정비 일정을 확정"), (None, None))],
    "예방정비(PM): 고장 나기 전에 먼저", "고장 후 대응에서 사전 예방으로",
    sowhat="본편 A/B에서 이득을 확인한 바로 그 예방정비를, 현장에서 실제로 돌리는 화면입니다.",
    angles="hero-r, hero, front", enter="drop", finish="silver")

stack = [("Mobile Client", "SwiftUI", "장애 조회, 작업 수행, 관리자 검토"), ("Authentication", "Auth0", "사용자 인증, 권한 관리, M2M 인증"),
         ("Backend API", "FastAPI", "장애 및 작업 상태 관리"), ("Event Detection", "Python Poller", "PostgreSQL 기반 장애 감지·등록"),
         ("Source DB", "PostgreSQL fab_ops", "장애 이벤트 원천 데이터"), ("Application DB", "PostgreSQL incident_app", "장애 대응 업무 데이터"),
         ("Infrastructure", "Azure AKS", "API · Poller 컨테이너 운영"), ("Container Registry", "Azure ACR", "백엔드 이미지 저장·배포")]
P["app-72"] = page("현장 앱", "앱 기술 스택과 역할",
                   '<table class="ap-tbl wide"><thead><tr><th>계층</th><th>기술</th><th>주요 역할</th></tr></thead><tbody>' +
                   "".join('<tr><td>' + a + '</td><td class="mono hl">' + b + '</td><td>' + c + '</td></tr>' for a, b, c in stack) + '</tbody></table>')


def cards(items, cols=3):
    s = '<div class="ap-cards" style="--cols:' + str(cols) + '">'
    for n, h, p in items:
        s += '<div class="panel ap-card"><span class="n">' + n + '</span><h3>' + h + '</h3><p>' + p + '</p></div>'
    return s + '</div>'


P["app-73"] = page("현장 앱", "앱 아키텍처를 이렇게 정한 이유",
                   cards([("01", "PostgreSQL 폴링", "장애 대응은 초저지연이 필수가 아니어서 Kafka 직접 구독 대신 기존 DB를 활용하고 운영 복잡도를 줄였습니다."),
                          ("02", "Thin Client", "업무 로직을 API에 모아 데이터 일관성을 지키고, 앱 재배포 없이 정책을 바꿀 수 있습니다."),
                          ("03", "DB 분리", "시뮬레이션 데이터와 장애 대응 업무 데이터를 나눠 서로의 변경 영향을 줄였습니다."),
                          ("04", "인프라 재사용", "기존 AKS·ACR을 재사용해 추가 비용 없이 독립적인 배포 환경을 확보했습니다.")], cols=2))

P["app-cost"] = page("운영 비용", "서비스 인프라 비용 (Korea Central)",
                     '<figure class="ap-fig light"><img src="assets/media/rep_ab6.webp" alt="Power BI 보고서 6쪽: 서비스 인프라 비용 비교" loading="lazy"></figure>',
                     src="Power BI Monthly A/B 보고서 6쪽 · 이나경")

P["app-74"] = page("RAG 에이전트", "Agentic RAG: 조회 · 관측 · 판단의 반복",
                   '<div class="ap-loop">'
                   '<div class="panel lp">{{ICON:react}}<b>React /agent</b><small>질문 · 대상 · 기간 선택</small></div><span class="ap-arrow"></span>'
                   '<div class="panel lp">{{ICON:fastapi}}<b>FastAPI</b><small>권한·범위 · 스냅샷 고정</small></div><span class="ap-arrow"></span>'
                   '<div class="panel lp core"><b>AgentRunner</b><small>질문·도구·관측 구성<br>반복 또는 종료 결정</small>'
                   '<div class="lp-loop"><span>{{ICON:aoai}} Azure OpenAI · 행동 선택</span><span class="mono">맥락 ⇄ 행동</span><span>{{ICON:ml}} 읽기 전용 조회 도구 · 서버 검증</span></div></div><span class="ap-arrow"></span>'
                   '<div class="panel lp">{{ICON:agent}}<b>Answer Guard</b><small>인용·수치·업무 의미 검사<br>필요하면 재작성</small></div><span class="ap-arrow"></span>'
                   '<div class="panel lp">{{ICON:postgres}}<b>저장 · 응답</b><small>분석 스냅샷 · 출처 SHA · 재열기</small></div></div>'
                   '<p class="ap-callout">근거 공급자: 운영 API · 기간 기록 · ML 결과 · BM25 문서 · A/B JSON · 가정 비용 — LLM이 다음 행동을 고르고, 서버가 도구를 실행해 관측을 돌려줍니다.</p>',
                   src="AR65 · 도구 호출 최대 12회 · 플래너 반복 최대 22회 · 전체 마감 120초")

P["app-75"] = page("RAG 에이전트", "기술 정체성과 검증",
                   '<div class="cols4" style="margin-bottom:calc(var(--u)*22)">'
                   '<div class="stat"><p class="v num hl">3,135</p><p class="l">RAG pytest 통과 · 67건 건너뜀</p></div>'
                   '<div class="stat"><p class="v num">312</p><p class="l">웹 Vitest 통과 · 빌드 통과</p></div>'
                   '<div class="stat"><p class="v num">117<small>/117</small></p><p class="l">실제 모델 수락 평가</p></div>'
                   '<div class="stat"><p class="v num">20.5<small>초</small></p><p class="l">응답 p95 (AR65)</p></div></div>'
                   '<table class="ap-tbl wide"><thead><tr><th>분류</th><th>구현</th><th>설명</th></tr></thead><tbody>'
                   '<tr><td>Tool-augmented Agentic RAG</td><td class="hl">핵심</td><td>일반 모델 반복 조회와 서버 정형 필수 조사로 근거를 모음</td></tr>'
                   '<tr><td>정형 데이터 기반 답변</td><td class="hl">핵심</td><td>스냅샷·API·수치·단위·인용 검증 후 설명</td></tr>'
                   '<tr><td>문서 검색</td><td>구현</td><td>권한·버전·기간 필터 후 BM25 검색</td></tr>'
                   '<tr><td>임베딩 하이브리드 검색</td><td>선택</td><td>로컬 multilingual-e5-small 설정 시 가능, 시연 기본은 BM25</td></tr></tbody></table>',
                   src="기존 117/117 · 발표 20/20 · 미공개 5/5")

P["faq"] = page("예상 질문", "발표에서 나올 만한 질문",
                '<div class="ap-faq">'
                '<details open><summary><span class="mono">Q1</span>왜 벡터 DB를 안 썼나요?</summary><p>목표가 유사 문서 검색이 아니라 이미 구조화된 FAB 데이터와 안전한 서버 조회를 연결하는 것이기 때문입니다. 참고 문서는 BM25가 기본이고 로컬 임베딩을 추가할 수 있습니다.</p></details>'
                '<details><summary><span class="mono">Q2</span>이게 정말 Agentic RAG인가요?</summary><p>네. 일반 질문은 LLM이 허용된 도구를 반복 선택하고, 정형 조사는 서버가 필수 조회를 보장합니다. 임의 SQL·URL·설비 제어는 허용하지 않습니다.</p></details>'
                '<details><summary><span class="mono">Q3</span>AI가 틀린 분석을 하면요?</summary><p>수치·단위·기간·인용과 일부 의미 오류를 검사하고, 근거가 부족하면 보류합니다. 인과관계와 모든 의미 오류를 보장하지 않으므로 담당자 판단이 필요합니다.</p></details>'
                '</div>')

# 더 이상 쓰지 않는 장면 파일은 지우지 않고 _old 로 옮긴다
OLD = os.path.join(ROOT, "src", "_old", "appendix_v1")
os.makedirs(OLD, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "app-*.html")):
    sid = os.path.basename(f)[:-5]
    if sid not in P:
        os.replace(f, os.path.join(OLD, os.path.basename(f)))
        print("  _old 로 이동:", sid)
for sid, html in P.items():
    open(os.path.join(OUT, sid + ".html"), "w", encoding="utf-8").write(html + "\n")
print("부록 장면", len(P), "개 생성")
