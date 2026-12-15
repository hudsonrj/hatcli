"""Relatórios em arquivos que qualquer pessoa abre: Word, Excel, HTML, CSV e Markdown.

O modelo escreve em Markdown (títulos, listas, tabelas, **negrito**) e `save_report` converte pelo formato do arquivo.
Sem bibliotecas extras: .docx e .xlsx são zips de XML escritos aqui.
"""

from __future__ import annotations

import csv
import html
import io
import re
import zipfile
from pathlib import Path

FORMATS = (".md", ".txt", ".html", ".docx", ".xlsx", ".csv")


# ------------------------------------------------------------------ Markdown → blocos
def parse(markdown: str) -> list[tuple]:
    """Blocos: ('h', nível, texto) ('p', texto) ('ul', [itens]) ('ol', [itens]) ('table', [[células]]) ('hr',)."""
    blocks: list[tuple] = []
    lines = markdown.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
        elif re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            blocks.append(("hr",))
            i += 1
        elif m := re.match(r"(#{1,6})\s+(.*)", stripped):
            blocks.append(("h", min(len(m.group(1)), 3), m.group(2).strip()))
            i += 1
        elif stripped.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", lines[i + 1].strip()):
            rows = [_cells(stripped)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i].strip()))
                i += 1
            blocks.append(("table", rows))
        elif re.match(r"[-*+]\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]).strip())
                i += 1
            blocks.append(("ul", items))
        elif re.match(r"\d+[.)]\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"\s*\d+[.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]).strip())
                i += 1
            blocks.append(("ol", items))
        else:
            para = [stripped]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(
                    r"(#{1,6}\s|[-*+]\s|\d+[.)]\s|\||-{3,}$)", lines[i].strip()):
                para.append(lines[i].strip())
                i += 1
            blocks.append(("p", " ".join(para)))
    return blocks


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _runs(text: str) -> list[tuple[str, bool, bool]]:
    """(texto, negrito, itálico) a partir de **negrito**, *itálico* e `código` (o código vira texto simples)."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    out: list[tuple[str, bool, bool]] = []
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*)", text):
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append((part[2:-2], True, False))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append((part[1:-1], False, True))
        elif part:
            out.append((part, False, False))
    return out


def _plain(text: str) -> str:
    return "".join(t for t, _, _ in _runs(text))


# ------------------------------------------------------------------ HTML
CSS = """body{font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:860px;margin:2.5rem auto;padding:0 1.2rem;color:#1d2433}
h1{font-size:1.9rem;border-bottom:3px solid #3b6fd4;padding-bottom:.3rem}h2{font-size:1.35rem;margin-top:2rem;color:#27468f}h3{font-size:1.1rem}
table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{border:1px solid #cfd6e4;padding:.45rem .7rem;text-align:left;vertical-align:top}
th{background:#eef2fb}tr:nth-child(even) td{background:#fafbfe}hr{border:0;border-top:1px solid #dfe4ee;margin:2rem 0}
@media print{body{margin:0;max-width:none}}"""


def _inline_html(text: str) -> str:
    out = []
    for t, bold, italic in _runs(text):
        t = html.escape(t)
        out.append(f"<strong>{t}</strong>" if bold else f"<em>{t}</em>" if italic else t)
    return "".join(out)


def to_html(markdown: str) -> str:
    blocks = parse(markdown)
    title = next((b[2] for b in blocks if b[0] == "h"), "Relatório")
    body: list[str] = []
    for b in blocks:
        if b[0] == "h":
            body.append(f"<h{b[1]}>{_inline_html(b[2])}</h{b[1]}>")
        elif b[0] == "p":
            body.append(f"<p>{_inline_html(b[1])}</p>")
        elif b[0] in ("ul", "ol"):
            body.append(f"<{b[0]}>" + "".join(f"<li>{_inline_html(x)}</li>" for x in b[1]) + f"</{b[0]}>")
        elif b[0] == "table":
            head, *rows = b[1]
            body.append("<table><thead><tr>" + "".join(f"<th>{_inline_html(c)}</th>" for c in head) + "</tr></thead><tbody>"
                        + "".join("<tr>" + "".join(f"<td>{_inline_html(c)}</td>" for c in r) + "</tr>" for r in rows)
                        + "</tbody></table>")
        else:
            body.append("<hr>")
    return (f"<!doctype html>\n<html lang=\"pt-BR\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" "
            f"content=\"width=device-width,initial-scale=1\"><title>{html.escape(_plain(title))}</title>"
            f"<style>{CSS}</style></head><body>\n" + "\n".join(body) + "\n</body></html>\n")


# ------------------------------------------------------------------ DOCX
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:lang w:val="pt-BR"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="1F3864"/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="2F5496"/><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:color w:val="2F5496"/><w:sz w:val="24"/></w:rPr></w:style>
</w:styles>"""


def _x(text: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _docx_runs(text: str, force_bold: bool = False) -> str:
    out = []
    for t, bold, italic in _runs(text):
        props = ("<w:b/>" if bold or force_bold else "") + ("<w:i/>" if italic else "")
        out.append(f"<w:r>{f'<w:rPr>{props}</w:rPr>' if props else ''}<w:t xml:space=\"preserve\">{_x(t)}</w:t></w:r>")
    return "".join(out)


def _docx_body(blocks: list[tuple]) -> str:
    out: list[str] = []
    for b in blocks:
        if b[0] == "h":
            out.append(f'<w:p><w:pPr><w:pStyle w:val="Heading{b[1]}"/></w:pPr>{_docx_runs(b[2])}</w:p>')
        elif b[0] == "p":
            out.append(f"<w:p>{_docx_runs(b[1])}</w:p>")
        elif b[0] in ("ul", "ol"):
            for n, item in enumerate(b[1], 1):
                mark = "•" if b[0] == "ul" else f"{n}."
                out.append(f'<w:p><w:pPr><w:spacing w:after="60"/><w:ind w:left="567" w:hanging="283"/></w:pPr>'
                           f'<w:r><w:t xml:space="preserve">{mark}\t</w:t></w:r>{_docx_runs(item)}</w:p>')
        elif b[0] == "table":
            rows = b[1]
            width = max(len(r) for r in rows)
            grid = "".join('<w:gridCol w:w="%d"/>' % (9000 // width) for _ in range(width))
            border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="9AA5B8"/>'
                             for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
            xml = [f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{border}</w:tblBorders>'
                   f'<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
            for r_index, row in enumerate(rows):
                cells = []
                for c in range(width):
                    value = row[c] if c < len(row) else ""
                    shade = '<w:shd w:val="clear" w:color="auto" w:fill="DCE6F7"/>' if r_index == 0 else ""
                    cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{9000 // width}" w:type="dxa"/>{shade}</w:tcPr>'
                                 f'<w:p><w:pPr><w:spacing w:after="40"/></w:pPr>{_docx_runs(value, r_index == 0)}</w:p></w:tc>')
                header = "<w:trPr><w:tblHeader/></w:trPr>" if r_index == 0 else ""
                xml.append(f"<w:tr>{header}{''.join(cells)}</w:tr>")
            out.append("".join(xml) + "</w:tbl><w:p/>")
        else:
            out.append('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="BFC8D9"/></w:pBdr></w:pPr></w:p>')
    return "".join(out)


def to_docx(markdown: str) -> bytes:
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W}"><w:body>'
                f'{_docx_body(parse(markdown))}'
                '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" '
                'w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')
    return _zip({
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                               '<Default Extension="xml" ContentType="application/xml"/>'
                               '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                               '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "word/document.xml": document,
        "word/styles.xml": STYLES,
    })


# ------------------------------------------------------------------ XLSX
def _col(n: int) -> str:
    name = ""
    while True:
        n, rem = divmod(n, 26)
        name = chr(65 + rem) + name
        if n == 0:
            return name
        n -= 1


def _cell(ref: str, value: str, style: int = 0) -> str:
    text = value.strip()
    number = re.fullmatch(r"-?\d+(\.\d+)?", text)
    attr = f' s="{style}"' if style else ""
    if number and len(text.lstrip("-").split(".")[0]) <= 15 and not (len(text) > 1 and text.lstrip("-").startswith("0") and "." not in text):
        return f'<c r="{ref}"{attr}><v>{text}</v></c>'
    return f'<c r="{ref}"{attr} t="inlineStr"><is><t xml:space="preserve">{_x(_plain(value))}</t></is></c>'


def _sheet_xml(rows: list[list[str]]) -> str:
    width = max((len(r) for r in rows), default=1)
    cols = "".join(f'<col min="{i}" max="{i}" width="{min(60, max(10, max(len(r[i - 1]) if i - 1 < len(r) else 0 for r in rows) + 2))}" customWidth="1"/>'
                   for i in range(1, width + 1))
    body = "".join(
        f'<row r="{n}">' + "".join(_cell(f"{_col(c)}{n}", v, 1 if n == 1 else 0) for c, v in enumerate(row)) + "</row>"
        for n, row in enumerate(rows, 1))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            f'<cols>{cols}</cols><sheetData>{body}</sheetData></worksheet>')


def to_xlsx(markdown: str) -> bytes:
    """Cada tabela do texto vira uma aba (a primeira linha é o cabeçalho). Sem tabelas, o texto vai linha a linha."""
    blocks = parse(markdown)
    sheets: list[tuple[str, list[list[str]]]] = []
    title = "Tabela"
    for b in blocks:
        if b[0] == "h":
            title = _plain(b[2])
        elif b[0] == "table":
            sheets.append((title, b[1]))
    if not sheets:
        lines = [[_plain(x)] for b in blocks for x in ([b[2]] if b[0] == "h" else [b[1]] if b[0] == "p" else b[1] if b[0] in ("ul", "ol") else [])]
        sheets.append(("Texto", lines or [[""]]))
    names: list[str] = []
    for name, _ in sheets:
        base = re.sub(r"[\[\]:*?/\\]", " ", name).strip()[:28] or "Aba"
        candidate, n = base, 2
        while candidate in names:
            candidate, n = f"{base} {n}", n + 1
        names.append(candidate)
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                               '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                               '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                               + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                                         for i in range(1, len(sheets) + 1)) + "</Types>",
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                           + "".join(f'<sheet name="{_x(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1)) + "</sheets></workbook>",
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                      + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                                                for i in range(1, len(sheets) + 1))
                                      + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                         '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
                         '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                         '<fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F7"/><bgColor indexed="64"/></patternFill></fill></fills>'
                         '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
                         '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                         '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                         '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs>'
                         '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
    }
    for i, (_, rows) in enumerate(sheets, 1):
        files[f"xl/worksheets/sheet{i}.xml"] = _sheet_xml(rows)
    return _zip(files)


def _zip(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buffer.getvalue()


def to_csv(markdown: str) -> str:
    tables = [b[1] for b in parse(markdown) if b[0] == "table"]
    if not tables:
        raise ValueError("Não há tabela no conteúdo: para .csv escreva uma tabela Markdown (| coluna | coluna |).")
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")  # ; abre direto no Excel em português
    for row in tables[0]:
        writer.writerow([_plain(c) for c in row])
    return "﻿" + out.getvalue()


# ------------------------------------------------------------------ entrada única
def save(path: str, markdown: str) -> str:
    """Grava `markdown` no formato do arquivo e devolve uma frase de confirmação."""
    target = Path(path).expanduser()
    suffix = target.suffix.lower()
    if suffix not in FORMATS:
        raise ValueError(f"Formato não suportado: {suffix or '(sem extensão)'}. Use {', '.join(FORMATS)}.")
    if not markdown.strip():
        raise ValueError("O conteúdo está vazio.")
    target.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".docx":
        target.write_bytes(to_docx(markdown))
    elif suffix == ".xlsx":
        target.write_bytes(to_xlsx(markdown))
    elif suffix == ".html":
        target.write_text(to_html(markdown), encoding="utf-8")
    elif suffix == ".csv":
        target.write_text(to_csv(markdown), encoding="utf-8")
    else:
        target.write_text(markdown, encoding="utf-8")
    return f"Relatório salvo em {target} ({suffix[1:].upper()}, {target.stat().st_size} bytes)."
