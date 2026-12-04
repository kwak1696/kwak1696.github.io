"""Build the course guides and readable HTML reference pages; no dependencies."""
import html
import json
import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit
from reference_pages import build_reference_pages, resource_registry
from practice_pages import build_practice_page, course_practice_section
from lane_pages import build_lane_page, course_lane_section
from automatic_pages import build_automatic_page, course_automatic_section

ROOT = Path(__file__).parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=ROOT.parents[1] / "seobu-road-guide", help="Directory containing the public HTML and assets")
parser.add_argument("--origin", default="https://kwak1696.github.io/seobu-road-guide", help="Absolute website URL, including a project subpath when used")
args = parser.parse_args()
DIST = args.output.resolve()
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
PRACTICE = json.loads((ROOT / "practice_notes.json").read_text(encoding="utf-8"))
LANES = json.loads((ROOT / "lane_points.json").read_text(encoding="utf-8"))
AUTOMATIC = json.loads((ROOT / "automatic_start.json").read_text(encoding="utf-8"))
PLAN = json.loads((DIST / "assets/source/route-plan.json").read_text(encoding="utf-8"))
ROUTES = {route["course"]: route for route in PLAN["routes"]}
FILES = {"A": "index.html", "B": "b.html", "C": "c.html", "D": "d.html"}
ORIGIN = args.origin.rstrip("/")
parsed_origin = urlsplit(ORIGIN)
assert parsed_origin.scheme == "https" and parsed_origin.netloc and not parsed_origin.query and not parsed_origin.fragment
OFFICIAL = "http://xn--4k0b59h03gyoc8xgt3jwfy2d53aa177iqox3he.kr/exam/s04.html"

def e(value):
    return html.escape(str(value), quote=True)

def clock(seconds):
    return f"{seconds // 60:02d}:{seconds % 60:02d}"

def frame(course, seconds):
    candidates = list((DIST / "assets/images").glob(f"video-{course}-*.jpg"))
    selected = min(candidates, key=lambda p: abs(int(p.stem.split("-")[-1]) - seconds))
    stamp = int(selected.stem.split("-")[-1])
    return "assets/images/" + selected.name, clock(stamp)

