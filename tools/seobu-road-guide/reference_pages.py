"""Build readable, static HTML pages for the guide's source materials.

The original evidence files remain available as secondary downloads. No Markdown,
PDF viewer, or JavaScript dependency is needed to read the generated pages.
"""
from __future__ import annotations

import html
import json
import posixpath
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


COURSE_FILES = {"A": "index.html", "B": "b.html", "C": "c.html", "D": "d.html"}
VIDEO_IDS = {"A": "jfBN2DnrpoM", "B": "9beXXWS7ojo", "C": "sPeTvOj_GIo", "D": "VrMp7-s5vVA"}
SPECS = {
    "detailed-guide.md": ("guide.html", "사진과 함께 읽는 전체 가이드", "코스도·교육영상·거리뷰를 대조한 A–D 통합 설명입니다.", "guide"),
    "video-crosscheck.md": ("video-crosscheck.html", "교육영상·거리뷰 대조 분석", "영상의 시간별 근거와 거리뷰 편집의 범위를 함께 확인합니다.", "analysis"),
    "comment-review.md": ("comment-review.html", "공개 댓글과 변경 제보 검토", "공개 댓글 21개에서 확인한 변경 제보와 미확정 항목을 구분합니다.", "analysis"),
    "source-index.json": ("sources.html", "자료 출처와 편집 기록", "이 가이드에서 사용하는 문서·사진·영상의 출처를 살펴봅니다.", "records"),
    "route-plan.json": ("route-plan.html", "촬영 전 경로 계획과 확인 항목", "거리뷰 촬영 전에 작성한 계획입니다. 최종 경로 설명과 구분해 읽습니다.", "records"),
    "comment-manifest.json": ("comment-records.html", "공개 댓글 수집 기록", "코스별 댓글 수와 조회 범위를 확인합니다.", "records"),
    "C-edit-verification.json": ("c-edit-records.html", "C 로드뷰 편집 검증 기록", "선택한 원본 구간, 생략 표시와 영상 검증 결과를 확인합니다.", "records"),
    "D-edit-verification.json": ("d-edit-records.html", "D 로드뷰 편집·재사용 기록", "D 고유 촬영과 B 공통 구간의 연결 범위를 확인합니다.", "records"),
    "capture-index.json": ("capture-records.html", "거리뷰 촬영 기록", "촬영 시점·거리뷰 촬영월·경유지와 제외한 장면을 구분합니다.", "records"),
    "C-roadview-events.json": ("c-roadview-events.html", "C 로드뷰 촬영 이벤트", "원본 녹화의 주요 시점과 위치 확인 기록입니다.", "records"),
    "D-roadview-events.json": ("d-roadview-events.html", "D 로드뷰 촬영 이벤트", "D 출발·첫 좌회전의 위치 확인 기록입니다.", "records"),
    "web-video-manifest.json": ("web-video-records.html", "웹 영상 변환과 공개본 기록", "웹용 영상의 길이·크기·공개본 화면 정리 내역을 확인합니다.", "records"),
    "official-road-page-2026-11-19.html.txt": ("official-archive.html", "학원 안내 페이지 보관 기록", "2026년 11월 19일 보관한 공식 안내 페이지의 텍스트와 영상 연결입니다.", "records"),
}
for _course in "ABCD":
    SPECS[f"{_course}-video-analysis.md"] = (
        f"course-{_course.lower()}-video.html", f"{_course} 코스 시간별 영상 분석",
        f"{_course} 교육영상의 안내 시점과 확인한 장면을 자세히 살펴봅니다.", "course",
    )


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def resource_registry(dist: Path | None = None) -> dict[str, str]:
    """Map existing course-page asset paths to HTML reader paths."""
    result = {f"assets/source/{name}": f"materials/{spec[0]}" for name, spec in SPECS.items()}
    result["assets/source/seobu-A-D-photo-guide.pdf"] = "materials/guide.html"
    result["assets/source/original-course-map.jpg"] = "materials/maps.html#original-map"
    for course in "ABCD":
        lower = course.lower()
        result[f"assets/videos/roadview-{course}.mp4"] = f"materials/roadview-{lower}.html"
        result[f"assets/images/map-{course}.jpg"] = f"materials/maps.html#map-{course}"
        result[f"assets/images/hero-{course}.jpg"] = f"materials/roadview-{lower}.html#roadview-reference"
    result["assets/images/academy-entrance-roadview.jpg"] = "materials/guide.html#academy-entrance"
    result["assets/images/B-bridge-caption-282.jpg"] = "materials/guide.html#bridge-compare"
    result["assets/images/D-bridge-caption-308.jpg"] = "materials/guide.html#bridge-compare"
    if dist is not None:
        for image in (Path(dist) / "assets/images").glob("video-?-*.jpg"):
            match = re.fullmatch(r"video-([ABCD])-(\d+)\.jpg", image.name)
            if match:
                course, seconds = match.groups()
                result[f"assets/images/{image.name}"] = f"materials/course-{course.lower()}-video.html#frame-{seconds}"
    return result


