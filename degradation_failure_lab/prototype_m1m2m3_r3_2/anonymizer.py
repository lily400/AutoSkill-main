"""Anonymous Excerpt Generator for Extractor C (Gemini-Assisted Dev Exploration).

Produces strictly anonymized excerpts containing ONLY:
  - excerpt_id ('ANON-...')
  - text_sha256
  - split ('DEV_SEEN' | 'ISOLATED_HISTORICAL_POST_FREEZE')
  - raw_excerpt (raw text only — ZERO task IDs, ZERO filenames, ZERO queries, ZERO answers!)

Also provides a candidate-passage slicer for long documents using purely lexical relation cues
(never leaking task identity or line numbers to the anonymous view).
"""
from __future__ import annotations

from hashlib import sha256
import json
import pathlib
import re
from typing import Any, Dict, List

RE_PASSAGE_CUE = re.compile(
    r"\b(?:supersede[sd]?|override[ns]?|overridden|replace[sd]?|takes?\s+precedence\s+over|"
    r"outdated|early\s+draft|earlier\s+draft|prior\s+note|disregard|do\s+not\s+treat\s+as\s+final|"
    r"exception|invalidat(?:es?|ed)|revok(?:es?|ed))\b",
    re.I,
)
RE_SCOPE_HDR = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_ART_HDR = re.compile(r"^Artifact\s+([A-Za-z]*\d+[A-Za-z]?)\s*[:—–-]\s*(.+)$", re.I)


def extract_anonymous_candidate_windows(raw_text: str, radius: int = 8) -> List[Dict[str, str]]:
    """Slice a long document into anonymous local context windows around any potential relation cue.

    Preserves only enclosing Question/Artifact header + local raw text lines (no line numbers, no filenames).
    """
    lines = raw_text.splitlines()
    cur_q = "GLOBAL"
    cur_art = ""
    scope_at = []
    art_at = []
    for l in lines:
        s = l.strip()
        mq = RE_SCOPE_HDR.match(s)
        if mq:
            cur_q = f"## Question {mq.group(1)}"
            cur_art = ""
        elif RE_ART_HDR.match(s):
            cur_art = s
        scope_at.append(cur_q)
        art_at.append(cur_art)

    hit_indices = [i for i, l in enumerate(lines) if RE_PASSAGE_CUE.search(l)]
    if not hit_indices:
        return []

    # Merge overlapping windows within the same scope
    windows: List[List[int]] = []
    for idx in hit_indices:
        lo = max(0, idx - radius)
        hi = min(len(lines) - 1, idx + radius)
        if windows and lo <= windows[-1][1] + 2 and scope_at[idx] == scope_at[windows[-1][0]]:
            windows[-1][1] = max(windows[-1][1], hi)
        else:
            windows.append([lo, hi])

    out: List[Dict[str, str]] = []
    for lo, hi in windows:
        hdr_parts = []
        if scope_at[lo] != "GLOBAL":
            hdr_parts.append(scope_at[lo])
        if art_at[lo] and art_at[lo] not in "\n".join(lines[lo: hi + 1]):
            hdr_parts.append(art_at[lo])
        body = "\n".join(lines[lo: hi + 1]).strip()
        excerpt = ("\n".join(hdr_parts) + "\n" + body).strip() if hdr_parts else body
        out.append({
            "window_sha256": sha256(excerpt.encode("utf-8")).hexdigest()[:16],
            "excerpt_text": excerpt,
        })
    return out


def write_anonymous_pack(records: List[Dict[str, Any]], out_jsonl: pathlib.Path) -> None:
    """Write strictly anonymized JSONL (deterministic hash order, NO task_id / filename / query / answer)."""
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    # Sort strictly by content hash so order leaks nothing about task ordering!
    ordered = sorted(records, key=lambda r: (r["split"], r["text_sha256"]))
    lines = []
    for idx, rec in enumerate(ordered, 1):
        clean = {
            "excerpt_id": f"ANON-{rec['split'][:3]}-{idx:03d}",
            "split": rec["split"],
            "text_sha256": rec["text_sha256"],
            "windows": rec["windows"],
        }
        lines.append(json.dumps(clean, ensure_ascii=False))
    out_jsonl.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
