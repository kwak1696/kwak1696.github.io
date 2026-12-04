"""Render the data-backed automatic-car preparation and departure guide."""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import urlsplit

from reference_pages import ReferenceBuilder


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _id(section: dict) -> str:
    value = str(section["id"])
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value):
        raise ValueError("Automatic-guide section IDs must be safe HTML fragments")
    return value


def _safe_url(value: object) -> str | None:
    value = str(value).strip()
    parsed = urlsplit(value)
    if parsed.scheme in ("https", "http") and parsed.netloc and not parsed.username and not parsed.password:
        return value
    return None


def _sequence(values: list) -> str:
    return '<ol class="auto-sequence">' + "".join(f"<li><span>{_e(value)}</span></li>" for value in values) + "</ol>"


def _links(data: dict, prefix: str) -> str:
    sections = data.get("sections", [])
    lookup = {_id(section): section for section in sections}
    selected = [lookup[key] for key in ("prepare", "engine", "depart", "finish") if key in lookup]
    if len(selected) < 3:
        selected = sections[:3]
    return '<nav class="auto-jump-links" aria-label="출발 준비 단계 찾기">' + "".join(
        f'<a href="{prefix}#{_id(section)}">{_e(section["title"])}</a>' for section in selected
    ) + "</nav>"


def course_automatic_section(course: str, data: dict) -> str:
    """Return a common preparation card for any of the four course pages."""
    if course not in ("A", "B", "C", "D"):
        return ""
    return (
        '<section id="before-start" class="section-block auto-course-section">'
        '<div class="section-heading"><div><p class="eyebrow">BEFORE YOU START</p>'
        '<h2>시동 전부터 출발 순서 찾기</h2></div></div>'
        '<div class="auto-course-card"><div class="auto-course-copy">'
        f'<h3>{_e(data["title"])}</h3><p>{_e(data["intro"])}</p></div>'
        + _links(data, "materials/automatic-start.html")
        + '<p class="auto-course-scope">' + _e(data["scope_note"]) + '</p>'
        '<a class="text-link auto-detail-link" href="materials/automatic-start.html">준비·시동·출발·종료 전체 순서 보기</a>'
        '</div></section>'
    )


def build_automatic_page(dist: Path, origin: str, content: dict, routes: dict, data: dict) -> dict:
    """Write the static HTML reader; the data remains the source of instructions."""
    builder = ReferenceBuilder(Path(dist), origin, content, routes)
    sections = data.get("sections", [])
    section_ids = [_id(section) for section in sections]
    if len(section_ids) != len(set(section_ids)) or set(section_ids) & {"quick-order", "checks", "official-sources"}:
        raise ValueError("Automatic-guide section IDs must be unique")
    body = builder.section("quick-order", "빠른 순서로 먼저 보기", _sequence(data.get("quick_sequence", [])) + _links(data, ""))
    toc = [("quick-order", "빠른 순서")]
    for section in sections:
        anchor = _id(section)
        section_body = f'<p class="auto-section-intro">{_e(section["intro"])}</p>' if section.get("intro") else ""
        steps = "".join(
            f'<li><h3>{_e(step["title"])}</h3><p>{_e(step["body"])}</p></li>'
            for step in section.get("steps", [])
        )
        section_body += '<ol class="auto-steps">' + steps + '</ol>'
        if section.get("notes"):
            section_body += '<aside class="auto-note"><strong>이 단계에서 함께 확인</strong><ul>' + "".join(
                f'<li>{_e(note)}</li>' for note in section["notes"]
            ) + '</ul></aside>'
        body += builder.section(anchor, str(section["title"]), section_body)
        toc.append((anchor, str(section["title"])))
    body += builder.section("checks", "연습 후 순서를 말로 확인하기", '<ul class="auto-checks">' + "".join(
        f'<li>{_e(check)}</li>' for check in data.get("checks", [])
    ) + '</ul>')
    toc.append(("checks", "연습 확인 목록"))
    sources = ""
    for source in data.get("sources", []):
        title = _e(source["title"])
        url = _safe_url(source.get("url", ""))
        link = f'<a href="{_e(url)}" target="_blank" rel="noopener">{title}</a>' if url else title
        sources += f'<div class="auto-source"><h3>{link}</h3><p>{_e(source["summary"])}</p></div>'
    body += builder.section("official-sources", "절차를 대조한 공식 자료", sources)
    toc.append(("official-sources", "공식 자료"))
    slug = "automatic-start.html"
    title, description = str(data["title"]), str(data["intro"])
    page = builder.shell(slug, title, description, body, toc, [], "2종 자동 공통 절차")
    page = page.replace('<link rel="stylesheet" href="../assets/references.css">', '<link rel="stylesheet" href="../assets/references.css"><link rel="stylesheet" href="../assets/automatic.css">')
    date = str(data.get("updated_on", "")).replace("-", ".")
    page = page.replace('<span>원자료 분석 2026.11.19</span>', f'<span>차량 조작 자료 정리 기준 {_e(date)}</span>')
    page = page.replace('<span>웹 정리 2026.11.29</span>', '<span>2종 자동 · 교육차량 기준 확인</span>')
    scope = '<aside class="auto-scope"><strong>이 안내의 적용 범위</strong><p>' + _e(data["scope_note"]) + '</p></aside>'
    page = re.sub(r'<aside class="reference-note"><strong>자료의 시점을 구분해 읽어주세요\.</strong><p>.*?</p></aside>', lambda _: scope, page, count=1, flags=re.S)
    (builder.out / slug).write_text(page, encoding="utf-8")
    return {"path": "materials/" + slug, "title": title, "description": description, "group": "guide"}
