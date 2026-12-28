"""Per-document fence-safe Markdown parser for R3.4.

Key guarantees:
  1. Parses each source document completely independently — never flattens raw files
     together before structural parsing.
  2. Explicitly closes any unclosed fenced code block at EOF without mutating the
     original text or guessing missing code/outputs, recording `unclosed_code_fence=True`
     and marking the truncated code block explicitly.
  3. Produces a prose-only view with IDENTICAL line numbering (code block lines masked
     with empty lines) so downstream extractors keep exact 1-based line numbers while
     NEVER promoting code example literals into normative rules.
  4. Preserves explicit cross-document anchor references `[label](#anchor)` and heading
     anchors.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import List, Tuple

from .schema import DocumentParseReport, SourceDocInput

RE_FENCE_OPEN = re.compile(r"^( {0,3})(`{3,}|~{3,})([^\n]*)$")
RE_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
RE_INLINE_ANCHOR_DECL = re.compile(r"\(#([A-Za-z0-9_.\-]+)\)")
RE_MD_ANCHOR_LINK = re.compile(r"\[([^\]]+)\]\(#([A-Za-z0-9_.\-]+)\)")


@dataclass(frozen=True)
class CodeBlockSpan:
    doc_id: str
    start_line: int
    end_line: int
    language: str
    content: str
    truncated: bool


@dataclass(frozen=True)
class ParsedMarkdownDoc:
    doc: SourceDocInput
    report: DocumentParseReport
    prose_text_preserving_lines: str
    code_blocks: Tuple[CodeBlockSpan, ...]


def _slugify_heading(title: str) -> str:
    s = re.sub(r"[`*_~]", "", title).strip().lower()
    s = re.sub(r"[^a-z0-9\s\-]", "", s)
    s = re.sub(r"\s+", "-", s).strip("-")
    return s


def parse_markdown_document(doc: SourceDocInput) -> ParsedMarkdownDoc:
    """Parse one document independently with explicit EOF fence closure."""
    text = doc.text.replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = text.splitlines()

    prose_lines: List[str] = []
    code_blocks: List[CodeBlockSpan] = []
    fence_lines: List[int] = []
    cross_refs: List[str] = []
    heading_anchors: List[str] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    fence_start_ln = 0
    fence_buf: List[str] = []

    for idx, line in enumerate(raw_lines, 1):
        if not in_fence:
            m_open = RE_FENCE_OPEN.match(line)
            if m_open:
                marker = m_open.group(2)
                info = m_open.group(3).strip()
                # CommonMark: backtick info strings cannot contain backticks
                if marker[0] == "`" and "`" in info:
                    prose_lines.append(line)
                    continue
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_lang = info.split()[0] if info else ""
                fence_start_ln = idx
                fence_buf = []
                fence_lines.append(idx)
                prose_lines.append("")  # preserve 1-based line numbers!
                continue

            prose_lines.append(line)

            m_h = RE_HEADING.match(line)
            if m_h:
                slug = _slugify_heading(m_h.group(2))
                if slug and slug not in heading_anchors:
                    heading_anchors.append(slug)

            # Collect inline anchor declarations like *class *Tag(#Tag) or name(#Tag.name)
            for m_decl in RE_INLINE_ANCHOR_DECL.finditer(line):
                # Exclude markdown link targets `[...](#anchor)` which are references, not declarations
                start = m_decl.start()
                if start > 0 and line[start - 1] == "]":
                    continue
                anc = m_decl.group(1)
                if anc not in heading_anchors:
                    heading_anchors.append(anc)

            # Collect explicit anchor links `[label](#anchor)`
            for m_ref in RE_MD_ANCHOR_LINK.finditer(line):
                ref = f"#{m_ref.group(2)}"
                if ref not in cross_refs:
                    cross_refs.append(ref)
        else:
            # Check closing fence: up to 3 leading spaces, same char, >= fence_len, only trailing spaces
            m_close = re.fullmatch(rf" {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*", line)
            prose_lines.append("")  # preserve 1-based line numbers!
            if m_close:
                fence_lines.append(idx)
                code_blocks.append(
                    CodeBlockSpan(
                        doc_id=doc.doc_id,
                        start_line=fence_start_ln,
                        end_line=idx,
                        language=fence_lang,
                        content="\n".join(fence_buf),
                        truncated=False,
                    )
                )
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                fence_buf = []
            else:
                fence_buf.append(line)

    unclosed_eof = False
    if in_fence:
        # Explicitly terminate parser state at EOF without mutating original or guessing missing code
        unclosed_eof = True
        code_blocks.append(
            CodeBlockSpan(
                doc_id=doc.doc_id,
                start_line=fence_start_ln,
                end_line=len(raw_lines),
                language=fence_lang,
                content="\n".join(fence_buf),
                truncated=True,
            )
        )

    report = DocumentParseReport(
        doc_id=doc.doc_id,
        filename=doc.filename,
        sha256=doc.sha256,
        line_count=len(raw_lines),
        unclosed_code_fence=unclosed_eof,
        fence_lines=tuple(fence_lines),
        cross_doc_refs=tuple(cross_refs),
        heading_anchors=tuple(heading_anchors),
    )

    return ParsedMarkdownDoc(
        doc=doc,
        report=report,
        prose_text_preserving_lines="\n".join(prose_lines) + ("\n" if text.endswith("\n") else ""),
        code_blocks=tuple(code_blocks),
    )