def make_page(course, c):
    route = ROUTES[course]
    video_id = route["old_video_id"]
    hero, hero_stamp = frame(course, c["heroFrame"])
    nav = "".join(f'''<a class="course-link" href="{FILES[k]}"{' aria-current="page"' if k == course else ''} style="--nav-accent:{CONTENT[k]['accent']}"><span class="course-letter">{k}</span><span>{k} 코스<small>약 {CONTENT[k]['distance']}km</small></span></a>''' for k in CONTENT)
    stops = "".join(f'''<li class="journey-stop"><span class="turn-label">{e(action)}</span><span class="stop-dot" aria-hidden="true"></span><strong class="stop-name">{e(name)}</strong><span class="stop-distance">{'누적 '+km+'km' if km != '미확정' else '중간 거리 미확정'}</span></li>''' for name, km, action in c["stops"])
    step_links = ""
    panels = ""
    chapters = ""
    for n, s in enumerate(c["steps"]):
        panel_id = f"step-{course}-{n}"
        step_links += f'''<a href="#{panel_id}" class="step-button" id="tab-{n}" data-step="{n}"><span class="step-index">{n+1:02d}</span><span class="step-copy"><strong>{e(s['title'])}</strong><small>{e(s['range'])}</small></span><span class="step-direction">{e(s['direction'])}</span></a>'''
        img, stamp = frame(course, s["time"])
        points = "".join(f"<li>{e(p)}</li>" for p in s["points"])
        panels += f'''<article class="step-detail" id="{panel_id}" data-panel="{n}"><div class="detail-topline"><span class="tag">{e(s['direction'])}</span><span>{e(s['range'])}</span></div><div class="detail-content"><h3>{e(s['heading'])}</h3><p>{e(s['text'])}</p><ul>{points}</ul></div><figure class="detail-image"><img src="{img}" alt="{course} 과거 교육영상 {stamp}의 도로 참고 장면" width="1280" height="720" loading="lazy"><figcaption>교육영상 {stamp} 참고 사진 · 현재 도로 상태를 확정하는 자료가 아닙니다.</figcaption></figure><div class="detail-video"><a class="text-link" href="https://www.youtube.com/watch?v={video_id}&amp;t={s['time']}s" target="_blank" rel="noopener">교육영상 {clock(s['time'])}에서 확인 <span class="sr-only">(새 창)</span></a><button type="button" class="text-link no-print" data-play="{s['time']}">페이지에서 재생</button></div></article>'''
        chapters += f'''<button class="chapter-button" type="button" data-play="{s['time']}"><span class="chapter-time">{clock(s['time'])}</span><span>{e(s['title'])}</span></button>'''
    rows = ""
    waypoints = list(route["waypoints"])
    if course == "C":
        # The integrated roadview review identifies this intermediate junction
        # separately from Hangang-ro; the early plan had omitted it.
        for anchor, label in (("C-HANGANG-OUTBOUND", "인공폭포사거리 표기 구간 (운양역 방향)"), ("C-UNYANG-RETURN", "인공폭포사거리 표기 구간 (귀환 방향)")):
            index = next(i for i, waypoint in enumerate(waypoints) if waypoint["id"] == anchor)
            waypoints.insert(index + 1, {"id": anchor + "-intermediate", "place": label, "action": "직진 통과", "map_km": None, "video_time": "대응 시점 미확정"})
    for w in waypoints:
        # The later consolidated analysis supersedes early planning labels.
        place = w["place"]
        if w["id"] in ("B-GEUMBIT5", "D-GEUMBIT1-STRAIGHT"):
            place = "곡면 고층건물 옆 교차로 (교량 번호 미확정)"
        if w["id"] in ("C-FINISH", "C-ENDPOINT-OUTBOUND"):
            place = "고창초교입구 전 도로변 종료 구간 (현재 정차점 미확정)"
        km = f"약 {w['map_km']:g}km" if w.get("map_km") is not None else "미확정"
        rows += f"<tr><td>{e(km)}</td><th scope=\"row\">{e(place)}</th><td>{e(w['action'])}</td><td>{e(w.get('video_time') or '대응 시점 미확정')}</td></tr>"
    alerts = "".join(f'''<details class="source-card"><summary>{e(title)}<span class="summary-plus" aria-hidden="true">＋</span></summary><div class="source-body"><p>{e(text)}</p></div></details>''' for title, text in c["alerts"])
    bridge = '''<details class="source-card"><summary>B·D 교량 번호 자막 비교 사진<span class="summary-plus" aria-hidden="true">＋</span></summary><div class="source-body"><p>같은 곡면 고층건물 옆 교차로를 B는 ‘금빛수로5교’, D는 ‘금빛수로1교’로 표기합니다. 현재 공식 명칭은 미확정입니다.</p><div class="comparison-grid"><figure><a href="assets/images/B-bridge-caption-282.jpg" data-image="assets/images/B-bridge-caption-282.jpg" data-caption="B 교육영상 04:42 · 금빛수로5교 자막"><img src="assets/images/B-bridge-caption-282.jpg" alt="B 04:42 금빛수로5교로 표시된 교차로" loading="lazy"></a><figcaption>B 교육영상 04:42</figcaption></figure><figure><a href="assets/images/D-bridge-caption-308.jpg" data-image="assets/images/D-bridge-caption-308.jpg" data-caption="D 교육영상 05:08 · 금빛수로1교 자막"><img src="assets/images/D-bridge-caption-308.jpg" alt="D 05:08 금빛수로1교로 표시된 같은 도로 외형" loading="lazy"></a><figcaption>D 교육영상 05:08</figcaption></figure></div></div></details>''' if course in "BD" else ""
    checks = "".join(f'''<label for="check-{n}"><input type="checkbox" id="check-{n}" data-check="{n}"><span>{e(text)}</span></label>''' for n,text in enumerate(c["checks"]))
    pair_links = "".join(f'''<a href="{FILES[k]}" class="{'active' if k == course else ''}"><span>{k}</span><strong>{CONTENT[k]['start']}</strong><small>약 {CONTENT[k]['distance']}km · {CONTENT[k]['task']}</small></a>''' for k in CONTENT)
    title = f"{course} 코스 | 서부학원 도로주행 가이드"
    headline = e(c["title"]).replace("\n", "<br>")
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="{c['accent']}"><title>{title}</title><meta name="description" content="{e(c['subtitle'])}"><meta property="og:title" content="{title}"><meta property="og:description" content="{e(c['subtitle'])}"><meta property="og:type" content="website"><meta property="og:url" content="{ORIGIN}/{FILES[course]}"><link rel="canonical" href="{ORIGIN}/{FILES[course]}"><link rel="icon" href="assets/favicon.png" type="image/png"><link rel="stylesheet" href="assets/styles.css"><script src="assets/app.js" defer></script></head>
<body data-course="{course}" style="--accent:{c['accent']};--accent-rgb:{c['rgb']}">
<a class="skip-link" href="#main">본문으로 건너뛰기</a>
<header class="site-header"><div class="header-inner"><a class="brand" href="index.html" aria-label="서부 도로주행 가이드 A 코스"><span class="brand-mark" aria-hidden="true">S<span></span></span><span>서부 도로주행<small>COURSE GUIDE</small></span></a><nav class="course-nav" aria-label="코스 선택">{nav}</nav><div class="header-actions"><button type="button" class="icon-button" data-print>인쇄</button><button type="button" class="icon-button" data-copy>링크 복사</button></div></div></header>
<main id="main" class="page-shell"><div class="breadcrumbs"><span>서부자동차운전전문학원</span><span aria-hidden="true">/</span><span>{course} 코스</span></div>
<section class="hero" aria-labelledby="page-title"><div class="hero-copy"><p class="eyebrow">ROAD DRIVING · COURSE {course}</p><h1 class="hero-title" id="page-title"><span>{course} 코스</span>{headline}</h1><p class="hero-description">{e(c['subtitle'])}</p><div class="hero-meta"><div class="meta-item"><strong>{c['distance']}<span>km</span></strong><small>코스도 기준 약 누적거리</small></div><div class="meta-item"><strong>{e(c['task'])}</strong><small>{e(c['start'])} · {e(c['end'])}</small></div></div><div class="hero-actions"><a class="button primary" href="#learn">구간별 가이드 보기</a><a class="button secondary" href="#map">코스도 보기</a></div></div><figure class="hero-visual"><div class="hero-photo"><img src="{hero}" alt="{e(c['photoCaption'])}" width="1280" height="720" fetchpriority="high"><span class="photo-label">교육영상 참고 장면 · {hero_stamp}</span><span class="course-watermark" aria-hidden="true">{course}</span></div><figcaption>{e(c['focus'])}<span>자료 분석 2026.11.19</span></figcaption></figure></section>
<aside class="notice-strip"><span class="notice-icon" aria-hidden="true">!</span><div class="notice-copy"><strong>이 코스에서 먼저 기억할 것</strong><p>{e(c['notice'])}</p></div><a class="text-link" href="#verify">확인할 항목</a></aside>
<nav class="section-nav" aria-label="페이지 목차"><a href="#route">경로 한눈에</a><a href="#learn">구간별 가이드</a><a href="#map">코스도·영상</a><a href="#verify">변경·확인사항</a><a href="#checklist">연습 체크</a></nav>
<section id="route" class="section-block"><div class="section-heading"><div><p class="eyebrow">THE ROUTE</p><h2>경로를 먼저, 행동은 그다음</h2></div><p>아래 거리는 코스 출발부터의 누적거리입니다.</p></div><ol class="journey-list">{stops}</ol><div class="memory-card"><span class="memory-label">한 문장으로 기억하기</span><p>{e(c['memory'])}</p></div><details class="route-summary"><summary>전체 경유지와 교육영상 시점 보기</summary><div class="table-scroll" tabindex="0" role="region" aria-label="전체 경로 표"><table><caption class="sr-only">{course} 코스 전체 경로 · 과거 자료 기준</caption><thead><tr><th scope="col">누적거리</th><th scope="col">장소</th><th scope="col">행동</th><th scope="col">교육영상 시점</th></tr></thead><tbody>{rows}</tbody></table></div><p class="small-note">코스도 번호와 운행 순서가 항상 같지는 않습니다. 흐린 거리·현재 지명·차로 수는 미확정으로 남겼습니다. 영상 시간은 실제 주행 소요시간이 아닙니다.</p></details></section>
<section id="learn" class="section-block"><div class="section-heading"><div><p class="eyebrow">LEARN THE COURSE</p><h2>구간을 고르면, 준비할 행동이 보입니다</h2></div><p>과거 교육영상에서 확인한 안내를 함께 표시했습니다.</p></div><div class="content-grid"><div class="guide-panel"><div class="panel-heading"><h3>{course} 코스 학습 구간</h3><small>{len(c['steps'])}개 구간</small></div><div class="step-list" aria-label="학습할 구간 선택">{step_links}</div></div><div class="detail-panels">{panels}</div></div></section>
<section id="map" class="section-block"><div class="section-heading"><div><p class="eyebrow">MAP & VIDEO</p><h2>코스도와 실제 장면을 나란히</h2></div><a class="text-link" href="assets/source/seobu-A-D-photo-guide.pdf" target="_blank" rel="noopener">사진 포함 전체 PDF</a></div><div class="media-grid"><article class="map-panel"><div class="panel-heading"><h3>{course} 코스 원본 코스도</h3><small>2020.11.09 시행 표기</small></div><figure><a class="map-button" href="assets/images/map-{course}.jpg" data-image="assets/images/map-{course}.jpg" data-caption="{course} 코스 원본 코스도 · 2020.11.09 시행 표기"><img src="assets/images/map-{course}.jpg" alt="{course} 도로주행 코스도. 원본의 누적거리와 경로 표기" width="444" height="323" loading="lazy"><span>코스도 크게 보기</span></a><figcaption class="map-caption">사용자가 제공한 코스도 일부. 원본 해상도가 낮아 작은 글자는 확대해도 선명하지 않을 수 있습니다.</figcaption></figure></article><article class="video-panel"><div class="panel-heading"><h3>{course} 코스 교육영상</h3><small>학원 안내 페이지 연결 영상</small></div><div class="video-shell" id="education-player" data-video-id="{video_id}"><img src="{hero}" alt="{course} 코스 교육영상 미리보기" width="1280" height="720" loading="lazy"><button type="button" class="play-button" data-play="0" aria-label="{course} 코스 교육영상 페이지에서 재생"><span aria-hidden="true">▶</span>영상 재생</button></div><div class="video-chapters">{chapters}</div><p class="small-note">제목은 2020.11.09 코스, 업로드일은 2025.08.25입니다. 화면 날짜는 A 2019년, B·C·D 2020년으로 현재 촬영 영상이 아닙니다. <a href="https://www.youtube.com/watch?v={video_id}" target="_blank" rel="noopener">YouTube에서 열기</a></p></article></div><article class="roadview-panel"><div class="roadview-copy"><p class="eyebrow">STREET VIEW REFERENCE</p><h3>{course} 코스 로드뷰 <span>{c['roadview']}</span></h3><p>{e(c['roadviewNote'])}</p><p class="small-note">2026.11.19 제작 · 화면 속 도로는 구간별 2024–2025년 거리뷰입니다. 촬영차 위치·신호 색을 시험차의 차로·현재 신호로 사용하지 않습니다.</p><a class="text-link" href="assets/videos/roadview-{course}.mp4" download>로드뷰 저장</a></div><video controls playsinline preload="none" poster="assets/images/hero-{course}.jpg" aria-label="{course} 코스 과거 거리뷰 참고 편집본"><source src="assets/videos/roadview-{course}.mp4" type="video/mp4">동영상을 지원하지 않는 브라우저입니다. 위의 저장 링크로 영상을 열 수 있습니다.</video></article></section>
<section id="verify" class="section-block"><div class="section-heading"><div><p class="eyebrow">BEFORE YOUR PRACTICE</p><h2>현재 도로에서 다시 확인할 것</h2></div><p>확인된 과거 안내와 변경 제보를 구분했습니다.</p></div><div class="source-grid">{alerts}{bridge}<details class="source-card source-panel"><summary>자료의 날짜와 검토 범위<span class="summary-plus" aria-hidden="true">＋</span></summary><div class="source-body"><p>분석 기준일은 2026년 11월 19일입니다. 2020.11.09 시행 코스도, 지정 채널 교육영상 4편, 공개 댓글 21개, 거리뷰 4편과 편집 기록을 대조한 기존 작업을 웹페이지로 옮겼습니다.</p><p>댓글의 세 변경 제보는 같은 일반 이용자가 작성했으며 학원 공식 확인으로 대체하지 않았습니다. 교육영상의 모든 프레임·전체 음성을 연속 검수한 결과는 아닙니다.</p><p>새 로드뷰의 도로 촬영월과 제작일은 다릅니다. 영상의 재생시간으로 시험 거리·속도·소요시간을 계산하지 않습니다. 현재 제한속도·신호·차로·유턴 조건·정확한 정차점은 현장에서 확인합니다.</p><p>공유 대화 링크는 본문을 읽지 못해 직접 대조하지 못했습니다. 같은 이전 작업 폴더의 상세분석·영상대조·댓글 검토·사진 PDF·촬영 기록을 바탕으로 작성했습니다.</p></div></details><details class="source-card source-panel"><summary>근거자료와 원본 다운로드<span class="summary-plus" aria-hidden="true">＋</span></summary><div class="source-body"><ul><li><a href="assets/source/detailed-guide.md" download>통합 상세 가이드</a></li><li><a href="assets/source/video-crosscheck.md" download>교육영상·거리뷰 대조 분석</a></li><li><a href="assets/source/comment-review.md" download>공개 댓글 변경 제보 검토</a></li><li><a href="assets/source/{course}-video-analysis.md" download>{course} 시간별 영상 분석</a></li><li><a href="assets/source/original-course-map.jpg" target="_blank" rel="noopener">A–D 원본 코스도 전체</a></li><li><a href="assets/source/seobu-A-D-photo-guide.pdf" target="_blank" rel="noopener">사진 포함 13쪽 가이드 PDF</a></li><li><a href="assets/source/source-index.json" download>자료 출처·편집 기록 대응표</a></li><li><a href="{OFFICIAL}" target="_blank" rel="noopener">학원 도로주행 안내 페이지</a> <small>(2026.11.19 보관 자료 기준)</small></li><li><a href="https://www.safedriving.or.kr/dtGuide/selectDtGuide11.do?menuCd=MN-PO-1114" target="_blank" rel="noopener">한국도로교통공단 도로주행시험 안내</a></li></ul><p class="small-note">서부학원이 운영하는 공식 사이트가 아닌 개인 학습용 정리 페이지입니다. 도로 사진의 출처는 지정 교육영상과 네이버 거리뷰입니다.</p></div></details></div></section>
<section id="checklist" class="section-block"><div class="checklist-panel"><div class="checklist-head"><div><p class="eyebrow">READY TO PRACTICE</p><h2>영상을 본 뒤, 말로 설명해보세요</h2><p>학습 확인용 체크입니다. 현재 차로·신호 확인을 대신하지 않습니다.</p></div><div class="progress-count" aria-live="polite"><strong id="check-count">0</strong><span> / {len(c['checks'])} 확인</span></div></div><div class="checklist-items">{checks}</div><div class="checklist-footer"><p class="small-note">체크 상태는 이 브라우저에만 저장됩니다.</p><button class="reset-checks text-link" type="button">체크 초기화</button></div></div></section>
<section class="course-pair section-block"><div class="pair-copy"><p class="eyebrow">CONNECT THE COURSES</p><h2>출발과 종료도 연결해서 기억하기</h2><p>{e(c['pairText'])}</p></div><nav class="pair-links" aria-label="다른 코스 둘러보기">{pair_links}</nav></section>
</main><footer class="site-footer"><div><strong>서부 도로주행 가이드</strong><p>코스도 · 교육영상 · 거리뷰를 함께 보는 개인 학습 자료</p></div><p>자료 분석 2026.11.19 · 웹페이지 제작 2026.11.29<br>현행 도로 상황과 학원 지시를 먼저 확인하세요.</p></footer>
<dialog class="image-dialog" aria-labelledby="dialog-caption"><div class="dialog-toolbar"><strong id="dialog-caption">코스도 확대</strong><button type="button" data-close-dialog aria-label="확대 이미지 닫기">닫기 ×</button></div><img class="dialog-image" alt="" src="assets/images/map-{course}.jpg"><p class="small-note">원본 해상도로 표시합니다. 바깥 영역을 누르거나 Esc로 닫을 수 있습니다.</p></dialog><div class="toast" role="status" aria-live="polite" hidden></div>
</body></html>'''

def with_reference_navigation(page):
    registry = resource_registry(DIST)

    def replace_anchor(match):
        tag = match.group(0)
        if "data-image=" in tag:
            return tag
        href = re.search(r'\bhref="([^"]+)"', tag)
        if not href:
            return tag
        target = registry.get(html.unescape(href.group(1)))
        if not target:
            return tag
        tag = tag[:href.start(1)] + e(target) + tag[href.end(1):]
        tag = re.sub(r'\s+download(?:="[^"]*")?', "", tag)
        tag = re.sub(r'\s+target="[^"]*"', "", tag)
        tag = re.sub(r'\s+rel="[^"]*"', "", tag)
        return tag

    page = re.sub(r'<a\b[^>]*>', replace_anchor, page)
    for old, new in {
        "사진 포함 전체 PDF": "사진 포함 전체 가이드",
        "사진 포함 13쪽 가이드 PDF": "사진 포함 통합 가이드",
        "근거자료와 원본 다운로드": "근거자료 자세히 보기",
        "자료 출처·편집 기록 대응표": "자료 출처·편집 기록",
        "로드뷰 저장": "로드뷰 상세 보기",
        "위의 저장 링크로 영상을 열 수 있습니다.": "로드뷰 상세페이지에서 영상을 열 수 있습니다.",
    }.items():
        page = page.replace(old, new)
    page = page.replace('<a href="#checklist">연습 체크</a></nav>', '<a href="#checklist">연습 체크</a><a href="materials/">자료 모음</a></nav>')
    page = page.replace('<div class="source-body"><ul>', '<div class="source-body"><p><a class="text-link" href="materials/">전체 자료 모음 보기</a></p><ul>')
    return page


for key, value in CONTENT.items():
    page = with_reference_navigation(make_page(key, value))
    automatic = course_automatic_section(key, AUTOMATIC)
    page = page.replace('<section id="route"', automatic + '<section id="route"', 1)
    page = page.replace('<a href="#route">경로 한눈에</a>', '<a href="#before-start">시동·출발</a><a href="#route">경로 한눈에</a>', 1)
    page = page.replace('<link rel="stylesheet" href="assets/styles.css">', '<link rel="stylesheet" href="assets/styles.css"><link rel="stylesheet" href="assets/automatic.css">', 1)
    practice = course_practice_section(key, PRACTICE)
    if practice:
        practice_note = next(case for case in PRACTICE["cases"] if case["course"] == key)
        practice_label = e(practice_note.get("nav_label", "경험 기반 주의사항"))
        page = page.replace('<section id="learn"', practice + '<section id="learn"', 1)
        page = page.replace('<a href="#learn">구간별 가이드</a>', f'<a href="#practice">{practice_label}</a><a href="#learn">구간별 가이드</a>', 1)
        page = page.replace('<link rel="stylesheet" href="assets/styles.css">', '<link rel="stylesheet" href="assets/styles.css"><link rel="stylesheet" href="assets/practice.css">', 1)
    lanes = course_lane_section(key, LANES)
    if lanes:
        page = page.replace('<section id="learn"', lanes + '<section id="learn"', 1)
        page = page.replace('<a href="#learn">구간별 가이드</a>', '<a href="#lane-changes">차로 준비 포인트</a><a href="#learn">구간별 가이드</a>', 1)
        page = page.replace('<link rel="stylesheet" href="assets/styles.css">', '<link rel="stylesheet" href="assets/styles.css"><link rel="stylesheet" href="assets/lanes.css">', 1)
        page = page.replace('<script src="assets/app.js" defer></script>', '<script src="assets/app.js" defer></script><script src="assets/lanes.js" defer></script>', 1)
    (DIST / FILES[key]).write_text(page, encoding="utf-8")
practice_page = build_practice_page(DIST, ORIGIN, CONTENT, ROUTES, PRACTICE)
lane_page = build_lane_page(DIST, ORIGIN, CONTENT, ROUTES, LANES)
automatic_page = build_automatic_page(DIST, ORIGIN, CONTENT, ROUTES, AUTOMATIC)
build_reference_pages(DIST, ORIGIN, CONTENT, ROUTES, additional_pages=[automatic_page, practice_page, lane_page])
print("Built course guides and reference detail pages.")