# Field labels are Korean; raw field names are retained only in optional detail
# labels when a less common future key has not yet been translated.
LABELS = {
    "action": "행동", "additional_freeze_passes": "추가 정지화면 처리", "audio_note": "음성 기록",
    "bufsize": "압축 버퍼", "bytes": "파일 크기 (바이트)", "captured_at": "확인 시각",
    "captures": "촬영 장면", "certainty": "확인 범위", "channel_matches": "지정 채널 일치",
    "check": "다시 확인할 항목", "codec": "영상 형식", "codec_name": "코덱", "codec_type": "스트림 종류",
    "comment_claim": "일반 이용자의 변경 제보", "comment_url": "제보 댓글", "common_capture_rules": "공통 촬영 원칙",
    "coordinate_policy": "좌표 처리 원칙", "copy": "웹 공개본", "course": "코스", "coverage": "촬영 범위",
    "coverage_limit": "촬영·편집의 한계", "created_at": "작성 시각", "crf": "압축 품질 설정",
    "crop_applies_to_courses": "화면 정리 대상 코스", "crop_filters": "화면 정리 범위", "decode_validation": "재생 파일 검증",
    "direction_evidence": "같은 진행방향의 근거", "distance_basis": "거리의 기준", "distance_note": "거리 판독 주의",
    "distance_uncertainties": "미확정 거리", "duration": "재생 길이", "duration_delta_seconds": "원본과의 길이 차이 (초)",
    "duration_seconds": "재생 길이 (초)", "exclude_from_video": "편집본에서 제외", "exclude_reason": "제외 이유",
    "excluded": "제외한 장면", "faststart_verified": "빠른 재생 시작 확인", "file": "원본 파일",
    "files": "자료 목록", "finish": "종료 지점", "format": "파일 형식", "frame_or_content_cropping": "화면 일부 정리 적용",
    "freeze_detection_threshold": "정지화면 검출 기준", "freeze_passes": "정지화면 처리 내역", "freeze_threshold": "검출 기준",
    "full_duration_preserved": "전체 재생 길이 유지", "full_frame_preserved": "원본 전체 화면 유지", "generated_at": "생성 시각",
    "height": "세로 크기 (px)", "id": "기록 식별자", "keep_seconds": "사용한 원본 구간 (초)",
    "keep_source_seconds": "유지한 원본 구간 (초)", "known_address": "자료상 주소", "label": "표시 내용",
    "labels": "편집 안내 자막", "local_originals_unchanged": "로컬 원본 유지", "map_km": "코스도 누적거리 (km)",
    "map_no": "코스도 번호", "map_total_km": "코스도 총거리 (km)", "match_note": "대응 관계 주의",
    "maxrate": "최대 전송률 설정", "method": "확인 방법", "movflags": "재생 시작 설정", "navigation_method": "거리뷰 이동 원칙",
    "note": "기록 내용", "notes": "주의사항", "old_instruction": "과거 영상 안내", "old_video_claim": "과거 영상의 설명",
    "old_video_id": "교육영상 식별자", "old_video_time": "교육영상 시점", "old_video_url": "교육영상",
    "operation": "공개본 처리", "original": "이전 작업의 자료", "original_duration_seconds": "원본 재생 길이 (초)",
    "original_filename": "원본 파일명", "output": "편집 결과 파일", "pdf_page_count": "PDF 쪽 수",
    "pdf_replaced_pages": "사진을 정리한 PDF 쪽", "pdf_text_and_page_boxes_preserved": "PDF 글과 지면 배치 유지",
    "pipeline_note": "변환 단계 설명", "pix_fmt": "픽셀 형식", "pixel_format": "픽셀 형식", "place": "장소",
    "policy": "자료를 읽는 기준", "position_check": "위치 확인 항목", "poster_crop_boxes_xyxy": "미리보기 사진 정리 범위",
    "prepared_by": "분석 기록 담당", "prepared_on": "준비일", "preset": "압축 설정", "priority_change_checks": "우선 확인할 변경 사항",
    "priority_check": "우선 확인 항목", "probe": "영상 파일 정보", "programs": "프로그램 정보", "public_derivative_input_sha256": "공개본 입력 파일 검증값",
    "public_media_revision": "공개용 사진·영상 정리", "public_ui_crop_note": "공개본 화면 정리 설명",
    "public_ui_crop_xyxy": "공개본 화면 정리 범위", "r_frame_rate": "초당 화면 수", "raw_file": "원 수집 기록 파일",
    "remaining_freezes_over_2s": "2초 초과 정지화면 잔여 구간", "reply_count": "답글 수", "reply_total": "전체 답글 수",
    "reported_count": "플랫폼 표시 댓글 수", "retrieved_at": "조회 시각", "retrieved_count": "확보한 댓글 수",
    "reuse_from": "공통 영상 사용 시작", "reuse_until": "공통 영상 사용 종료", "roadview_date": "거리뷰 도로 촬영월",
    "routes": "코스별 촬영 계획", "schema_version": "기록 형식 버전", "scope": "조회 범위", "search_hint": "출발 위치 검색 단서",
    "seconds": "원본 영상 시점 (초)", "selected_source_seconds": "최종 선택 원본 구간 (초)", "seq": "운행 순서",
    "sequence": "촬영 순서", "sha256": "파일 검증값 (SHA-256)", "shared_with": "다른 코스와 연결",
    "size": "크기", "size_bytes": "파일 크기 (바이트)", "size_mib": "파일 크기 (MiB)", "sort": "정렬 기준",
    "source": "원본", "source_analysis_on": "원자료 분석일", "source_documents": "근거 문서", "source_freezes": "원본 정지화면 구간",
    "source_root_label": "이전 작업 구분", "source_url": "확인한 원문 위치", "sources": "사용한 원본 자료", "start": "출발 지점",
    "status": "확인 상태", "stream_groups": "스트림 묶음", "streams": "영상·음성 정보", "title": "자료명",
    "top_level_count": "본문 댓글 수", "top_level_total": "전체 본문 댓글 수", "total_retrieved": "확보한 전체 댓글 수",
    "transformation": "웹 영상 변환 설정", "uploader_comment_count": "업로더 댓글 수", "url": "확인 위치",
    "verification": "확인할 방법", "video_codec": "영상 코덱", "video_id": "영상 식별자", "video_time": "교육영상 시점",
    "videos": "코스별 영상", "waypoint": "경유지", "waypoints": "순서대로 보는 경유지", "web_path": "웹 영상", "width": "가로 크기 (px)",
    "A": "A 코스", "B": "B 코스", "C_D_unchanged": "C·D 영상 원본 공개본 유지",
}


def field_label(key: str) -> str:
    if key.startswith("images/hero-"):
        return f"{key.split('-')[-1].split('.')[0]} 코스 미리보기 사진"
    return LABELS.get(key, "세부 항목 · " + key.replace("_", " "))


def clock(value: float | int) -> str:
    value = float(value)
    return f"{int(value // 60):02d}:{value % 60:06.3f}".rstrip("0").rstrip(".")


def plain_title(text: str) -> str:
    return re.sub(r"[*_`]", "", text).strip()


class ArchiveText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ignore = 0
        self.lines: list[str] = []
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.ignore += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.ignore = max(0, self.ignore - 1)
    def handle_data(self, data):
        if not self.ignore:
            value = " ".join(data.split())
            if value:
                self.lines.append(value)


