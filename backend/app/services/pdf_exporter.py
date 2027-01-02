"""Pure-Python watermarked PDF 1.4 exporter for Sekhi FSSAI Decision Packs.

Zero external binary/network dependencies — generates valid multi-page A4 PDFs
verifiable with pypdf and viewable in every PDF reader. Uses Helvetica/WinAnsi
encoding with safe symbol transliteration (e.g., INR symbol -> Rs.).
"""
import textwrap
from typing import Any, Dict, List, Optional, Tuple

PAGE_W = 595.0  # A4 portrait width (pt)
PAGE_H = 842.0  # A4 portrait height (pt)
MARGIN = 38.0
CONTENT_W = PAGE_W - 2 * MARGIN

NAVY = (0.10, 0.14, 0.20)
NAVY_BTN = (0.12, 0.18, 0.30)
YELLOW = (1.00, 0.90, 0.00)
RED_TEXT = (0.60, 0.11, 0.11)
RED_BG = (0.996, 0.949, 0.949)
RED_BORDER = (0.996, 0.792, 0.792)
GREEN_TEXT = (0.09, 0.40, 0.20)
GREEN_BG = (0.86, 0.99, 0.91)
AMBER_TEXT = (0.57, 0.25, 0.05)
AMBER_BG = (0.996, 0.953, 0.780)
AMBER_BORDER = (0.96, 0.62, 0.04)
GREY_TEXT = (0.28, 0.33, 0.41)
GREY_BG = (0.89, 0.91, 0.94)
SURFACE = (0.97, 0.98, 0.99)
BORDER = (0.80, 0.84, 0.88)
TEXT = (0.07, 0.09, 0.15)
MUTED = (0.39, 0.45, 0.55)
WHITE = (1.0, 1.0, 1.0)


def _pdf_safe(text: Any) -> str:
    """Transliterate Unicode symbols unsupported by standard Helvetica WinAnsi."""
    s = str(text if text is not None else "")
    replacements = {
        "₹": "Rs. ",
        "≤": "<=",
        "≥": ">=",
        "→": "->",
        "—": "--",
        "–": "-",
        "·": " | ",
        "•": "-",
        "×": "x",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "\u00a0": " ",
        "✔": "[OK]",
        "✘": "[X]",
        "✓": "[OK]",
        "●": "*",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    # Strip any remaining non-latin-1 characters gracefully so WinAnsi never errors
    return s.encode("latin-1", errors="replace").decode("latin-1")


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _rg(color: Tuple[float, float, float]) -> str:
    return f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f}"


def _status_colors(status: str) -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]:
    st = (status or "").upper()
    if st in ("APPLICABLE", "PRESENT", "CONFIRMED", "MATCHED"):
        return GREEN_BG, GREEN_TEXT
    if st in ("CONDITIONAL", "PENDING", "AMBIGUOUS"):
        return AMBER_BG, AMBER_TEXT
    if st in ("UNRESOLVED", "MISSING", "CONFLICT", "RE_UPLOAD"):
        return RED_BG, RED_TEXT
    return GREY_BG, GREY_TEXT


