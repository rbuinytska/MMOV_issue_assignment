"""Build formatted Word (.docx) and PDF deliverables from docs/clanok_v8_SK.md.

Generates an EUBA FHI A4 academic paper with:
- formal Slovak title page (no page number on page 1; centered PAGE field from page 2),
- Times New Roman 12 pt justified body text with 1.5 line spacing,
- native Word OMML display equations compiled via pandoc,
- booktabs-style academic tables with proportional column widths and non-splitting rows,
- embedded high-resolution figures linked to their captions,
- hanging-indent bibliography entries.

Usage:
    python tools/build_docx_v8.py
"""
from copy import deepcopy
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "docs" / "clanok_v8_SK.md"
DOCX_PATH = ROOT / "docs" / "clanok_v8_SK.docx"
PDF_PATH = ROOT / "docs" / "clanok_v8_SK.pdf"

BODY_FONT = "Times New Roman"
CODE_FONT = "Courier New"
COLOR_TEXT = RGBColor(0x11, 0x18, 0x27)
COLOR_MUTED = RGBColor(0x37, 0x41, 0x51)

# Exact mapping from display-equation lines in docs/clanok_v8_SK.md to sequence of ("math"|"text", content) parts.
# Display-style single-part equations use ("display", latex); composite equations use inline OMML with \displaystyle
# plus standard Slovak text runs so word spacing renders identically in Microsoft Word and LibreOffice.
DISPLAY_EQUATIONS = {
    "*f*<sub>1</sub>(*x*) = Σ<sub>q,d,t</sub> *v*<sub>qd</sub> *x*<sub>qdt</sub> → max,": [
        ("display", r"$$f_1(x) = \sum_{q,d,t} v_{qd}\, x_{qdt} \rightarrow \max$$"),
    ],
    "*f*<sub>2</sub>(*x*) = Σ<sub>q∈S</sub> [Σ<sub>d,t</sub> *t* · *x*<sub>qdt</sub> + *L* · (1 − Σ<sub>d,t</sub> *x*<sub>qdt</sub>)] → min.": [
        ("display", r"$$f_2(x) = \sum_{q \in S} \left[\sum_{d,t} t \cdot x_{qdt} + L \cdot \left(1 - \sum_{d,t} x_{qdt}\right)\right] \rightarrow \min$$"),
    ],
    "Σ<sub>d,t</sub> *x*<sub>qdt</sub> ≤ 1 pre každé *q* ∈ *Q*,": [
        ("inline", r"$\displaystyle \sum_{d,t} x_{qdt} \le 1$"),
        ("text", "      pre každé "),
        ("inline", r"$q \in Q$"),
    ],
    "Σ<sub>q</sub> Σ<sub>t′: t′ ≤ t ≤ t′+c<sub>qd</sub>−1</sub> *x*<sub>qdt′</sub> ≤ *a*<sub>dt</sub> pre každé *d* ∈ *D*, *t* < *L*.": [
        ("inline", r"$\displaystyle \sum_{q} \sum_{t':\, t' \le t \le t' + c_{qd} - 1} x_{qdt'} \le a_{dt}$"),
        ("text", "      pre každé "),
        ("inline", r"$d \in D,\; t < L$"),
    ],
    "max *f*<sub>1</sub>(*x*) − δ Σ *t* · *x*<sub>qdt</sub> pri *f*<sub>2</sub>(*x*) ≤ min(*f*<sub>2</sub><sup>max</sup>; *f*<sub>2</sub>* + *E* · |*S*|).": [
        ("inline", r"$\displaystyle \max\; f_1(x) - \delta \sum t \cdot x_{qdt}$"),
        ("text", "      pri   "),
        ("inline", r"$\displaystyle f_2(x) \le \min\!\left(f_2^{\max};\; f_2^{\star} + E \cdot |S|\right)$"),
    ],
}