class ReferenceBuilder:
    def __init__(self, dist: Path, origin: str, content: dict, routes: dict):
        self.dist = Path(dist)
        self.out = self.dist / "materials"
        self.out.mkdir(parents=True, exist_ok=True)
        self.origin = origin.rstrip("/")
        self.content = content
        self.routes = routes
        self.registry = resource_registry(self.dist)
        self.source_index = json.loads((self.dist / "assets/source/source-index.json").read_text(encoding="utf-8"))
        self.original_to_asset = {posixpath.normpath(item["original"]): "assets/" + item["copy"] for item in self.source_index["files"]}
        self.asset_to_original = {value: key for key, value in self.original_to_asset.items()}
        self.unresolved: set[str] = set()
        self.pages: list[dict] = []

    def asset_link(self, asset: str, *, raw: bool = False) -> str:
        if not raw and asset in self.registry:
            return self.registry[asset].removeprefix("materials/")
        return "../" + asset

    def resolve(self, href: str, source_asset: str = "") -> str | None:
        href = html.unescape(href).strip()
        url = urlsplit(href)
        if url.scheme in ("https", "http") and url.netloc:
            return href
        if url.scheme or url.netloc or href.startswith("//"):
            return None
        if href.startswith("#"):
            return None  # old Markdown slug IDs are not used in the HTML reader
        path = unquote(url.path).replace("\\", "/")
        original = self.asset_to_original.get(source_asset, "")
        candidates = [posixpath.normpath(path)]
        if original:
            candidates.insert(0, posixpath.normpath(posixpath.join(posixpath.dirname(original), path)))
        if path.startswith("assets/") and path in self.registry:
            return self.asset_link(path)
        for candidate in candidates:
            if candidate in self.original_to_asset:
                return self.asset_link(self.original_to_asset[candidate])
        # The retained source documents use their original Korean names.
        basename = posixpath.basename(path)
        for original_name, asset in self.original_to_asset.items():
            if posixpath.basename(original_name) == basename:
                return self.asset_link(asset)
        for course in "ABCD":
            if basename == f"{course}-{VIDEO_IDS[course]}.mp4":
                return f"https://www.youtube.com/watch?v={VIDEO_IDS[course]}"
            if basename.startswith(course + "코스") and basename.endswith(".mp4"):
                return f"roadview-{course.lower()}.html"
        # All frame fallbacks retain the exact referenced video second; they
        # never substitute a nearby photograph as if it were the same evidence.
        frame_match = re.search(r"(?:frames-([ABCD])[/])?([ABCD])-(?:target-|detail-)?(\d+)(s)?\.(?:jpe?g|png)$", path, re.I)
        minute_match = re.search(r"([ABCD])-(\d+)m(\d+)\.(?:jpe?g|png)$", path, re.I)
        course = None
        second = None
        if frame_match:
            course = frame_match.group(2).upper()
            second = int(frame_match.group(3))
        elif minute_match:
            course = minute_match.group(1).upper()
            second = int(minute_match.group(2)) * 60 + int(minute_match.group(3))
        if course is not None:
            asset = f"assets/images/video-{course}-{second:03d}.jpg"
            if (self.dist / asset).is_file():
                return f"course-{course.lower()}-video.html#frame-{second:03d}"
            return f"https://www.youtube.com/watch?v={VIDEO_IDS[course]}&t={second}s"
        self.unresolved.add(href)
        return None

    def inline(self, text: str, source_asset: str = "") -> str:
        # Parse Markdown tokens before escaping; generated HTML is never accepted
        # from the original text and URL schemes are restricted in resolve().
        pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*")
        output = []
        offset = 0
        for match in pattern.finditer(text):
            output.append(escape(text[offset:match.start()]))
            if match.group(1) is not None:
                label, href = match.group(1), match.group(2)
                resolved = self.resolve(href, source_asset)
                if resolved:
                    external = ' target="_blank" rel="noopener"' if resolved.startswith(("http://", "https://")) else ""
                    output.append(f'<a href="{escape(resolved)}"{external}>{self.inline(label, source_asset)}</a>')
                else:
                    output.append(f'<span class="reference-unavailable" title="원문에서 참조한 자료는 이 웹 공개본에 포함되지 않았습니다.">{escape(label)} <small>(원문 참조)</small></span>')
            elif match.group(3) is not None:
                output.append(f"<code>{escape(match.group(3))}</code>")
            elif match.group(4) is not None:
                output.append(f"<strong>{escape(match.group(4))}</strong>")
            else:
                output.append(f"<em>{escape(match.group(5))}</em>")
            offset = match.end()
        output.append(escape(text[offset:]))
        return "".join(output)

    def markdown(self, asset: str) -> tuple[str, list[tuple[str, str]]]:
        source = (self.dist / asset).read_text(encoding="utf-8")
        lines = source.splitlines()
        output: list[str] = []
        toc: list[tuple[str, str]] = []
        paragraph: list[str] = []
        list_kind = None
        fenced: list[str] | None = None
        count = 0

        def flush_paragraph():
            if paragraph:
                output.append("<p>" + self.inline(" ".join(paragraph), asset) + "</p>")
                paragraph.clear()

        def close_list():
            nonlocal list_kind
            if list_kind:
                output.append(f"</{list_kind}>")
                list_kind = None

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                flush_paragraph(); close_list()
                if fenced is None:
                    fenced = []
                else:
                    output.append('<div class="reference-note"><code>' + escape("\n".join(fenced)).replace("\n", "<br>") + "</code></div>")
                    fenced = None
                continue
            if fenced is not None:
                fenced.append(line)
                continue
            if not stripped:
                flush_paragraph(); close_list(); continue
            heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if heading:
                flush_paragraph(); close_list()
                if len(heading.group(1)) == 1:
                    # The source title is the page's H1, not a duplicate body H1.
                    continue
                count += 1
                anchor = f"section-{count}"
                level = min(4, max(2, len(heading.group(1))))
                title = heading.group(2)
                output.append(f'<h{level} id="{anchor}">{self.inline(title, asset)}</h{level}>')
                if level == 2:
                    toc.append((anchor, plain_title(title)))
                continue
            item = re.match(r"^(?:([-*])\s+|(\d+)\.\s+)(.+)$", stripped)
            if item:
                flush_paragraph()
                kind = "ul" if item.group(1) else "ol"
                if list_kind != kind:
                    close_list(); list_kind = kind
                    start = f' start="{item.group(2)}"' if kind == "ol" and item.group(2) != "1" else ""
                    output.append(f"<{kind}{start}>")
                output.append("<li>" + self.inline(item.group(3), asset) + "</li>")
                continue
            if stripped.startswith(">"):
                flush_paragraph(); close_list()
                output.append('<blockquote class="reference-note">' + self.inline(stripped.lstrip("> "), asset) + "</blockquote>")
                continue
            close_list()
            paragraph.append(stripped)
        flush_paragraph(); close_list()
        if fenced is not None:
            output.append('<div class="reference-note"><code>' + escape("\n".join(fenced)).replace("\n", "<br>") + "</code></div>")
        return "\n".join(output), toc

    def figure(self, asset: str, caption: str, anchor: str | None = None) -> str:
        identifier = f' id="{escape(anchor)}"' if anchor else ""
        return f'<figure class="reference-figure"{identifier}><a href="../{escape(asset)}" data-reference-image="../{escape(asset)}" data-reference-caption="{escape(caption)}"><img src="../{escape(asset)}" alt="{escape(caption)}" loading="lazy"></a><figcaption>{escape(caption)}</figcaption></figure>'

    def value(self, value: object, key: str = "", depth: int = 0) -> str:
        if value is None:
            return '<span class="record-empty">미기록·미확정</span>'
        if isinstance(value, bool):
            return "예" if value else "아니오"
        if isinstance(value, (int, float)):
            return escape(value)
        if isinstance(value, str):
            if value.startswith(("https://", "http://")):
                label = "네이버 거리뷰에서 위치 보기" if "map.naver.com" in value else "원문에서 확인" if "youtube.com" not in value else "YouTube에서 확인"
                return f'<a href="{escape(value)}" target="_blank" rel="noopener">{label}</a>'
            if value == "planning_only_not_roadview_verified":
                return "촬영 전 계획 · 거리뷰 확인 완료를 의미하지 않음"
            if value == "newest":
                return "최신순"
            if value == "video":
                return "영상"
            if key in ("copy", "web_path", "source_documents"):
                asset = "assets/" + value if key == "copy" else "assets/" + posixpath.normpath(posixpath.join("source", value))
                if asset in self.registry:
                    return f'<a href="{escape(self.asset_link(asset))}">HTML 상세 보기</a>'
            return escape(value).replace("\n", "<br>")
        if isinstance(value, dict):
            if not value:
                return "기록 없음"
            rows = "".join(f'<tr><th scope="row">{escape(field_label(field))}</th><td>{self.value(item, field, depth+1)}</td></tr>' for field, item in value.items())
            return f'<div class="reference-table-scroll"><table class="record-table"><tbody>{rows}</tbody></table></div>'
        if isinstance(value, list):
            if not value:
                return '<span class="record-empty">해당 기록 없음</span>'
            if all(isinstance(item, list) and len(item) == 2 and all(isinstance(n, (int, float)) for n in item) for item in value) and ("seconds" in key or "freeze" in key):
                rows = "".join(f'<tr><td>{escape(item[0])}초 · {clock(item[0])}</td><td>{escape(item[1])}초 · {clock(item[1])}</td></tr>' for item in value)
                return f'<div class="reference-table-scroll"><table class="record-table"><thead><tr><th>원본 시작</th><th>원본 종료</th></tr></thead><tbody>{rows}</tbody></table></div>'
            if all(isinstance(item, dict) for item in value):
                items = []
                for n, item in enumerate(value):
                    title = item.get("title") or item.get("place") or item.get("waypoint") or item.get("label") or item.get("note") or item.get("file") or f"{field_label(key)} {n+1}"
                    if item.get("course"):
                        title = f"{item['course']} 코스 · {title}"
                    if item.get("seconds") is not None:
                        title = f"{clock(item['seconds'])} · {title}"
                    if item.get("exclude_from_video"):
                        title = f"편집본 제외 · {title}"
                    items.append(f'<details class="reference-record"><summary>{escape(title)}</summary><div class="record-value">{self.value(item, key, depth+1)}</div></details>')
                return '<div class="record-list">' + "".join(items) + "</div>"
            if all(isinstance(item, (str, int, float)) for item in value):
                return '<ul class="record-list">' + "".join("<li>" + self.value(item, key, depth+1) + "</li>" for item in value) + "</ul>"
            return '<div class="record-list">' + "".join(self.value(item, key, depth+1) for item in value) + "</div>"
        return escape(value)

    def section(self, anchor: str, title: str, body: str) -> str:
        return f'<section class="reference-section" id="{escape(anchor)}"><h2>{escape(title)}</h2>{body}</section>'

    def shell(self, slug: str, title: str, description: str, body: str, toc: list[tuple[str, str]], downloads: list[tuple[str, str]], category: str = "참고자료") -> str:
        nav = "".join(f'<a href="../{COURSE_FILES[c]}">{c} 코스</a>' for c in "ABCD")
        toc_html = "".join(f'<a href="#{escape(anchor)}">{escape(label)}</a>' for anchor, label in toc)
        downloads_html = "".join(f'<a href="../{escape(asset)}" download>{escape(label)}</a>' for asset, label in downloads)
        download_section = f'<section class="reference-download" id="original-files"><h2>원본 파일이 필요한 경우</h2><p>본문은 이 페이지에서 읽을 수 있습니다. 보관·오프라인 확인용 파일은 아래에서 저장할 수 있습니다.</p><div class="reference-actions">{downloads_html}</div></section>' if downloads else ""
        toc_html += '<a href="#original-files">원본 파일 보관</a>' if downloads else ""
        related = '<section class="reference-related"><h2>이어서 볼 자료</h2><div class="reference-grid"><a class="reference-card" href="index.html"><strong>자료 모음</strong><span>분석·사진·촬영 기록 전체 보기</span></a><a class="reference-card" href="guide.html"><strong>사진과 함께 읽는 전체 가이드</strong><span>A–D 흐름과 미확정 사항 정리</span></a><a class="reference-card" href="maps.html"><strong>코스도 모아보기</strong><span>원본과 코스별 지도를 함께 보기</span></a></div></section>'
        return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#2563eb"><title>{escape(title)} | 서부 도로주행 자료</title><meta name="description" content="{escape(description)}"><link rel="canonical" href="{escape(self.origin)}/materials/{slug}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}"><meta property="og:url" content="{escape(self.origin)}/materials/{slug}"><link rel="icon" href="../assets/favicon.png"><link rel="stylesheet" href="../assets/styles.css"><link rel="stylesheet" href="../assets/references.css"><script src="../assets/references.js" defer></script></head>