class _PageBuilder:
    def __init__(self, doc_title: str, watermark_diagonal: bool = False) -> None:
        self.doc_title = _pdf_safe(doc_title)
        self.watermark_diagonal = watermark_diagonal
        self.pages: List[List[str]] = []
        self.cmds: List[str] = []
        self.y = PAGE_H - MARGIN
        self._start_page()

    def _start_page(self) -> None:
        self.cmds = []
        # Diagonal watermark behind content on draft pages
        if self.watermark_diagonal:
            self.cmds.append("q")
            self.cmds.append("0.97 0.90 0.90 rg")
            # Rotate ~32 deg around center
            self.cmds.append("BT /F2 26 Tf 0.848 0.530 -0.530 0.848 92 250 Tm (DRAFT ONLY - NOT SUBMITTED TO FoSCoS) Tj ET")
            self.cmds.append("BT /F2 18 Tf 0.848 0.530 -0.530 0.848 130 500 Tm (NOT A GOVERNMENT APPROVAL OR CERTIFICATE) Tj ET")
            self.cmds.append("Q")

        # Top Navy header bar
        self.rect(0, PAGE_H - 54, PAGE_W, 54, fill=NAVY)
        self.rect(0, PAGE_H - 57, PAGE_W, 3, fill=YELLOW)
        self.text(MARGIN, PAGE_H - 26, "Sekhi  |  FSSAI Voice-First Navigator", size=14, bold=True, color=WHITE)
        self.text(MARGIN, PAGE_H - 42, self.doc_title, size=9, bold=False, color=(0.82, 0.87, 0.93))
        self.text(PAGE_W - MARGIN - 115, PAGE_H - 34, "Rule v2026.04.1", size=9, bold=True, color=YELLOW)

        # Permanent RED draft banner at top of EVERY page
        self.rect(MARGIN, PAGE_H - 86, CONTENT_W, 20, fill=RED_BG, stroke=RED_BORDER, lw=1.0)
        self.text(
            MARGIN + 62,
            PAGE_H - 79,
            "DRAFT ONLY -- NOT SUBMITTED TO FoSCoS PORTAL -- NOT AN APPROVAL",
            size=9,
            bold=True,
            color=RED_TEXT,
        )

        # Permanent footer
        self.line(MARGIN, 34, PAGE_W - MARGIN, 34, color=BORDER, lw=0.6)
        self.text(
            MARGIN,
            21,
            "DRAFT ONLY - Never collects bank details, Aadhaar OTP, or passwords | Source: FSSAI Order 13 Mar 2026 (eff. 1 Apr 2026)",
            size=7,
            bold=False,
            color=MUTED,
        )
        page_num = len(self.pages) + 1
        self.text(PAGE_W - MARGIN - 36, 21, f"Page {page_num}", size=7, bold=True, color=NAVY)

        self.y = PAGE_H - 104

    def finalize_page(self) -> None:
        if self.cmds:
            self.pages.append(self.cmds)
            self.cmds = []

    def ensure_space(self, needed: float) -> None:
        if self.y - needed < 48:
            self.finalize_page()
            self._start_page()

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: Optional[Tuple[float, float, float]] = None,
        stroke: Optional[Tuple[float, float, float]] = None,
        lw: float = 0.75,
    ) -> None:
        self.cmds.append("q")
        if fill:
            self.cmds.append(f"{_rg(fill)} rg")
        if stroke:
            self.cmds.append(f"{_rg(stroke)} RG {lw:.2f} w")
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        self.cmds.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re {op}")
        self.cmds.append("Q")

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: Tuple[float, float, float] = BORDER,
        lw: float = 0.75,
    ) -> None:
        self.cmds.append(f"q {_rg(color)} RG {lw:.2f} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S Q")

    def text(
        self,
        x: float,
        y: float,
        content: Any,
        size: float = 9.5,
        bold: bool = False,
        color: Tuple[float, float, float] = TEXT,
    ) -> None:
        font = "/F2" if bold else "/F1"
        safe = _esc(_pdf_safe(content))
        self.cmds.append(f"q {_rg(color)} rg BT {font} {size:.1f} Tf {x:.2f} {y:.2f} Td ({safe}) Tj ET Q")

    def section_heading(self, title: str) -> None:
        self.ensure_space(34)
        self.y -= 8
        self.rect(MARGIN, self.y - 16, CONTENT_W, 20, fill=SURFACE, stroke=BORDER, lw=0.7)
        self.rect(MARGIN, self.y - 16, 4, 20, fill=NAVY_BTN)
        self.text(MARGIN + 11, self.y - 10, title.upper(), size=9, bold=True, color=NAVY)
        self.y -= 26

    def wrapped_lines(self, content: Any, width_chars: int) -> List[str]:
        safe = _pdf_safe(content)
        out: List[str] = []
        for para in safe.split("\n"):
            wrapped = textwrap.wrap(para, width=max(12, width_chars)) or [""]
            out.extend(wrapped)
        return out

    def key_value_row(self, key: str, value: str, sublabel: str = "") -> None:
        val_lines = self.wrapped_lines(value, 56)
        sub_lines = self.wrapped_lines(sublabel, 58) if sublabel else []
        row_h = max(20, 12 * (len(val_lines) + len(sub_lines)) + 8)
        self.ensure_space(row_h + 4)
        y_top = self.y
        self.rect(MARGIN, y_top - row_h, CONTENT_W, row_h, fill=WHITE, stroke=BORDER, lw=0.5)
        self.text(MARGIN + 9, y_top - 13, key, size=8.5, bold=True, color=GREY_TEXT)
        vy = y_top - 13
        for ln in val_lines:
            self.text(MARGIN + 180, vy, ln, size=9, bold=True, color=TEXT)
            vy -= 12
        for sl in sub_lines:
            self.text(MARGIN + 180, vy, sl, size=7.8, bold=False, color=RED_TEXT if "unverified" in sl.lower() else MUTED)
            vy -= 11
        self.y -= row_h

    def badge_row(self, title: str, status: str, evidence: str) -> None:
        title_lines = self.wrapped_lines(title, 30)
        ev_lines = self.wrapped_lines(evidence, 45)
        row_h = max(26, 12 * max(len(title_lines), len(ev_lines)) + 10)
        self.ensure_space(row_h + 4)
        y_top = self.y
        self.rect(MARGIN, y_top - row_h, CONTENT_W, row_h, fill=WHITE, stroke=BORDER, lw=0.5)
        ty = y_top - 13
        for tl in title_lines:
            self.text(MARGIN + 8, ty, tl, size=8.5, bold=True, color=NAVY)
            ty -= 11.5
        # Status pill
        bg, fg = _status_colors(status)
        pill_w = 80
        pill_h = 15
        self.rect(MARGIN + 178, y_top - 18, pill_w, pill_h, fill=bg, stroke=fg, lw=0.4)
        st_label = _pdf_safe(status).upper()[:13]
        self.text(MARGIN + 184, y_top - 14, st_label, size=7.5, bold=True, color=fg)
        ey = y_top - 13
        for el in ev_lines:
            self.text(MARGIN + 268, ey, el, size=8.2, bold=False, color=TEXT)
            ey -= 11.5
        self.y -= row_h

    def callout(
        self,
        title: str,
        body_lines: List[Tuple[str, str]],
        bg: Tuple[float, float, float] = AMBER_BG,
        border: Tuple[float, float, float] = AMBER_BORDER,
        title_color: Tuple[float, float, float] = AMBER_TEXT,
    ) -> None:
        expanded: List[Tuple[str, bool]] = []
        for label, val in body_lines:
            wrapped = self.wrapped_lines(f"{label}: {val}" if label else val, 88)
            for idx, ln in enumerate(wrapped):
                expanded.append((ln, idx == 0 and bool(label)))
        box_h = 26 + len(expanded) * 12.5
        self.ensure_space(box_h + 8)
        y_top = self.y
        self.rect(MARGIN, y_top - box_h, CONTENT_W, box_h, fill=bg, stroke=border, lw=1.1)
        self.text(MARGIN + 12, y_top - 15, title, size=9.2, bold=True, color=title_color)
        cy = y_top - 30
        for ln, _ in expanded:
            self.text(MARGIN + 12, cy, ln, size=8.4, bold=False, color=TEXT)
            cy -= 12.5
        self.y -= box_h + 8

    def build_pdf_bytes(self) -> bytes:
        self.finalize_page()
        # Object IDs: 1=Catalog, 2=Pages, 3=Font F1 (Helvetica), 4=Font F2 (Helvetica-Bold)
        objects: List[bytes] = []
        page_ids: List[int] = []
        next_id = 5

        page_obj_pairs = []
        for stream_cmds in self.pages:
            stream_data = "\n".join(stream_cmds).encode("latin-1", errors="replace")
            content_id = next_id
            page_id = next_id + 1
            next_id += 2
            page_ids.append(page_id)
            page_obj_pairs.append((content_id, page_id, stream_data))

        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects.append(f"<< /Type /Pages /Count {len(page_ids)} /Kids [ {kids} ] >>".encode("ascii"))
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

        for content_id, page_id, stream_data in page_obj_pairs:
            content_obj = (
                f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
                + stream_data
                + b"\nendstream"
            )
            page_obj = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W:.0f} {PAGE_H:.0f}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
            objects.append(content_obj)
            objects.append(page_obj)

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )
        return bytes(out)