def compile_omml_equations(eq_map):
    """Compile LaTeX math snippets via pandoc into native Word OMML elements."""
    snippets = []
    snippet_kinds = []
    for key, parts in eq_map.items():
        for kind, val in parts:
            if kind in ("display", "inline"):
                snippets.append((key, kind, val))
                snippet_kinds.append(kind)

    md_text = "\n\n".join(val for _, _, val in snippets) + "\n"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_md = tmp / "eqs.md"
        out_docx = tmp / "eqs.docx"
        in_md.write_text(md_text, encoding="utf-8")
        subprocess.run(
            ["pandoc", str(in_md), "-f", "markdown", "-t", "docx", "-o", str(out_docx)],
            check=True,
        )
        with zipfile.ZipFile(out_docx) as zf:
            xml_bytes = zf.read("word/document.xml")

    root = etree.fromstring(xml_bytes)
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    }
    paras = root.findall(".//w:body/w:p", namespaces=ns)
    if len(paras) != len(snippets):
        raise RuntimeError(f"Expected {len(snippets)} math paragraphs from pandoc, got {len(paras)}")

    compiled_parts = []
    for p_el, (_, kind, _) in zip(paras, snippets):
        tag = "m:oMathPara" if kind == "display" else "m:oMath"
        el = p_el.find(f".//{tag}", namespaces=ns)
        if el is None:
            raise RuntimeError(f"Expected {tag} in pandoc paragraph")
        compiled_parts.append(el)

    idx = 0
    out_map = {}
    for key, parts in eq_map.items():
        rendered = []
        for kind, val in parts:
            if kind in ("display", "inline"):
                rendered.append(("xml", compiled_parts[idx]))
                idx += 1
            else:
                rendered.append(("text", val))
        out_map[key] = rendered
    return out_map


def set_run_font(run, font_name=BODY_FONT, size_pt=12.0, bold=None, italic=None, color=COLOR_TEXT, sub=False, sup=False):
    """Apply explicit font family, size, style, and color to a docx Run."""
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if sub:
        run.font.subscript = True
    if sup:
        run.font.superscript = True
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)


