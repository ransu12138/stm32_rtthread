#!/usr/bin/env python3
"""将 README.md 转换为格式化的 Word 文档"""

from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
import re

doc = Document()

# ── 全局样式设置 ─────────────────────────────────────────────
style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
style.paragraph_format.line_spacing = 1.35
style.paragraph_format.space_after = Pt(6)

# 标题样式
for i, (size, color_hex, bold) in enumerate([
    (22, '1A5276', True),   # Heading 1
    (16, '2471A3', True),   # Heading 2
    (13, '2E86C1', True),   # Heading 3
], start=1):
    s = doc.styles[f'Heading {i}']
    s.font.name = '微软雅黑'
    s.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    s.font.size = Pt(size)
    s.font.bold = bold
    s.font.color.rgb = RGBColor.from_string(color_hex)
    s.paragraph_format.space_before = Pt(18 if i == 1 else 14)
    s.paragraph_format.space_after = Pt(8)

# 代码样式
code_style = doc.styles.add_style('CodeBlock', WD_STYLE_TYPE.PARAGRAPH)
code_style.font.name = 'Consolas'
code_style.font.size = Pt(9)
code_style.font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)
code_style.paragraph_format.space_before = Pt(2)
code_style.paragraph_format.space_after = Pt(2)
code_style.paragraph_format.left_indent = Cm(0.5)

# 页面设置
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.8)

# ── 添加封面 ──────────────────────────────────────────────────
for _ in range(6):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('单片机应用拓展实验')
run.font.size = Pt(28)
run.font.bold = True
run.font.color.rgb = RGBColor.from_string('1A5276')
run.font.name = '微软雅黑'
run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('多线程作业实验报告')
run.font.size = Pt(22)
run.font.color.rgb = RGBColor.from_string('2471A3')
run.font.name = '微软雅黑'
run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()
doc.add_paragraph()

info_lines = [
    '课程：单片机应用 - 拓展实验 / 创新实验',
    '平台：STM32F103ZET6 + RT-Thread Nano',
    '日期：2026年7月13日',
]
for line in info_lines:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(line)
    run.font.size = Pt(13)
    run.font.color.rgb = RGBColor(0x56, 0x6D, 0x7E)
    run.font.name = '微软雅黑'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_page_break()

# ── 解析 Markdown ─────────────────────────────────────────────