def _render_decision_pack(pb: _PageBuilder, evaluation: Dict[str, Any], explanation: Optional[Dict[str, Any]]) -> None:
    pb.callout(
        f"VERDICT: {evaluation.get('pathway')}  ({evaluation.get('fee_inr')})",
        [
            ("Form Tier", str(evaluation.get("form_type", ""))),
            ("Summary", str((explanation or {}).get("summary") or evaluation.get("hinglish_summary", ""))),
            ("Official Source", str(evaluation.get("source", ""))),
            ("Effective Date", str(evaluation.get("effective_date", "2026-04-01"))),
        ],
        bg=GREEN_BG if evaluation.get("pathway") == "Registration (Form A)" else SURFACE,
        border=GREEN_TEXT if evaluation.get("pathway") == "Registration (Form A)" else BORDER,
        title_color=NAVY,
    )

    if evaluation.get("refusal_message"):
        pb.callout(
            "MANDATORY REFUSAL (REQUIREMENT NOT MET)",
            [("Reason", str(evaluation["refusal_message"]))],
            bg=RED_BG,
            border=RED_TEXT,
            title_color=RED_TEXT,
        )

    if evaluation.get("diffs"):
        pb.callout(
            "FACT CHANGE AUDIT (OLD -> NEW)",
            [("Changes", " | ".join(evaluation["diffs"]))],
            bg=SURFACE,
            border=NAVY_BTN,
            title_color=NAVY,
        )

    pb.section_heading("Auditable 4-Status Decision Pack")
    for row in evaluation.get("decision_pack", []):
        pb.badge_row(row.get("item", ""), row.get("status", ""), row.get("evidence", ""))

    pb.section_heading(f"Document Checklist ({evaluation.get('form_type', '')})")
    for doc in evaluation.get("checklist", []):
        pb.badge_row(doc.get("label", ""), doc.get("status", ""), f"Doc ID: {doc.get('id', '')}")