# Inline token pattern: code, sub/sup tags, bold, italic, or plain character
INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`)"
    r"|(<sub>.*?</sub>)"
    r"|(<sup>.*?</sup>)"
    r"|(\*\*[^*]+?\*\*)"
    r"|(\*[^*]+?\*)"
)


def unescape_md(text):
    """Unescape Markdown punctuation and convert Unicode exponents to <sup> tags."""
    return (
        text.replace(r"\[", "[")
        .replace(r"\]", "]")
        .replace(r"\|", "|")
        .replace("⁻¹⁶", "<sup>−16</sup>")
        .replace("⁻⁵", "<sup>−5</sup>")
        .replace("⁻⁹", "<sup>−9</sup>")
    )


def format_slovak_nbsp(text, nbsp_preps=True):
    """Bind percentages, percentage points, day units, and single-letter prepositions with non-breaking spaces."""
    text = re.sub(r"(\d)\s+%", "\\1\u00A0%", text)
    text = re.sub(r"(\d)\s+p\.\s+b\.", "\\1\u00A0p.\u00A0b.", text)
    text = re.sub(r"\bp\.\s+b\.", "p.\u00A0b.", text)
    text = re.sub(r"(\d)\s+(dňa|dní)\b", "\\1\u00A0\\2", text)
    if nbsp_preps:
        text = re.sub(r"(^|(?<=[\s(\[„]))([vszkouaiVSZKOU]) +", "\\2\u00A0", text)
    return text


def add_inline_runs(
    paragraph,
    text,
    size_pt=12.0,
    base_bold=False,
    base_italic=False,
    color=COLOR_TEXT,
    code_size_pt=None,
    nbsp_preps=True,
):
    """Parse inline Markdown and HTML sub/sup tags into formatted Word runs."""
    # Protect optimal-value star f_1* and f_2* before italic matching
    prepared = unescape_md(text).replace("</sub>*", "</sub><sup>*</sup>")
    c_size = code_size_pt if code_size_pt is not None else max(size_pt - 1.5, 8.0)

    def emit(segment, bold=base_bold, italic=base_italic, sub=False, sup=False):
        pos = 0
        for m in INLINE_TOKEN_RE.finditer(segment):
            if m.start() > pos:
                chunk = segment[pos:m.start()]
                if not (sub or sup):
                    chunk = format_slovak_nbsp(chunk, nbsp_preps=nbsp_preps)
                r = paragraph.add_run(chunk)
                set_run_font(r, BODY_FONT, size_pt, bold=bold, italic=italic, color=color, sub=sub, sup=sup)
            tok = m.group(0)
            if tok.startswith("`") and tok.endswith("`"):
                r = paragraph.add_run(tok[1:-1])
                set_run_font(r, CODE_FONT, c_size, bold=bold, italic=False, color=color, sub=sub, sup=sup)
            elif tok.startswith("<sub>") and tok.endswith("</sub>"):
                emit(tok[5:-6], bold=bold, italic=italic, sub=True, sup=sup)
            elif tok.startswith("<sup>") and tok.endswith("</sup>"):
                emit(tok[5:-6], bold=bold, italic=italic, sub=sub, sup=True)
            elif tok.startswith("**") and tok.endswith("**"):
                emit(tok[2:-2], bold=True, italic=italic, sub=sub, sup=sup)
            elif tok.startswith("*") and tok.endswith("*"):
                emit(tok[1:-1], bold=bold, italic=True, sub=sub, sup=sup)
            pos = m.end()
        if pos < len(segment):
            chunk = segment[pos:]
            if not (sub or sup):
                chunk = format_slovak_nbsp(chunk, nbsp_preps=nbsp_preps)
            r = paragraph.add_run(chunk)
            set_run_font(r, BODY_FONT, size_pt, bold=bold, italic=italic, color=color, sub=sub, sup=sup)

    emit(prepared)


def add_page_number_footer(section):
    """Add centered page number field on pages 2+ (page 1 has no footer)."""
    section.different_first_page_header_footer = True
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    def append_fld(xml_str):
        run = p.add_run()
        set_run_font(run, BODY_FONT, 10.0, color=COLOR_MUTED)
        run._r.append(parse_xml(xml_str))

    append_fld(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    append_fld(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
    append_fld(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    append_fld(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    """Set OOXML cell padding in twips (dxa)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is not None:
        tc_pr.remove(tc_mar)
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tc_mar.append(el)
    tc_pr.append(tc_mar)


def set_cell_shading(cell, fill_hex):
    """Apply background fill color to a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_bottom_border(cell, sz=6, color="1F2937"):
    """Apply a crisp bottom rule to header cells (booktabs midrule)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = tc_pr.find(qn("w:tcBorders"))
    if tc_borders is not None:
        tc_pr.remove(tc_borders)
    tc_borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tcBorders>'
    )
    tc_pr.append(tc_borders)


def style_booktabs_table(table, col_widths_cm, alignments, font_pt=10.0, code_pt=8.5):
    """Apply booktabs rules, fixed widths, header repeat, and no-split rows."""
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_layout = tbl_pr.find(qn("w:tblLayout"))
    if tbl_layout is not None:
        tbl_pr.remove(tbl_layout)
    tbl_pr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    # Top and bottom 1.5 pt (sz=12) rules, no vertical or inner horizontal lines
    tbl_borders = tbl_pr.find(qn("w:tblBorders"))
    if tbl_borders is not None:
        tbl_pr.remove(tbl_borders)
    tbl_pr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="12" w:space="0" w:color="1F2937"/>'
            f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1F2937"/>'
            f'<w:left w:val="none"/>'
            f'<w:right w:val="none"/>'
            f'<w:insideH w:val="none"/>'
            f'<w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
    )

    for r_idx, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))
        for c_idx, cell in enumerate(row.cells):
            cell.width = Cm(col_widths_cm[c_idx])
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            if r_idx == 0:
                set_cell_shading(cell, "F3F4F6")
                set_cell_bottom_border(cell, sz=6, color="1F2937")
            p = cell.paragraphs[0]
            p.alignment = alignments[c_idx]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            if r_idx == 0:
                p.paragraph_format.keep_with_next = True


def table_layout_spec(headers):
    """Choose proportional column widths (summing to 16.0 cm), alignments, and font size."""
    n = len(headers)
    h0 = headers[0].strip()
    if n == 2 and h0 == "S-DABT":
        return [8.0, 8.0], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], 10.0
    if n == 3 and h0 == "Parameter":
        return [3.6, 6.4, 6.0], [WD_ALIGN_PARAGRAPH.LEFT] * 3, 10.0
    if n == 4 and h0 == "Klasifikátor":
        return (
            [4.2, 2.6, 4.6, 4.6],
            [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT],
            10.0,
        )
    if n == 6 and h0 == "Miesta":
        return (
            [1.4, 3.4, 3.0, 2.9, 3.1, 2.2],
            [
                WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.LEFT,
                WD_ALIGN_PARAGRAPH.RIGHT,
                WD_ALIGN_PARAGRAPH.RIGHT,
                WD_ALIGN_PARAGRAPH.RIGHT,
                WD_ALIGN_PARAGRAPH.RIGHT,
            ],
            9.5,
        )
    if n == 4 and h0 == "Miesta":
        return (
            [1.6, 3.0, 5.7, 5.7],
            [
                WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.RIGHT,
                WD_ALIGN_PARAGRAPH.RIGHT,
                WD_ALIGN_PARAGRAPH.RIGHT,
            ],
            10.0,
        )
    if n == 3 and h0 == "Skript":
        return [5.0, 5.8, 5.2], [WD_ALIGN_PARAGRAPH.LEFT] * 3, 9.0
    w = round(16.0 / n, 2)
    return [w] * n, [WD_ALIGN_PARAGRAPH.LEFT] * n, 10.0


def build_title_page(doc, header_lines):
    """Render formal EUBA FHI cover page from the leading lines of clanok_v8_SK.md."""
    title = ""
    faculty = ""
    course = ""
    program = ""
    author = ""
    place_year = ""

    for ln in header_lines:
        s = ln.strip()
        if s.startswith("# "):
            title = s[2:].strip()
        elif s.startswith("**") and s.endswith("**"):
            faculty = s.strip("*").strip()
        elif s.startswith("Semestrálna práca"):
            course = s
        elif s.startswith("Doktorandské štúdium"):
            program = s
        elif s.startswith("Autorka:"):
            author = s
        elif s.startswith("Bratislava"):
            place_year = s

    parts = [p.strip() for p in faculty.split(",")]
    univ = parts[0].upper() if parts else "EKONOMICKÁ UNIVERZITA V BRATISLAVE"
    fac = parts[1].upper() if len(parts) > 1 else "FAKULTA HOSPODÁRSKEJ INFORMATIKY"

    def add_centered(text, size_pt, bold=False, space_before=0, space_after=6, line_spacing=1.2):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = line_spacing
        r = p.add_run(text)
        set_run_font(r, BODY_FONT, size_pt, bold=bold, color=COLOR_TEXT)
        return p

    add_centered(univ, 14.0, bold=True, space_before=6, space_after=4)
    add_centered(fac, 13.0, bold=True, space_before=0, space_after=115)
    add_centered(title, 17.0, bold=True, space_before=0, space_after=18, line_spacing=1.25)
    add_centered(course, 12.5, bold=False, space_before=0, space_after=115)
    add_centered(
        "Študijný program: Data science v ekonómii (doktorandské štúdium)" if "Data science" in program else program,
        12.0,
        bold=False,
        space_before=0,
        space_after=6,
    )
    add_centered(author, 12.0, bold=False, space_before=0, space_after=140)
    add_centered(place_year or "Bratislava 2026", 12.0, bold=True, space_before=0, space_after=0)
    doc.add_page_break()


def parse_table_row(line):
    """Split a Markdown pipe-table line while preserving escaped \\| inside cells."""
    placeholder = "\x00PIPE\x00"
    safe = line.replace(r"\|", placeholder).strip()
    if safe.startswith("|"):
        safe = safe[1:]
    if safe.endswith("|"):
        safe = safe[:-1]
    return [cell.strip().replace(placeholder, "|") for cell in safe.split("|")]


def is_separator_row(line):
    """Return True if line is a Markdown table alignment separator like | --- | --- |."""
    cells = parse_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def build_docx():
    """Parse docs/clanok_v8_SK.md and build docs/clanok_v8_SK.docx."""
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    omml_map = compile_omml_equations(DISPLAY_EQUATIONS)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    add_page_number_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12.0)
    normal.font.color.rgb = COLOR_TEXT

    # Find start of body (## Abstrakt)
    body_start = next(i for i, ln in enumerate(lines) if ln.strip() == "## Abstrakt")
    build_title_page(doc, lines[:body_start])

    in_literature = False
    i = body_start
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        # Level-2 section heading
        if s.startswith("## "):
            heading_text = s[3:].strip()
            in_literature = heading_text.startswith("Literatúra")
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            add_inline_runs(p, heading_text, size_pt=14.0, base_bold=True)
            i += 1
            continue

        # Level-3 subsection heading
        if s.startswith("### "):
            heading_text = s[4:].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            add_inline_runs(p, heading_text, size_pt=12.0, base_bold=True)
            i += 1
            continue

        # Native Word OMML display equation (single or composite with Slovak connector text)
        if s in omml_map:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            for part_kind, part_val in omml_map[s]:
                if part_kind == "xml":
                    p._p.append(deepcopy(part_val))
                else:
                    r = p.add_run(part_val)
                    set_run_font(r, BODY_FONT, 12.0, color=COLOR_TEXT)
            i += 1
            continue

        # Markdown figure ![alt](rel_path) optionally followed by *Obr. ...* caption
        fig_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if fig_match:
            rel_path = fig_match.group(2)
            img_path = (MD_PATH.parent / rel_path).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Figure not found: {img_path}")
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(8)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.keep_with_next = True
            p_img.add_run().add_picture(str(img_path), width=Cm(15.8))
            i += 1
            # Attach caption if present on next non-empty line
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].strip().startswith("*Obr."):
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_before = Pt(0)
                p_cap.paragraph_format.space_after = Pt(10)
                p_cap.paragraph_format.line_spacing = 1.15
                add_inline_runs(p_cap, lines[i].strip(), size_pt=10.5)
                i += 1
            continue

        # Table caption above Markdown table (*Tabuľka ...*)
        if s.startswith("*Tabuľka ") and s.endswith("*"):
            p_tcap = doc.add_paragraph()
            p_tcap.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p_tcap.paragraph_format.space_before = Pt(10)
            p_tcap.paragraph_format.space_after = Pt(4)
            p_tcap.paragraph_format.line_spacing = 1.15
            p_tcap.paragraph_format.keep_with_next = True
            add_inline_runs(p_tcap, s, size_pt=11.0)
            i += 1
            continue

        # Markdown pipe table block
        if s.startswith("|") and i + 1 < len(lines) and is_separator_row(lines[i + 1]):
            headers = parse_table_row(s)
            rows_data = [headers]
            i += 2  # skip header and separator row
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows_data.append(parse_table_row(lines[i]))
                i += 1

            col_widths, alignments, font_pt = table_layout_spec(headers)
            code_pt = max(font_pt - 1.0, 8.0)
            tbl = doc.add_table(rows=len(rows_data), cols=len(headers))
            for r_idx, row_vals in enumerate(rows_data):
                for c_idx, val in enumerate(row_vals):
                    cell = tbl.cell(r_idx, c_idx)
                    p = cell.paragraphs[0]
                    p.text = ""
                    add_inline_runs(
                        p,
                        val,
                        size_pt=font_pt,
                        base_bold=(r_idx == 0),
                        color=COLOR_TEXT,
                        code_size_pt=code_pt,
                        nbsp_preps=False,
                    )
            style_booktabs_table(tbl, col_widths, alignments, font_pt=font_pt, code_pt=code_pt)
            p_spacer = doc.add_paragraph()
            p_spacer.paragraph_format.space_before = Pt(0)
            p_spacer.paragraph_format.space_after = Pt(6)
            p_spacer.paragraph_format.line_spacing = 1.0
            continue

        # Ordered list item (1. ..., 2. ...)
        ord_match = re.match(r"^(\d+\.)\s+(.*)$", s)
        if ord_match:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.50)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.35
            add_inline_runs(p, f"{ord_match.group(1)} {ord_match.group(2)}", size_pt=12.0)
            i += 1
            continue

        # Bullet / bibliography item (- ...)
        if s.startswith("- "):
            item_text = s[2:].strip()
            p = doc.add_paragraph()
            if in_literature:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.75)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.15
                add_inline_runs(p, item_text, size_pt=11.0, nbsp_preps=False)
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.45)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.35
                add_inline_runs(p, f"•  {item_text}", size_pt=12.0)
            i += 1
            continue

        # Default body paragraph
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        add_inline_runs(p, s, size_pt=12.0)
        i += 1

    DOCX_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(DOCX_PATH)
    print(f"Written Word document: {DOCX_PATH}")


def build_pdf():
    """Convert docs/clanok_v8_SK.docx to docs/clanok_v8_SK.pdf via LibreOffice."""
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", str(DOCX_PATH), "--outdir", str(DOCX_PATH.parent)],
        check=True,
    )
    print(f"Written PDF document: {PDF_PATH}")


if __name__ == "__main__":
    build_docx()
    build_pdf()
