"""Render data-backed practice notes without changing the reported evidence."""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import quote, urlsplit

from reference_pages import COURSE_FILES, ReferenceBuilder


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _anchor(case: dict) -> str:
    value = str(case.get("id", "case-" + str(case["course"]).lower()))
    return value if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value) else "case-" + str(case["course"]).lower()


def _url(value: object) -> str | None:
    value = str(value).strip()
    parsed = urlsplit(value)
    return value if parsed.scheme in ("https", "http") and parsed.netloc and not parsed.username and not parsed.password else None


def _list(values: list, class_name: str = "practice-list") -> str:
    return f'<ul class="{class_name}">' + "".join(f"<li>{_e(value)}</li>" for value in values) + "</ul>"


def _steps(case: dict) -> str:
    return '<ol class="practice-steps">' + "".join(
        f'<li><h4>{_e(step["title"])}</h4><p>{_e(step["body"])}</p></li>' for step in case.get("steps", [])
    ) + "</ol>"


def _report(case: dict) -> str:
    provided_on = str(case.get("reported_on", "")).replace("-", ".")
    label = str(case.get("report_label", "사용자 경험")) + (f" · {provided_on} 제공" if provided_on else "")
    return '<div class="practice-report"><span class="practice-label">' + _e(label) + '</span><p>' + _e(case["report"]) + '</p></div>'


def course_practice_section(course: str, data: dict) -> str:
    """Return a visible practice note for a course with authored case data."""
    cases = [item for item in data.get("cases", []) if item.get("course") == course]
    if not cases:
        return ""
    first = cases[0]
    header = (
        '<section id="practice" class="section-block practice-section">'
        '<div class="section-heading"><div><p class="eyebrow">PRACTICE THE DECISION</p>'
        f'<h2>{_e(first.get("section_title", "실격 경험에서 정리한 주의사항"))}</h2></div>'
        f'<p>{_e(first.get("section_description", "경험 기록과 재발 방지 연습을 구분해 읽어주세요."))}</p></div>'
    )
    cards = []
    for case in cases:
        target = "materials/practice-notes.html#" + _anchor(case)
        cards.append(
            f'<article class="practice-card" id="practice-{_anchor(case)}"><header class="practice-card-head">'
            f'<p class="practice-location">{_e(case["location"])}</p><h3>{_e(case["title"])}</h3></header>'
            + _report(case)
            + '<div class="practice-memory"><span>다음 주행에서 떠올릴 순서</span>'
            f'<p>{_e(case["mnemonic"])}</p></div>'
            + _steps(case)
            + '<div class="practice-unknown"><strong>아직 확인하지 못한 내용</strong>'
            + _list(case.get("unknowns", [])) + '</div>'
            f'<a class="text-link practice-detail-link" href="{_e(target)}">피할 행동과 연습 체크 자세히 보기</a>'
            '</article>'
        )
    return header + ''.join(cards) + '</section>'


def build_practice_page(dist: Path, origin: str, content: dict, routes: dict, data: dict) -> dict:
    """Write the full HTML practice reader and return its library metadata."""
    builder = ReferenceBuilder(Path(dist), origin, content, routes)
    date = str(data.get("updated_on", "")).replace("-", ".")
    body = builder.section("experience-basis", "이 정리의 근거와 범위", f'<p>{_e(data["provenance"])}</p>')
    body += '<p class="reference-note">시동 전 준비부터 찾고 있다면 <a href="automatic-start.html">2종 자동 시동·출발·종료 순서</a>를 먼저 확인합니다. 아래 코스별 경험과 제안은 출발 이후의 상황을 함께 연습하는 자료입니다.</p>'
    toc = [("experience-basis", "경험·제안의 범위")]
    for case in data.get("cases", []):
        course = str(case["course"])
        anchor = _anchor(case)
        case_body = f'<p class="practice-location">{_e(case["location"])}</p>' + _report(case)
        case_body += '<div class="practice-unknown"><strong>아직 확인하지 못한 내용</strong>' + _list(case.get("unknowns", [])) + '</div>'
        case_body += f'<div class="practice-memory"><span>다음 주행에서 떠올릴 순서</span><p>{_e(case["mnemonic"])}</p></div>'
        case_body += '<h3>상황에서 실행할 대응 순서</h3>' + _steps(case)
        case_body += '<h3>피할 행동</h3>' + _list(case.get("avoid", []))
        case_body += '<h3>연습 후 말로 확인하기</h3>' + _list(case.get("checks", []), "practice-checks")
        if course in COURSE_FILES:
            fragment = quote(str(case.get("related_course_anchor", "")), safe="-_")
            case_body += f'<p class="practice-related"><a href="../{COURSE_FILES[course]}#{fragment}">{_e(course)} 코스의 해당 학습 구간 보기</a> · <a href="course-{course.lower()}-video.html">시간별 교육영상 분석</a></p>'
        body += builder.section(anchor, str(case["title"]), case_body)
        default_label = f"{course} 코스 " + ("진출 순서" if case.get("report_label") == "사용자 제안" else "경험과 대응")
        toc.append((anchor, str(case.get("toc_label", default_label))))
    common = "".join(f'<div class="practice-common-item"><h3>{_e(item["title"])}</h3><p>{_e(item["body"])}</p></div>' for item in data.get("common", []))
    body += builder.section("common-practice", "출발·회전에 공통으로 적용할 연습", common)
    toc.append(("common-practice", "공통으로 연습할 판단"))
    body += builder.section("instructor-checks", "교육차량에서 지도강사와 확인할 것", _list(data.get("instructor_checks", [])))
    toc.append(("instructor-checks", "지도강사와 확인"))
    sources = '<p class="practice-source-note">아래는 공식 기준을 확인하는 자료입니다. 사용자 경험·제안과 구분하며, 사례를 독립적으로 입증하거나 실제 채점 사유를 확정하는 자료는 아닙니다.</p>'
    for source in data.get("sources", []):
        url = _url(source.get("url", ""))
        title = _e(source["title"])
        link = f'<a href="{_e(url)}" target="_blank" rel="noopener">{title}</a>' if url else title
        sources += f'<div class="practice-source"><h3>{link}</h3><p>{_e(source["summary"])}</p></div>'
    body += builder.section("official-sources", "경험과 구분해 확인할 공식 근거", sources)
    toc.append(("official-sources", "공식 근거"))
    slug = "practice-notes.html"
    page = builder.shell(slug, str(data["title"]), str(data["intro"]), body, toc, [], "실전 대응 정리")
    page = page.replace('<link rel="stylesheet" href="../assets/references.css">', '<link rel="stylesheet" href="../assets/references.css"><link rel="stylesheet" href="../assets/practice.css">')
    page = page.replace('<span>원자료 분석 2026.11.19</span>', f'<span>주의사항 정리 기준 {_e(date)}</span>')
    page = page.replace('<span>웹 정리 2026.11.29</span>', '<span>경험·연습 제안·공식 근거 구분</span>')
    (builder.out / slug).write_text(page, encoding="utf-8")
    return {"path": "materials/" + slug, "title": str(data["title"]), "description": str(data["intro"]), "group": "guide"}