def _render_mock_draft(pb: _PageBuilder, evaluation: Dict[str, Any]) -> None:
    draft = evaluation.get("mock_draft", {})
    fields = draft.get("fields", {})
    addr_label = draft.get("premises_address_label", "(User-stated - unverified pending Address Proof OCR)")

    pb.section_heading(f"Watermarked Mock Draft -- {draft.get('form', 'ON HOLD')}")
    pb.callout(
        f"DRAFT STATUS: {draft.get('status', 'ON HOLD')}",
        [("Watermark", draft.get("watermark", "DRAFT ONLY - NOT SUBMITTED TO FoSCoS PORTAL"))],
        bg=RED_BG,
        border=RED_TEXT,
        title_color=RED_TEXT,
    )
    pb.key_value_row("Business / Trade Name", str(fields.get("business_name", "")))
    pb.key_value_row("Applicant Name & Role", str(fields.get("applicant_name", "")))
    pb.key_value_row("Kind of Business (KoB)", str(fields.get("kind_of_business", "")))
    pb.key_value_row("Food Category", str(fields.get("food_category", "Savouries & Namkeen (Ready-to-eat)")))
    pb.key_value_row("Annual Turnover", str(fields.get("annual_turnover", "")))
    pb.key_value_row("Daily Production Output", str(fields.get("daily_capacity", "")))
    pb.key_value_row("Premises Address", str(fields.get("premises_address", "")), sublabel=addr_label)
    pb.key_value_row("Applicable Govt Fee Tier", str(fields.get("govt_fee_tier", "")))
    pb.key_value_row("Attachments & Status", str(fields.get("attachments_summary", "")))


