"""Render dated roadview observations separately from education lane instructions."""
from __future__ import annotations

import html
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

from reference_pages import COURSE_FILES, VIDEO_IDS, ReferenceBuilder


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _seconds(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def _clock(value: float) -> str:
    return f"{int(value // 60):02d}:{int(value % 60):02d}"


def _list(values: list) -> str:
    return '<ul class="lane-list">' + ''.join(f'<li>{_e(value)}</li>' for value in values) + '</ul>'


def _course(data: dict, course: str) -> dict | None:
    return next((item for item in data.get('courses', []) if item.get('course') == course), None)


def _point_cards(course: str, record: dict, *, detail: bool) -> str:
    prefix = '../' if detail else ''
    cards = []
    status_labels = {'reference': '과거 자료 참고', 'hold': '현재 적용 보류', 'unmatched': '거리뷰 대응 미확인'}
    for n, point in enumerate(record.get('points', []), 1):
        state = point.get('status', 'reference')
        state = state if state in status_labels else 'reference'
        identifier = str(point.get('id', str(n)))
        identifier = identifier if re.fullmatch(r'[A-Za-z0-9_-]+', identifier) else str(n)
        roadview = _seconds(point.get('roadview_seconds')) if state != 'unmatched' else None
        education = _seconds(point.get('education_seconds'))
        picture = str(point.get('image_filename') or '')
        image = ''
        if roadview is not None and re.fullmatch(r'[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)', picture):
            caption = f'네이버 거리뷰 편집본 {_clock(roadview)} 참고 화면'
            image = f'<figure class="lane-image"><img src="{prefix}assets/images/{_e(picture)}" alt="{_e(point.get("landmark", point.get("title", caption)))} · {caption}" loading="lazy"><figcaption>{caption}</figcaption></figure>'
        buttons = ''
        if roadview is not None:
            buttons += f'<button type="button" class="lane-time-button" data-roadview-start="{roadview:g}">거리뷰 {_clock(roadview)} 보기</button>'
        if education is not None:
            buttons += f'<a class="lane-education-link" href="https://www.youtube.com/watch?v={VIDEO_IDS[course]}&amp;t={education:g}s" target="_blank" rel="noopener">교육영상 {_clock(education)} 확인</a>'
        stamp = _clock(education) if education is not None else '시점 미확인'
        observation = point.get('observed') or '거리뷰에서 대응 장면을 확인하지 못했습니다.'
        uncertainty = point.get('uncertainty') or ''
        cards.append(
            f'<article class="lane-card lane-state-{state}" id="lane-{course.lower()}-{_e(identifier)}">'
            f'<header class="lane-card-head"><span class="lane-state">{status_labels[state]}</span><h3>{_e(point["title"])}</h3>'
            f'<p class="lane-landmark">{_e(point.get("landmark", ""))}</p></header>'
            + image
            + f'<div class="lane-action"><strong>{"현재 적용을 보류할 안내" if state == "hold" else "준비할 행동"}</strong><p>{_e(point.get("action", ""))}</p></div>'
            + f'<div class="lane-evidence"><strong>과거 교육영상 안내 · {stamp}</strong><p>{_e(point.get("education_instruction", ""))}</p></div>'
            + f'<div class="lane-observation"><strong>거리뷰에서 관찰한 것</strong><p>{_e(observation)}</p></div>'
            + (f'<p class="lane-uncertainty"><strong>현재 적용·자료 한계</strong> {_e(uncertainty)}</p>' if uncertainty else '')
            + (f'<div class="lane-actions">{buttons}</div>' if buttons else '')
            + '</article>'
        )
    return '<div class="lane-grid">' + ''.join(cards) + '</div>'


def course_lane_section(course: str, data: dict) -> str:
    """Render a course's observed preparation points with its roadview seek buttons."""
    record = _course(data, course)
    if course not in COURSE_FILES or record is None:
        return ''
    notes = _list(record.get('limitations', []))
    return (
        f'<section id="lane-changes" class="section-block lane-section" data-lane-course="{course}">'
        '<div class="section-heading"><div><p class="eyebrow">LANE PREPARATION POINTS</p><h2>표식을 보고 차로 준비 지점 익히기</h2></div>'
        f'<a class="text-link" href="materials/lane-changes.html#course-{course.lower()}">영상·근거를 함께 보기</a></div>'
        '<p class="lane-intro">거리뷰 재생 시점과 교육영상 안내 시점은 서로 다릅니다. 사진 속 촬영차 위치를 시험차의 지정 차로로 해석하지 않습니다.</p>'
        + _point_cards(course, record, detail=False)
        + ('<details class="lane-limitations"><summary>이 코스 영상의 확인 범위</summary>' + notes + '</details>' if notes else '')
        + '<p class="lane-status" data-lane-status role="status" aria-live="polite" hidden></p></section>'
    )


def build_lane_page(dist: Path, origin: str, content: dict, routes: dict, data: dict) -> dict:
    """Write the full evidence reader and return its reference-library entry."""
    builder = ReferenceBuilder(Path(dist), origin, content, routes)
    body = builder.section('reading-basis', '자료를 함께 읽는 방법', _list(data.get('common', [])))
    toc = [('reading-basis', '자료를 읽는 기준')]
    for record in data.get('courses', []):
        course = str(record.get('course', ''))
        if course not in COURSE_FILES:
            continue
        lower = course.lower()
        dates = ', '.join(str(value) for value in record.get('shooting_dates', []))
        scope = f'<p>{_e(record.get("review_scope", ""))}</p>'
        if dates:
            scope += f'<p class="lane-dates">화면·기록의 도로 촬영월: {_e(dates)}</p>'
        video = (
            f'<div class="lane-video"><video controls playsinline preload="none" poster="../assets/images/hero-{course}.jpg" aria-label="{course} 네이버 거리뷰 참고 편집본">'
            f'<source src="../assets/videos/roadview-{course}.mp4" type="video/mp4">이 브라우저는 동영상을 지원하지 않습니다. '
            f'<a href="../assets/videos/roadview-{course}.mp4">{course} 거리뷰 영상 열기</a></video></div>'
        )
        contents = scope + video + _point_cards(course, record, detail=True)
        if record.get('limitations'):
            contents += '<aside class="lane-limitations"><h3>이 코스 자료의 한계</h3>' + _list(record['limitations']) + '</aside>'
        contents += f'<p class="lane-back"><a href="../{COURSE_FILES[course]}#lane-changes">{course} 코스의 차로 준비 지점으로 돌아가기</a></p>'
        section = builder.section(f'course-{lower}', f'{course} 코스 차로 준비 지점', contents)
        section = section.replace('class="reference-section"', f'class="reference-section" data-lane-course="{course}"', 1)
        body += section
        toc.append((f'course-{lower}', f'{course} 코스'))
    if data.get('sources'):
        sources = ''
        for source in data['sources']:
            value = str(source.get('url', '')).strip()
            url = urlsplit(value)
            title = _e(source.get('title', '공식 근거'))
            if url.scheme in ('https', 'http') and url.netloc and not url.username and not url.password:
                title = f'<a href="{_e(value)}" target="_blank" rel="noopener">{title}</a>'
            sources += f'<div class="lane-source"><h3>{title}</h3><p>{_e(source.get("summary", ""))}</p></div>'
        body += builder.section('official-sources', '차로 변경 행동과 구분해 확인할 공식 근거', sources)
        toc.append(('official-sources', '공식 근거'))
    body += '<p class="lane-status" data-lane-status role="status" aria-live="polite" hidden></p>'
    title = str(data.get('title', '거리뷰로 보는 차로 준비 지점'))
    description = str(data.get('intro', '거리뷰의 표식과 과거 교육영상의 차로 안내를 구분해 봅니다.'))
    slug = 'lane-changes.html'
    page = builder.shell(slug, title, description, body, toc, [], '차로 준비 참고')
    page = page.replace('<link rel="stylesheet" href="../assets/references.css">', '<link rel="stylesheet" href="../assets/references.css"><link rel="stylesheet" href="../assets/lanes.css">')
    page = page.replace('<script src="../assets/references.js" defer></script>', '<script src="../assets/references.js" defer></script><script src="../assets/lanes.js" defer></script>')
    date = str(data.get('updated_on', '')).replace('-', '.')
    page = page.replace('<span>웹 정리 2026.11.29</span>', f'<span>영상 대조 검토 {_e(date)}</span>')
    (builder.out / slug).write_text(page, encoding='utf-8')
    return {'path': 'materials/' + slug, 'title': title, 'description': description, 'group': 'guide'}