with open('README.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

def add_formatted_text(paragraph, text):
    """处理行内格式：粗体、行内代码"""
    # 处理粗体 **text**
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith('`') and part.endswith('`'):
            run = paragraph.add_run(part[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0xE7, 0x4C, 0x3C)
        else:
            paragraph.add_run(part)

def add_code_block(code_lines):
    """添加代码块"""
    for code_line in code_lines:
        p = doc.add_paragraph(style='CodeBlock')
        # 去掉尾部换行
        p.add_run(code_line.rstrip('\n')).font.name = 'Consolas'
    # 代码块后空一行
    doc.add_paragraph()

def parse_table_row(line):
    """解析表格行，返回单元格列表"""
    cells = [c.strip() for c in line.split('|')]
    # 去掉首尾空元素
    if cells and cells[0] == '':
        cells = cells[1:]
    if cells and cells[-1] == '':
        cells = cells[:-1]
    return cells

def add_table_from_markdown(table_lines):
    """从 Markdown 表格行创建 Word 表格"""
    if len(table_lines) < 2:
        return

    header_cells = parse_table_row(table_lines[0])
    ncols = len(header_cells)

    # 跳过分隔行 (|------|------|)
    data_start = 1
    if len(table_lines) > 1 and '---' in table_lines[1]:
        data_start = 2

    data_rows = []
    for line in table_lines[data_start:]:
        cells = parse_table_row(line)
        if len(cells) == ncols:
            data_rows.append(cells)

    table = doc.add_table(rows=1 + len(data_rows), cols=ncols, style='Light Grid Accent 1')
    table.autofit = True

    # 表头
    for j, cell_text in enumerate(header_cells):
        cell = table.rows[0].cells[j]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(cell_text)
        run.bold = True
        run.font.size = Pt(10)
        run.font.name = '微软雅黑'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        # 表头背景色
        shading = cell._element.get_or_add_tcPr()
        shading_elem = shading.makeelement(qn('w:shd'), {
            qn('w:fill'): '1A5276',
            qn('w:val'): 'clear',
        })
        shading.append(shading_elem)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # 数据行
    for i, row_cells in enumerate(data_rows):
        for j, cell_text in enumerate(row_cells):
            cell = table.rows[i + 1].cells[j]
            cell.text = ''
            p = cell.paragraphs[0]
            add_formatted_text(p, cell_text)
            for run in p.runs:
                run.font.size = Pt(10)
                run.font.name = '微软雅黑'
                run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    doc.add_paragraph()  # 表后空行


# ── 主解析循环 ────────────────────────────────────────────────

i = 0
in_code_block = False
code_buffer = []
in_table = False
table_buffer = []
in_ascii_art = False
ascii_buffer = []

while i < len(lines):
    line = lines[i]

    # ── ASCII 艺术图处理 ──
    if line.strip().startswith('```') and not in_code_block:
        # 向前看是不是 ASCII 艺术图（非代码）
        # 简单判断：如果以空格开头且包含 +-| 等字符
        peek_lines = []
        for j in range(i + 1, min(i + 8, len(lines))):
            peek_lines.append(lines[j])
        peek_text = ''.join(peek_lines)
        if any(ch in peek_text for ch in ['+---', '┌──', '│   ']):
            in_ascii_art = True
            i += 1
            continue
        elif peek_text.strip().startswith('```') and i + 1 < len(lines) and lines[i + 1].strip().startswith('```'):
            # 空的代码块，跳过
            i += 2
            continue
        else:
            # 普通代码块
            in_code_block = True
            code_buffer = []
            i += 1
            continue

    if in_ascii_art:
        if line.strip().startswith('```'):
            # ASCII 艺术图结束，渲染
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            for art_line in ascii_buffer:
                run = p.add_run(art_line.rstrip('\n') + '\n')
                run.font.name = 'Consolas'
                run.font.size = Pt(7.5)
                run.font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)
            in_ascii_art = False
            ascii_buffer = []
            i += 1
            continue
        else:
            ascii_buffer.append(line)
            i += 1
            continue

    if in_code_block:
        if line.strip().startswith('```'):
            # 代码块结束
            add_code_block(code_buffer)
            in_code_block = False
            code_buffer = []
            i += 1
            continue
        else:
            code_buffer.append(line)
            i += 1
            continue

    # ── 表格处理 ──
    if '|' in line and line.strip().startswith('|'):
        if not in_table:
            in_table = True
            table_buffer = [line]
        else:
            table_buffer.append(line)
        i += 1
        continue
    else:
        if in_table:
            add_table_from_markdown(table_buffer)
            in_table = False
            table_buffer = []
            # 继续处理当前行
            continue

    # ── 水平线 ──
    if line.strip() == '---':
        doc.add_paragraph('─' * 50)
        i += 1
        continue

    # ── 标题 ──
    h1 = re.match(r'^# (.+)', line)
    h2 = re.match(r'^## (.+)', line)
    h3 = re.match(r'^### (.+)', line)
    h4 = re.match(r'^#### (.+)', line)

    if h1:
        doc.add_heading(h1.group(1), level=1)
        i += 1
        continue
    elif h2:
        doc.add_heading(h2.group(1), level=2)
        i += 1
        continue
    elif h3:
        doc.add_heading(h3.group(1), level=3)
        i += 1
        continue
    elif h4:
        p = doc.add_paragraph()
        run = p.add_run(h4.group(1))
        run.bold = True
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor.from_string('2E86C1')
        i += 1
        continue

    # ── 有序列表 ──
    ol_match = re.match(r'^(\d+)\.\s+(.+)', line)
    if ol_match:
        text = ol_match.group(2)
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1)
        add_formatted_text(p, f'{ol_match.group(1)}. {text}')
        i += 1
        continue

    # ── 无序列表 ──
    ul_match = re.match(r'^(\s*)[-\*]\s+(.+)', line)
    if ul_match:
        indent_level = len(ul_match.group(1)) // 2
        text = ul_match.group(2)
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1 + indent_level * 0.8)
        add_formatted_text(p, f'• {text}')
        i += 1
        continue

    # ── 引用块 ──
    quote_match = re.match(r'^>\s*(.*)', line)
    if quote_match:
        text = quote_match.group(1)
        if text.strip():
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.5)
            run = p.add_run(text)
            run.italic = True
            run.font.color.rgb = RGBColor(0x7F, 0x8C, 0x8D)
            run.font.size = Pt(10)
        i += 1
        continue

    # ── 空行 ──
    if line.strip() == '':
        # 不额外加空段落，让样式控制间距
        i += 1
        continue

    # ── 普通段落 ──
    p = doc.add_paragraph()
    stripped = line.strip()
    if stripped:
        add_formatted_text(p, stripped)
    i += 1

# ── 保存 ──────────────────────────────────────────────────────

output_path = '多线程作业实验报告.docx'
doc.save(output_path)
print(f'Word document generated: {output_path}')
