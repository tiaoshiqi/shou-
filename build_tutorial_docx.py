# -*- coding: utf-8 -*-
"""Build SHOU tutorial DOCX from the Markdown source."""
import os
import re

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(WS, 'SHOU刷课工具_使用教程.md')
OUT = os.path.join(WS, 'SHOU刷课工具_使用教程.docx')
CJK_FONT = 'Microsoft YaHei'
LATIN_FONT = 'Calibri'
CODE_FONT = 'Consolas'


def set_run_fonts(run, latin, cjk, size=None, bold=None, color=None):
    run.font.name = latin
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:ascii'), latin)
    rfonts.set(qn('w:hAnsi'), latin)
    rfonts.set(qn('w:eastAsia'), cjk)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def set_style_fonts(style, latin, cjk, size=None, bold=None, color=None):
    style.font.name = latin
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:ascii'), latin)
    rfonts.set(qn('w:hAnsi'), latin)
    rfonts.set(qn('w:eastAsia'), cjk)


def shade_paragraph(p, fill):
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    ppr.append(shd)


def shade_cell(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcpr.append(shd)


def add_inline(par, text, base_size=None):
    parts = re.split(r'(\*\*.*?\*\*|`[^`]*`)', text)
    for part in parts:
        if not part:
            continue
        if part.startswith('**') and part.endswith('**') and len(part) >= 4:
            r = par.add_run(part[2:-2])
            set_run_fonts(r, LATIN_FONT, CJK_FONT, size=base_size, bold=True)
        elif part.startswith('`') and part.endswith('`') and len(part) >= 2:
            r = par.add_run(part[1:-1])
            set_run_fonts(r, CODE_FONT, CODE_FONT, size=(base_size or 10) - 0.5)
        else:
            r = par.add_run(part)
            set_run_fonts(r, LATIN_FONT, CJK_FONT, size=base_size)


def parse_table_row(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def is_table_separator(cells):
    return all(re.fullmatch(r':?-{3,}:?', c or '') for c in cells)


def render_table(doc, rows):
    header = rows[0]
    body = rows[1:]
    table = doc.add_table(rows=1 + len(body), cols=len(header))
    table.style = 'Table Grid'
    table.autofit = True

    # header
    hdr = table.rows[0]
    trpr = hdr._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    trpr.append(tbl_header)
    for i, text in enumerate(header):
        cell = hdr.cells[i]
        shade_cell(cell, '2F5496')
        cell.text = ''
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        add_inline(p, f'**{text}**', base_size=9)
        for r in p.runs:
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for ri, row in enumerate(body):
        cells = table.rows[ri + 1].cells
        for ci in range(len(header)):
            cell = cells[ci]
            val = row[ci] if ci < len(row) else ''
            if ri % 2 == 1:
                shade_cell(cell, 'F2F5FA')
            cell.text = ''
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            add_inline(p, val, base_size=9)

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def render_code(doc, lines):
    p = doc.add_paragraph()
    shade_paragraph(p, 'F2F2F2')
    p.paragraph_format.left_indent = Pt(10)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        set_run_fonts(r, CODE_FONT, CODE_FONT, size=9)
        if i != len(lines) - 1:
            r.add_break()


def main():
    lines = open(SRC, encoding='utf-8').read().splitlines()
    doc = Document()

    # page margins
    sec = doc.sections[0]
    sec.top_margin = Pt(56)
    sec.bottom_margin = Pt(56)
    sec.left_margin = Pt(62)
    sec.right_margin = Pt(62)

    set_style_fonts(doc.styles['Normal'], LATIN_FONT, CJK_FONT, size=10.5)
    set_style_fonts(doc.styles['Title'], LATIN_FONT, CJK_FONT, size=22, bold=True, color=RGBColor(0x1F, 0x3A, 0x5F))
    set_style_fonts(doc.styles['Heading 1'], LATIN_FONT, CJK_FONT, size=15, bold=True, color=RGBColor(0x1F, 0x3A, 0x5F))
    set_style_fonts(doc.styles['Heading 2'], LATIN_FONT, CJK_FONT, size=12, bold=True, color=RGBColor(0x2F, 0x54, 0x96))

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue

        # code block
        if s.startswith('```'):
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing fence
            render_code(doc, code_lines)
            continue

        # table
        if s.startswith('|'):
            rows = []
            while i < n and lines[i].strip().startswith('|'):
                cells = parse_table_row(lines[i])
                if not is_table_separator(cells):
                    rows.append(cells)
                i += 1
            render_table(doc, rows)
            continue

        # headings
        if s.startswith('### '):
            doc.add_heading(s[4:].strip(), level=2)
            i += 1
            continue
        if s.startswith('## '):
            doc.add_heading(s[3:].strip(), level=1)
            i += 1
            continue
        if s.startswith('# '):
            h = doc.add_heading(s[2:].strip(), level=0)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        # bullets
        if s.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            add_inline(p, s[2:].strip())
            i += 1
            continue

        # numbered list (keep explicit number)
        m = re.match(r'^(\d+\.)\s+(.*)$', s)
        if m:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(16)
            p.paragraph_format.first_line_indent = Pt(-16)
            add_inline(p, f'**{m.group(1)}** ' + m.group(2))
            i += 1
            continue

        # plain paragraph; join consecutive non-empty non-special lines
        para_lines = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt.startswith('#') or nxt.startswith('|') or nxt.startswith('```') \
                    or nxt.startswith('- ') or re.match(r'^\d+\.\s+', nxt):
                break
            para_lines.append(nxt)
            i += 1
        p = doc.add_paragraph()
        add_inline(p, ' '.join(para_lines))

    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()