<body class="reference-page" style="--accent:#2563eb;--accent-rgb:37,99,235"><a class="skip-link" href="#reference-main">본문으로 건너뛰기</a><header class="site-header"><div class="header-inner"><a class="brand" href="../index.html"><span class="brand-mark" aria-hidden="true">S</span><span>서부 도로주행<small>REFERENCE LIBRARY</small></span></a><nav class="reference-course-nav" aria-label="코스와 자료 선택">{nav}<a href="index.html" aria-current="{'page' if slug == 'index.html' else 'false'}">자료 모음</a></nav><div class="header-actions"><button type="button" class="icon-button" data-reference-print>인쇄</button><button type="button" class="icon-button" data-reference-copy>링크 복사</button></div></div></header>
<main class="reference-shell" id="reference-main"><nav class="reference-breadcrumbs" aria-label="현재 위치"><a href="../index.html">코스 가이드</a><span aria-hidden="true">/</span><a href="index.html">자료 모음</a><span aria-hidden="true">/</span><span>{escape(category)}</span></nav><section class="reference-hero"><p class="eyebrow">READ THE REFERENCES</p><h1>{escape(title)}</h1><p>{escape(description)}</p><div class="reference-meta"><span>원자료 분석 2026.11.19</span><span>웹 정리 2026.11.29</span><span>자료 유형 · {escape(category)}</span></div></section><aside class="reference-note"><strong>자료의 시점을 구분해 읽어주세요.</strong><p>코스도는 2020.11.09 시행 표기, 교육영상 화면은 2019–2020년, 거리뷰 도로 촬영월은 구간별 2024–2025년입니다. 현재 차로·신호·제한속도·유턴 조건·정확한 정차점은 현장에서 확인합니다.</p></aside><div class="reference-layout"><aside class="reference-toc"><strong>이 페이지에서</strong><nav aria-label="자료 목차">{toc_html}</nav></aside><article class="reference-article">{body}{download_section}</article></div>{related}</main><footer class="site-footer"><div><strong>서부 도로주행 가이드</strong><p>코스도 · 교육영상 · 거리뷰를 함께 보는 개인 학습 자료</p></div><p>학원이 운영하는 공식 사이트가 아닙니다.<br>현재 도로 상황과 현장 지시를 먼저 확인하세요.</p></footer><div class="reference-status" data-reference-status role="status" aria-live="polite"></div></body></html>'''

    def write(self, slug: str, title: str, description: str, body: str, toc: list[tuple[str, str]], downloads: list[tuple[str, str]] | None = None, category: str = "참고자료", group: str = "analysis"):
        (self.out / slug).write_text(self.shell(slug, title, description, body, toc, downloads or [], category), encoding="utf-8")
        self.pages.append({"path": "materials/" + slug, "title": title, "description": description, "group": group})

    def guide_appendix(self) -> tuple[str, list[tuple[str, str]]]:
        body = self.section("academy-entrance", "사진으로 보는 학원 진입로", self.figure("assets/images/academy-entrance-roadview.jpg", "학원 진입로 거리뷰 참고 장면 · 화면 촬영월 2024년 11월"))
        toc = [("academy-entrance", "학원 진입로 사진")]
        for course in "ABCD":
            caption = {"A": "한가람 부근 도로 참고 장면. A 편집본에는 탐색·재시작 장면이 남아 있습니다.", "B": "고창마을 접근 장면. B는 직진하고 D는 다른 도로에서 접근해 좌회전합니다.", "C": "유턴 접근 장면. 작은 보조표지 글자는 이 자료만으로 확정하지 못했습니다.", "D": "고창마을에서 김포한강3로로 좌회전한 출구. 이후 B와 같은 방향으로 합류합니다."}[course]
            anchor = "photo-" + course.lower()
            body += self.section(anchor, f"{course} 코스 사진 부록", self.figure(f"assets/images/map-{course}.jpg", f"{course} 코스도 · 2020.11.09 시행 표기") + self.figure(f"assets/images/hero-{course}.jpg", caption))
            toc.append((anchor, f"{course} 코스 사진 부록"))
        body += self.section("bridge-compare", "B·D 교량 번호 자막 비교", '<p>같은 곡면 고층건물 옆 교차로를 B는 금빛수로5교, D는 금빛수로1교로 다르게 표시합니다. 정확한 현행 명칭은 미확정이며, 자막 차이를 서로 다른 경로의 증거로 사용하지 않습니다.</p>' + self.figure("assets/images/B-bridge-caption-282.jpg", "B 교육영상 04:42 · 금빛수로5교 자막") + self.figure("assets/images/D-bridge-caption-308.jpg", "D 교육영상 05:08 · 금빛수로1교 자막"))
        toc.append(("bridge-compare", "B·D 자막 비교"))
        return body, toc

    def build_markdown_pages(self):
        for name, (slug, title, description, group) in SPECS.items():
            if not name.endswith(".md"):
                continue
            asset = "assets/source/" + name
            body, toc = self.markdown(asset)
            if name == "detailed-guide.md" or re.fullmatch(r"[ABCD]-video-analysis\.md", name):
                start_note = '<p>승차 후 시동을 거는 단계부터 찾는다면 <a href="automatic-start.html">2종 자동 시동·출발·종료 순서</a>를 먼저 읽습니다. 아래 영상의 출발 방향지시등과 첫 교차로 회전은 그다음 단계입니다.</p>'
                body = self.section("automatic-start", "시동 전 준비부터 확인하기", start_note) + body
                toc.insert(0, ("automatic-start", "2종 자동 시동·출발"))
            if name == "detailed-guide.md" or re.fullmatch(r"[ABCD]-video-analysis\.md", name):
                lane_target = "lane-changes.html" if name == "detailed-guide.md" else f"lane-changes.html#course-{name[0].lower()}"
                lane_note = '<p>네이버 거리뷰 편집본의 관찰 장면과 아래 과거 교육영상의 차로 안내를 서로 다른 재생시간으로 연결했습니다. <a href="' + lane_target + '">거리뷰 차로 준비 포인트 보기</a></p>'
                body = self.section("lane-reference", "차로 변경을 준비할 표식 찾아보기", lane_note) + body
                toc.insert(0, ("lane-reference", "차로 준비 포인트"))
            if name in ("B-video-analysis.md", "D-video-analysis.md"):
                body = '<aside class="reference-note"><strong>원문에 남은 교량 번호는 후속 대조와 함께 읽습니다.</strong><p>B 04:42와 D 05:08은 같은 곡면 고층건물 옆 교차로에 서로 다른 교량 번호를 붙였습니다. 아래 원문의 당시 판독은 기록으로 보존하며 현재 공식 명칭이나 서로 다른 경로의 확정으로 사용하지 않습니다. <a href="guide.html#bridge-compare">후속 자막 비교와 통합 가이드</a>를 우선 확인합니다.</p></aside>' + body
            if name == "C-video-analysis.md":
                body = '<aside class="reference-note"><strong>운양역 이후 과거 왼쪽 차로 변경의 현재 적용은 보류합니다.</strong><p>원문에 04:32 과거 영상 안내가 남아 있지만 공사 후 차로 연결이 달라졌다는 일반 이용자 제보가 있습니다. 현재 차로 연결과 유턴 보조표지를 현장에서 확인하기 전 해당 동작을 그대로 적용하지 않습니다. <a href="comment-review.html">변경 제보 검토</a>와 <a href="guide.html">통합 가이드</a>를 함께 읽습니다.</p></aside>' + body
            practice_courses = {
                "detailed-guide.md": ("B", "C", "D"),
                "B-video-analysis.md": ("B",),
                "C-video-analysis.md": ("C",),
                "D-video-analysis.md": ("D",),
            }.get(name, ())
            if practice_courses:
                labels = {
                    "B": "B 출발 직후 속도 관리 · 67km/h 경험과 대응",
                    "C": "C 시작 진출 · 사람 확인과 좌측 접근 차량 양보 순서",
                    "D": "D ⑨ 좌회전 · 무리한 가속과 우회전 차량의 진로 겹침 대응",
                }
                links = "".join(f'<li><a href="practice-notes.html#case-{course.lower()}">{escape(labels[course])}</a></li>' for course in practice_courses)
                if "C" in practice_courses:
                    links += '<li><a href="practice-notes.html#case-c-uturn">C 유턴 · 중앙선 침범 피드백과 회전 경로 확인</a></li>'
                introduction = '<p>아래 원문 분석과 별도로 제공된 사용자 경험·제안을 바탕으로 정리한 실전 주의사항입니다. 경험 기록, 연습 제안, 공식 근거와 미확정 사항을 구분해 읽을 수 있습니다.</p>'
                body = self.section("practice-update", "출발·회전 실전 주의사항 함께 보기", '<div class="reference-note">' + introduction + '<ul>' + links + '</ul></div>') + body
                toc.insert(0, ("practice-update", "실전 대응 함께 보기"))
            downloads = [(asset, "분석 원문 저장 (Markdown)")]
            if name == "detailed-guide.md":
                appendix, append_toc = self.guide_appendix()
                body += appendix; toc += append_toc
                downloads.insert(0, ("assets/source/seobu-A-D-photo-guide.pdf", "사진 포함 13쪽 PDF 저장"))
            if re.fullmatch(r"[ABCD]-video-analysis\.md", name):
                course = name[0]
                gallery = ""
                for image in sorted((self.dist / "assets/images").glob(f"video-{course}-*.jpg")):
                    seconds = int(image.stem.split("-")[-1])
                    gallery += self.figure("assets/images/" + image.name, f"{course} 교육영상 {clock(seconds)}의 원본 참고 프레임", "frame-" + f"{seconds:03d}")
                    gallery += f'<p><a href="https://www.youtube.com/watch?v={VIDEO_IDS[course]}&amp;t={seconds}s" target="_blank" rel="noopener">교육영상 {clock(seconds)}에서 확인</a></p>'
                body += self.section("evidence-frames", "확인한 대표 프레임", '<p>아래 사진은 해당 교육영상 재생 시점의 원본입니다. 현재 도로 상태나 현재 신호를 확정하지 않습니다.</p>' + gallery)
                toc.append(("evidence-frames", "대표 프레임"))
            self.write(slug, title, description, body, toc, downloads, "분석 문서", group)

    def build_maps(self):
        body = self.section("original-map", "A–D 원본 코스도 전체", '<p>사용자가 제공한 2020년 11월 9일 시행 표기 코스도입니다. 원본 해상도가 낮아 작은 지명과 거리 숫자는 확대해도 선명하지 않을 수 있습니다.</p>' + self.figure("assets/source/original-course-map.jpg", "A–D 원본 코스도 전체 · 작은 글자는 본문에서 확정한 내용과 대조합니다."))
        toc = [("original-map", "원본 코스도 전체")]
        for course in "ABCD":
            body += self.section("map-" + course, f"{course} 코스도", self.figure(f"assets/images/map-{course}.jpg", f"{course} 코스 · 약 {self.content[course]['distance']}km · 출발부터의 누적거리") + f'<p>{escape(self.content[course]["memory"])}</p><p><a href="../{COURSE_FILES[course]}">{course} 코스 구간별 가이드 보기</a></p>')
            toc.append(("map-" + course, f"{course} 코스도"))
        self.write("maps.html", "코스도 모아보기", "원본 전체 코스도와 A·B·C·D 코스별 지도를 함께 봅니다.", body, toc, [("assets/source/original-course-map.jpg", "원본 코스도 저장 (JPG)")], "코스도", "guide")

    def build_roadviews(self):
        for course in "ABCD":
            lower = course.lower()
            c = self.content[course]
            video = f"assets/videos/roadview-{course}.mp4"
            body = self.section("roadview-reference", f"{course} 로드뷰 보기", f'<div class="reference-video"><video controls playsinline preload="none" poster="../assets/images/hero-{course}.jpg" aria-label="{course} 코스 과거 거리뷰 참고 편집본"><source src="../{video}" type="video/mp4">이 브라우저는 동영상을 지원하지 않습니다. 아래 원본 파일 저장 링크를 이용해주세요.</video></div><p><strong>재생 길이 {escape(c["roadview"])}</strong> · {escape(c["roadviewNote"])}</p>')
            body += self.section("read-roadview", "영상에서 확인할 것", f'<p>{escape(c["memory"])}</p><p>{escape(c["notice"])}</p><ul><li>도로 외형과 접근·회전·출구를 연결해 봅니다.</li><li>생략 표시가 있는 회전은 교육영상의 해당 장면을 함께 확인합니다.</li><li>거리뷰 차량 위치·촬영 당시 신호 색은 시험차의 지정 차로·현재 신호를 입증하지 않습니다.</li><li>2026.11.19는 자료 제작·확인일입니다. 화면 속 도로는 2024–2025년 거리뷰이며, 영상 재생 길이는 실제 시험 소요시간이 아닙니다.</li></ul>')
            links = f'<p><a href="../{COURSE_FILES[course]}">{course} 구간별 가이드</a> · <a href="course-{lower}-video.html">시간별 교육영상 분석</a> · <a href="web-video-records.html">웹 영상 변환 기록</a></p>'
            links += '<p><a href="automatic-start.html">2종 자동 시동 전 준비·시동·출발·종료 순서</a></p>'
            links += f'<p><a href="lane-changes.html#course-{lower}">{course} 거리뷰 장면과 차로 준비 포인트</a> · 거리뷰와 교육영상의 시간은 별도로 표시했습니다.</p>'
            if course in "BCD":
                label = "시작 진출 순서와 주의사항" if course == "C" else "경험 기반 주의사항과 대응"
                provenance = "2026.12.01 제공된 사용자 제안" if course == "C" else "2026.11.29 제공된 사용자 경험"
                links += f'<p><a href="practice-notes.html#case-{lower}">{course} {label}</a> · {provenance}을 별도로 정리했습니다.</p>'
            if course == "C":
                links += '<p><a href="practice-notes.html#case-c-uturn">유턴 중 중앙선 침범 피드백과 주의사항</a> · 2026.12.01 제공된 사용자 피드백을 별도로 정리했습니다.</p>'
            if course in "CD":
                links += f'<p><a href="{lower}-edit-records.html">{course} 편집 검증 기록</a> · <a href="{lower}-roadview-events.html">{course} 촬영 이벤트</a></p>'
            if course == "D":
                links += '<p>D 첫 고창마을 좌회전 출구 이후는 B 편집본 01:44부터의 공통 구간을 재사용합니다. B와 D를 독립적인 두 번의 현장 확인으로 집계하지 않습니다.</p>'
            body += self.section("related-evidence", "경로와 편집 근거 함께 보기", links)
            self.write(f"roadview-{lower}.html", f"{course} 코스 로드뷰와 관찰 포인트", "과거 거리뷰 편집본을 재생하고 생략·재사용 범위를 함께 읽습니다.", body, [("roadview-reference", "로드뷰 재생"), ("read-roadview", "관찰할 포인트"), ("related-evidence", "함께 볼 근거")], [(video, f"{course} 로드뷰 저장 (MP4)")], "로드뷰", "roadview")

    def build_source_index(self):
        policy = '<ul><li>원자료는 2026.11.19 분석했습니다. 코스도 시행 표기와 도로 촬영월은 서로 다른 기준입니다.</li><li>현재 차로·신호·속도·유턴 조건·정차 위치는 확정하지 않았습니다.</li><li>공개용 A·B·D 미리보기와 PDF 사진은 브라우저 영역을 정리했습니다. A·B 웹 영상은 전체 재생 길이를 유지하면서 브라우저 영역만 정리했습니다.</li><li>C·D 웹 영상은 이미 도로 화면만 포함하여 변경하지 않았습니다.</li></ul>'
        body = self.section("source-basis", "자료를 읽는 기준", policy)
        toc = [("source-basis", "자료를 읽는 기준")]
        groups = {"분석·코스도": [], "사진·대표 프레임": [], "촬영·편집 기록": []}
        for item in self.source_index["files"]:
            asset = "assets/" + item["copy"]
            group = "사진·대표 프레임" if item["copy"].startswith("images/") else "촬영·편집 기록" if item["copy"].endswith((".json", ".txt")) else "분석·코스도"
            target = self.asset_link(asset)
            original_name = posixpath.basename(item["original"])
            title = SPECS.get(posixpath.basename(asset), ("", original_name))[1]
            if asset.endswith("seobu-A-D-photo-guide.pdf"):
                title = "사진 포함 전체 가이드 · 13쪽 PDF의 웹 본문"
            if asset.endswith("original-course-map.jpg"):
                title = "A–D 원본 코스도 전체"
            if item["copy"].startswith("images/"):
                title = original_name
            groups[group].append(f'<tr><th scope="row"><a href="{escape(target)}">{escape(title)}</a></th><td>{escape(original_name)}</td><td>{item["bytes"]:,} bytes</td></tr>')
        for n, (title, rows) in enumerate(groups.items(), 1):
            anchor = f"source-group-{n}"
            body += self.section(anchor, title, '<p>자료명을 누르면 관련 내용을 HTML 상세페이지에서 볼 수 있습니다. 이전 작업의 파일명은 출처 대조용입니다.</p><div class="reference-table-scroll"><table class="record-table"><thead><tr><th>HTML에서 읽기</th><th>이전 작업 파일명</th><th>공개본 파일 크기</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')
            toc.append((anchor, title))
        body += self.section("public-media", "공개본의 화면 정리 내역", self.value(self.source_index.get("public_media_revision", {})))
        toc.append(("public-media", "공개본 정리 내역"))
        self.write("sources.html", "자료 출처와 편집 기록", "문서·코스도·사진·촬영 기록이 어떤 자료에서 왔는지 확인합니다.", body, toc, [("assets/source/source-index.json", "자료 대응표 원본 저장 (JSON)")], "출처 목록", "records")

    def build_records(self):
        for name, (slug, title, description, group) in SPECS.items():
            if not name.endswith(".json") or name == "source-index.json":
                continue
            asset = "assets/source/" + name
            data = json.loads((self.dist / asset).read_text(encoding="utf-8"))
            body = ""
            toc = []
            if name == "route-plan.json":
                body += '<aside class="reference-note"><strong>초기 촬영 계획 · 현재 경로 확정용 아님</strong><p>이 문서는 2026.11.19 거리뷰 촬영 전에 작성한 계획입니다. 후속 영상·거리뷰 대조에서 보완된 지명과 구간이 있습니다. 경로 학습은 <a href="guide.html">통합 상세 가이드</a>와 <a href="../index.html">A</a>·<a href="../b.html">B</a>·<a href="../c.html">C</a>·<a href="../d.html">D 코스</a> 페이지를 먼저 확인합니다. 여기의 계획 상태를 현재 도로 확인 완료로 읽지 않습니다.</p></aside>'
            if name == "comment-manifest.json":
                body += '<aside class="reference-note"><strong>일반 이용자 제보와 공식 확인은 구분합니다.</strong><p>댓글 조회 수·좋아요·답글은 현재 도로 변경의 공식 확인을 의미하지 않습니다. 상세 제보는 <a href="comment-review.html">댓글 검토 본문</a>에서 읽을 수 있습니다.</p></aside>'
            if "edit-verification" in name:
                body += '<aside class="reference-note"><strong>정지화면 검증과 경로 무누락 검증은 다릅니다.</strong><p>2초 초과 정지화면이 없다는 결과로 생략된 회전이나 전체 경로의 연속성이 확인되는 것은 아닙니다.</p></aside>'
            if name == "capture-index.json":
                body += '<aside class="reference-note"><strong>제외된 장면도 포함한 촬영 기록입니다.</strong><p>오진입·위치 복구·로딩 전 화면은 편집본에서 제외한 이유와 함께 기록했습니다. 촬영 목록의 순서를 정상 시험 경로로 외우지 않습니다.</p></aside>'
            if isinstance(data, dict):
                for n, (key, value) in enumerate(data.items(), 1):
                    anchor = f"record-{n}"
                    title_part = field_label(key)
                    body += self.section(anchor, title_part, self.value(value, key))
                    toc.append((anchor, title_part))
            else:
                body += self.section("record-events", "원본 시점별 기록", '<p>표시 시각은 편집 후 재생 시각과 다를 수 있는 원본 녹화 시점입니다.</p>' + self.value(data, "captures"))
                toc.append(("record-events", "원본 시점별 기록"))
            self.write(slug, title, description, body, toc, [(asset, "기록 원본 저장 (JSON)")], "촬영·검증 기록", group)

    def build_official_archive(self):
        asset = "assets/source/official-road-page-2026-11-19.html.txt"
        parser = ArchiveText()
        parser.feed((self.dist / asset).read_text(encoding="utf-8"))
        links = "".join(f'<li><a href="https://www.youtube.com/watch?v={VIDEO_IDS[c]}" target="_blank" rel="noopener">{c} 코스 교육영상 · 2020 11 09 제목</a></li>' for c in "ABCD")
        body = self.section("archive-basis", "보관 당시 확인한 내용", '<p>2026.11.19 보관한 학원 도로주행 안내 페이지에는 아래 A–D 네 영상이 연결되어 있습니다. 보관된 페이지를 현재 현장 차로·공사·신호 변경의 확인으로 사용하지 않습니다.</p><ul>' + links + '</ul><p><a href="http://xn--4k0b59h03gyoc8xgt3jwfy2d53aa177iqox3he.kr/exam/s04.html" target="_blank" rel="noopener">학원 안내 페이지에서 확인</a></p>')
        paragraphs = "".join(f"<p>{escape(line)}</p>" for line in parser.lines)
        body += self.section("archive-text", "보관 원문에서 읽는 텍스트", '<p>보관 페이지의 표시 텍스트입니다. 스크립트·스타일·외부 추적 코드는 실행하지 않으며, 원문의 메뉴·연락처 등도 포함될 수 있습니다.</p><details class="reference-record"><summary>보관 원문 텍스트 펼치기</summary><div class="record-value">' + paragraphs + '</div></details>')
        self.write("official-archive.html", "학원 안내 페이지 보관 기록", "2026.11.19 보관한 안내 페이지의 영상 연결과 표시 텍스트를 살펴봅니다.", body, [("archive-basis", "보관 당시 확인"), ("archive-text", "보관 원문 텍스트")], [(asset, "보관 원문 저장 (텍스트)")], "보관 자료", "records")

    def build_library(self):
        groups = [("guide", "먼저 읽을 가이드와 코스도"), ("analysis", "영상 대조와 변경 제보"), ("course", "코스별 시간별 영상 분석"), ("roadview", "로드뷰와 관찰 포인트"), ("records", "출처·촬영·편집 기록")]
        body = '<div class="reference-stats"><div class="reference-stat"><strong>4개 코스</strong><span>출발과 종료가 연결되는 A–D</span></div><div class="reference-stat"><strong>전체 본문</strong><span>파일을 열지 않고 HTML로 읽기</span></div><div class="reference-stat"><strong>원본 보관</strong><span>필요할 때만 페이지 하단에서 저장</span></div></div>'
        toc = []
        for group, title in groups:
            cards = "".join(f'<a class="reference-card" href="{escape(page["path"].removeprefix("materials/"))}"><strong>{escape(page["title"])}</strong><span>{escape(page["description"])}</span><small>HTML 상세 보기</small></a>' for page in self.pages if page["group"] == group)
            body += self.section(group, title, '<div class="reference-grid">' + cards + '</div>')
            toc.append((group, title))
        self.write("index.html", "읽으면서 확인하는 자료 모음", "분석 문서·코스도·영상·촬영 기록을 파일 다운로드 없이 상세페이지에서 읽어보세요.", body, toc, [], "자료 모음", "library")

    def build(self, additional_pages: list[dict] | None = None) -> list[dict]:
        self.build_markdown_pages()
        self.build_maps()
        self.build_roadviews()
        self.build_source_index()
        self.build_records()
        self.build_official_archive()
        self.pages.extend(additional_pages or [])
        self.build_library()
        return self.pages


def build_reference_pages(dist: Path, origin: str, content: dict, routes: dict, additional_pages: list[dict] | None = None) -> list[dict]:
    """Build all reference readers and return their paths/titles for validation."""
    return ReferenceBuilder(dist, origin, content, routes).build(additional_pages)