def _render_escalation_note(pb: _PageBuilder, evaluation: Dict[str, Any]) -> None:
    esc = evaluation.get("escalation_note")
    pb.section_heading("Structured Escalation Note -- UP FSDA / FoSCoS Helpdesk")
    if not esc:
        pb.callout(
            "NO ESCALATION TRIGGERED",
            [("Status", "Current facts do not trigger an automatic regulatory hold. You may still request manual review with your District Designated Officer.")],
            bg=GREEN_BG,
            border=GREEN_TEXT,
            title_color=GREEN_TEXT,
        )
        return

    pb.callout(
        "ESCALATION REQUIRED -- MOCK DRAFT ON HOLD",
        [
            ("Authority Addressed", str(esc.get("to", ""))),
            ("Verified Business Facts", str(esc.get("known_facts", ""))),
            ("Triggering Issue", str(esc.get("issue", ""))),
            ("Evidence Gap", str(esc.get("evidence_gap", ""))),
            ("Official Rule Citation", str(esc.get("rule_citation", evaluation.get("source", "")))),
            ("Clause IDs", ", ".join(esc.get("clause_ids", []))),
            ("Open Question", str(esc.get("open_question", ""))),
            ("Action Until Answered", str(esc.get("action_until_answered", "Mock draft remains ON HOLD."))),
        ],
        bg=AMBER_BG,
        border=AMBER_BORDER,
        title_color=AMBER_TEXT,
    )


def generate_fssai_pdf(
    evaluation: Dict[str, Any],
    export_type: str = "full_pack",
    explanation: Optional[Dict[str, Any]] = None,
) -> tuple[bytes, str]:
    """Generate a watermarked PDF for full_pack, decision_pack, mock_draft, or escalation_note."""
    et = export_type.lower().strip()
    if et == "decision_pack":
        pb = _PageBuilder("Auditable 4-Status Decision Pack & Checklist", watermark_diagonal=False)
        _render_decision_pack(pb, evaluation, explanation)
        return pb.build_pdf_bytes(), "sekhi-fssai-decision-pack.pdf"
    if et == "mock_draft":
        pb = _PageBuilder("Watermarked Mock Form A / Form B Draft (NOT SUBMITTED)", watermark_diagonal=True)
        _render_mock_draft(pb, evaluation)
        return pb.build_pdf_bytes(), "sekhi-fssai-mock-draft.pdf"
    if et == "escalation_note":
        pb = _PageBuilder("UP FSDA / FoSCoS Helpdesk Escalation Note", watermark_diagonal=False)
        _render_escalation_note(pb, evaluation)
        return pb.build_pdf_bytes(), "sekhi-up-fsda-escalation-note.pdf"

    # Default: full_pack (all 3 combined cleanly)
    pb = _PageBuilder("Decision Pack, Watermarked Mock Draft & UP FSDA Escalation Note", watermark_diagonal=True)
    _render_decision_pack(pb, evaluation, explanation)
    pb.ensure_space(260)
    _render_mock_draft(pb, evaluation)
    pb.ensure_space(180)
    _render_escalation_note(pb, evaluation)
    return pb.build_pdf_bytes(), "sekhi-fssai-full-decision-pack.pdf"
