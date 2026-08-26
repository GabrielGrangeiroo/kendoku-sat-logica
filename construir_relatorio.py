"""Constroi o relatorio editavel do trabalho em formato DOCX."""

import csv
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from kendoku import allowed_tuples, make_instance


ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "relatorio"
ASSET_DIR = REPORT_DIR / "assets"
OUTPUT = REPORT_DIR / "Relatorio_Kendoku_SAT.docx"

NAVY = RGBColor(31, 77, 120)
BLUE = RGBColor(46, 116, 181)
GRAY = RGBColor(89, 89, 89)
LIGHT = "F4F6F9"
TABLE_FILL = "E8EEF5"
GOLD = RGBColor(151, 113, 36)


def font_path(bold=False):
    candidates = [
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
    ]
    return next((str(path) for path in candidates if path.exists()), None)


def create_board_figure(path: Path) -> None:
    size = 4
    instance = make_instance(size)
    cell = 120
    margin = 58
    image = Image.new("RGB", (cell * size + margin * 2, cell * size + margin * 2), "white")
    draw = ImageDraw.Draw(image)
    label_font = ImageFont.truetype(font_path(False), 22) if font_path(False) else ImageFont.load_default()
    value_font = ImageFont.truetype(font_path(True), 42) if font_path(True) else ImageFont.load_default()

    for index in range(size + 1):
        width = 4 if index in (0, size) else 1
        position = margin + index * cell
        draw.line((margin, position, margin + size * cell, position), fill="#1F2937", width=width)
        draw.line((position, margin, position, margin + size * cell), fill="#1F2937", width=width)

    solution = [[(row + column) % size + 1 for column in range(size)] for row in range(size)]
    for cage in instance.cages:
        row, column = cage.cells[0]
        draw.text((margin + column * cell + 8, margin + row * cell + 6), f"{cage.target}{cage.operation}", fill="#1F4D78", font=label_font)
        for row, column in cage.cells:
            text = str(solution[row][column])
            box = draw.textbbox((0, 0), text, font=value_font)
            x = margin + column * cell + (cell - (box[2] - box[0])) / 2
            y = margin + row * cell + 47
            draw.text((x, y), text, fill="#111827", font=value_font)

    image.save(path)


def create_growth_figure(path: Path, rows: list[dict[str, str]]) -> None:
    width, height = 1100, 620
    left, right, top, bottom = 110, 70, 55, 95
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    normal = ImageFont.truetype(font_path(False), 24) if font_path(False) else ImageFont.load_default()
    bold = ImageFont.truetype(font_path(True), 26) if font_path(True) else ImageFont.load_default()
    max_value = max(int(row["clausulas"]) for row in rows)
    plot_height = height - top - bottom
    plot_width = width - left - right

    draw.line((left, top, left, height - bottom), fill="#374151", width=2)
    draw.line((left, height - bottom, width - right, height - bottom), fill="#374151", width=2)
    for tick in range(0, 4001, 1000):
        y = height - bottom - tick / 4000 * plot_height
        draw.line((left, y, width - right, y), fill="#E5E7EB", width=1)
        draw.text((20, y - 13), str(tick), fill="#4B5563", font=normal)

    group_width = plot_width / len(rows)
    for index, row in enumerate(rows):
        center = left + group_width * (index + 0.5)
        variable_height = int(row["variaveis"]) / max_value * plot_height
        clause_height = int(row["clausulas"]) / max_value * plot_height
        draw.rectangle((center - 48, height - bottom - variable_height, center - 6, height - bottom), fill="#2E74B5")
        draw.rectangle((center + 6, height - bottom - clause_height, center + 48, height - bottom), fill="#974F0C")
        draw.text((center - 10, height - bottom + 18), row["N"], fill="#111827", font=bold)

    draw.rectangle((700, 25, 730, 50), fill="#2E74B5")
    draw.text((740, 23), "Variaveis", fill="#111827", font=normal)
    draw.rectangle((865, 25, 895, 50), fill="#974F0C")
    draw.text((905, 23), "Clausulas", fill="#111827", font=normal)
    draw.text((width / 2 - 135, height - 45), "Ordem N do tabuleiro", fill="#111827", font=normal)
    image.save(path)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        element = margins.find(qn(f"w:{name}"))
        if element is None:
            element = OxmlElement(f"w:{name}")
            margins.append(element)
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths):
    total = sum(widths)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    tbl_w.set(qn("w:w"), str(total))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for index, cell in enumerate(row.cells):
            tc_w = cell._tc.get_or_add_tcPr().get_or_add_tcW()
            tc_w.set(qn("w:w"), str(widths[index]))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    element = OxmlElement("w:tblHeader")
    element.set(qn("w:val"), "true")
    tr_pr.append(element)


def set_font(run, name="Calibri", size=11, color=None, bold=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def configure_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.333

    settings = {
        "Title": (30, NAVY, 0, 8),
        "Subtitle": (15, GRAY, 0, 8),
        "Heading 1": (16, BLUE, 18, 10),
        "Heading 2": (13, BLUE, 12, 6),
        "Heading 3": (12, NAVY, 8, 4),
    }
    for name, (size, color, before, after) in settings.items():
        style = styles[name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        style = styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(11)
        style.paragraph_format.left_indent = Inches(0.375)
        style.paragraph_format.first_line_indent = Inches(-0.194)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.208


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.left_indent = Inches(0)
    paragraph.paragraph_format.right_indent = Inches(0)
    paragraph.paragraph_format.first_line_indent = Inches(0)
    run = paragraph.add_run("Pagina ")
    set_font(run, size=9, color=GRAY)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def add_body(doc, text, bold_prefix=None):
    paragraph = doc.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        first = paragraph.add_run(bold_prefix)
        set_font(first, bold=True)
        rest = paragraph.add_run(text[len(bold_prefix) :])
        set_font(rest)
    else:
        run = paragraph.add_run(text)
        set_font(run)
    return paragraph


def add_formula(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(text)
    set_font(run, name="Cambria Math", size=11.5, color=NAVY, italic=True)
    return paragraph


def add_code(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9360])
    shade_cell(table.cell(0, 0), LIGHT)
    paragraph = table.cell(0, 0).paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_after = Pt(0)
    for index, line in enumerate(lines):
        run = paragraph.add_run(line + ("\n" if index < len(lines) - 1 else ""))
        set_font(run, name="Consolas", size=8.5, color=RGBColor(31, 41, 55))
    return table


def add_caption(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(text)
    set_font(run, size=9, color=GRAY, italic=True)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = header
        shade_cell(cell, TABLE_FILL)
        for run in cell.paragraphs[0].runs:
            set_font(run, size=9.5, color=NAVY, bold=True)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    repeat_header(table.rows[0])

    for row_data in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row_data):
            cells[index].text = str(value)
            for run in cells[index].paragraphs[0].runs:
                set_font(run, size=9.5)
            if index == 0 or str(value) in ("SAT", "UNSAT"):
                cells[index].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_table_geometry(table, widths)
    return table


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def build_document() -> None:
    REPORT_DIR.mkdir(exist_ok=True)
    ASSET_DIR.mkdir(exist_ok=True)
    board_path = ASSET_DIR / "kendoku_4x4.png"
    chart_path = ASSET_DIR / "crescimento.png"
    create_board_figure(board_path)

    with open(ROOT / "resultados" / "experimentos.csv", encoding="utf-8") as stream:
        experiment_rows = list(csv.DictReader(stream))
    with open(ROOT / "resultados" / "experimentos_oficiais.csv", encoding="utf-8") as stream:
        official_rows = list(csv.DictReader(stream))
    create_growth_figure(chart_path, experiment_rows)

    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = True
    configure_styles(doc)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_font(header.add_run("UFCA | Logica para Ciencia da Computacao"), size=9, color=GRAY)
    add_page_number(section.footer.paragraphs[0])

    # Capa no padrao editorial_cover.
    doc.add_paragraph().paragraph_format.space_after = Pt(92)
    kicker = doc.add_paragraph()
    kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(kicker.add_run("TRABALHO DE FORMALIZACAO EM SAT"), size=10, color=GOLD, bold=True)
    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Kendoku em Logica Proposicional e SAT")
    subtitle = doc.add_paragraph(style="Subtitle")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Modelagem, geracao DIMACS e verificacao experimental")
    doc.add_paragraph().paragraph_format.space_after = Pt(75)
    metadata = [
        "Universidade Federal do Cariri - UFCA",
        "Ciencia da Computacao",
        "Disciplina: Logica para Ciencia da Computacao",
        "Professor: Luis Henrique Bustamante",
        "Integrantes: Gabriel Alexandre Grangeiro e Isaías Moniz da Costa Fernandes",
        "Juazeiro do Norte - CE | 2026",
    ]
    for index, text in enumerate(metadata):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(paragraph.add_run(text), size=11 if index < 4 else 10.5, color=NAVY if index < 4 else GRAY, bold=index == 0)

    page_break(doc)
    doc.add_heading("Resumo", level=1)
    add_body(doc, "Este trabalho apresenta uma formalizacao do puzzle Kendoku em Logica Proposicional, convertida para a Forma Normal Conjuntiva (FNC) e para o formato DIMACS. A codificacao usa variaveis one-hot para representar o valor de cada celula e variaveis auxiliares para selecionar combinacoes aritmeticas validas nas gaiolas. Foi implementado um gerador parametrizado pela ordem N, um decodificador de modelos SAT e um conjunto de testes automaticos. Cinco instancias, de 3x3 a 7x7, foram geradas e validadas. Os resultados mostram crescimento de 36 para 469 variaveis e de 129 para 3.507 clausulas, mantendo todas as instancias satisfativeis.")
    keywords = doc.add_paragraph()
    set_font(keywords.add_run("Palavras-chave: "), bold=True)
    set_font(keywords.add_run("logica proposicional; SAT; FNC; DIMACS; Kendoku; KenKen."))

    doc.add_heading("1 Introducao", level=1)
    add_body(doc, "Kendoku, tambem conhecido como KenKen, e um puzzle de preenchimento de grade. Em um tabuleiro N x N, cada celula recebe um valor entre 1 e N. Nenhum valor pode se repetir em uma linha ou coluna. Alem dessas restricoes semelhantes as de um quadrado latino, o tabuleiro e dividido em gaiolas. Cada gaiola informa uma operacao aritmetica e um alvo que devem ser obtidos pelos valores de suas celulas.")
    add_body(doc, "O problema e interessante do ponto de vista computacional porque combina restricoes globais de permutacao com restricoes locais de aritmetica. Essa estrutura permite separar a formula em familias de clausulas, analisar o tamanho da codificacao e observar como um SAT solver explora as implicacoes entre as regras.")
    add_body(doc, "O objetivo deste projeto e construir uma traducao correta e verificavel para SAT. O programa recebe N pela linha de comando, cria uma instancia deterministica, gera sua FNC em DIMACS e permite reconstruir o tabuleiro a partir do modelo retornado pelo solver.")

    doc.add_heading("1.1 Instancias adotadas", level=2)
    add_body(doc, "Para tornar os experimentos reproduziveis, cada instancia parte do quadrado latino ciclico s(i,j) = ((i+j) mod N)+1. As celulas de cada linha sao agrupadas em pares horizontais; quando N e impar, a ultima celula da linha forma uma gaiola unitaria. As operacoes +, multiplicacao, subtracao e divisao sao alternadas de forma deterministica. Essa construcao garante ao menos uma solucao conhecida, mas o gerador SAT nao recebe a solucao: ele recebe apenas as gaiolas e suas metas.")
    picture = doc.add_picture(str(board_path), width=Inches(3.65))
    picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, "Figura 1 - Exemplo de instancia Kendoku 4x4 e uma solucao valida.")

    doc.add_heading("2 Formalizacao em Logica Proposicional", level=1)
    doc.add_heading("2.1 Variaveis principais", level=2)
    add_body(doc, "Seja N a ordem do tabuleiro. Para 0 <= i,j < N e 1 <= v <= N, define-se a variavel proposicional x(i,j,v). Ela e verdadeira se, e somente se, a celula da linha i e coluna j recebe o valor v.")
    add_formula(doc, "x(i,j,v)  ->  id(i,j,v) = (iN + j)N + v")
    add_body(doc, "A numeracao inicia em 1, como exige DIMACS. Existem N^3 variaveis principais. Por exemplo, quando N=4, x(0,0,1) recebe o identificador 1 e x(3,3,4) recebe o identificador 64.")

    doc.add_heading("2.2 Exatamente um valor por celula", level=2)
    add_body(doc, "Para cada celula (i,j), uma clausula afirma que ao menos um valor deve ser escolhido:")
    add_formula(doc, "x(i,j,1) OR x(i,j,2) OR ... OR x(i,j,N)")
    add_body(doc, "Para impedir dois valores simultaneos, adiciona-se uma clausula binaria para cada par 1 <= v < w <= N:")
    add_formula(doc, "NOT x(i,j,v) OR NOT x(i,j,w)")
    add_body(doc, "As duas familias em conjunto sao necessarias e suficientes para que cada celula tenha exatamente um valor.")

    doc.add_heading("2.3 Unicidade nas linhas", level=2)
    add_body(doc, "Para cada linha i e valor v, exige-se que v apareca em ao menos uma coluna e em no maximo uma coluna. A parte positiva e:")
    add_formula(doc, "x(i,0,v) OR x(i,1,v) OR ... OR x(i,N-1,v)")
    add_body(doc, "Para todo par de colunas j < k, a restricao negativa e:")
    add_formula(doc, "NOT x(i,j,v) OR NOT x(i,k,v)")

    doc.add_heading("2.4 Unicidade nas colunas", level=2)
    add_body(doc, "A mesma estrutura e aplicada as colunas. Para cada coluna j e valor v, inclui-se uma clausula positiva e clausulas binarias para todo par de linhas i < k:")
    add_formula(doc, "(OR sobre i de x(i,j,v))  AND  (AND sobre i<k de (NOT x(i,j,v) OR NOT x(k,j,v)))")

    doc.add_heading("2.5 Restricoes aritmeticas das gaiolas", level=2)
    add_body(doc, "Para cada gaiola c, seja A(c) o conjunto de tuplas de valores que satisfazem a operacao e o alvo da gaiola. Para uma soma 3+ em duas celulas de um tabuleiro 4x4, por exemplo, A(c) = {(1,2),(2,1)}.")
    add_body(doc, "Para cada tupla t pertencente a A(c), cria-se uma variavel auxiliar y(c,t), interpretada como 'a gaiola c usa a tupla t'. Ao menos uma tupla valida deve ser selecionada:")
    add_formula(doc, "OR sobre t em A(c) de y(c,t)")
    add_body(doc, "Se y(c,t) for verdadeira, cada celula da gaiola deve receber o valor indicado pela tupla. Para a posicao p da gaiola, inclui-se:")
    add_formula(doc, "NOT y(c,t) OR x(celula(c,p), t[p])")
    add_body(doc, "Nao e necessario adicionar uma familia explicita 'no maximo uma tupla'. Duas tuplas distintas diferem em pelo menos uma posicao; se ambas fossem selecionadas, suas implicacoes atribuiriam dois valores a mesma celula, contradizendo a familia de exatamente um valor. Assim, a codificacao permanece menor sem perder correcao.")

    doc.add_heading("2.6 Necessidade e suficiencia", level=2)
    add_body(doc, "Se uma atribuicao satisfaz a formula, as clausulas das celulas definem um unico valor em cada posicao. As clausulas de linha e coluna formam permutacoes de 1 a N. Por fim, cada gaiola seleciona ao menos uma tupla permitida, e as implicacoes obrigam seus valores; logo, o tabuleiro satisfaz todas as regras do Kendoku. No sentido inverso, qualquer solucao do puzzle define as variaveis x verdadeiras correspondentes. Para cada gaiola, seleciona-se a variavel y da tupla observada. Todas as clausulas ficam satisfeitas. Portanto, a formula e satisfativel se, e somente se, a instancia possui solucao.")

    doc.add_heading("2.7 Contagem de variaveis e clausulas", level=2)
    add_body(doc, "Se a gaiola c possui k(c) celulas e a(c)=|A(c)| tuplas validas, a contagem total de variaveis e:")
    add_formula(doc, "V(N) = N^3 + SUMA_c a(c)")
    add_body(doc, "Cada grupo exactly-one com N literais produz 1 + C(N,2) clausulas. Existem N^2 grupos para celulas, N^2 para linhas/valores e N^2 para colunas/valores. As gaiolas acrescentam uma clausula de selecao e k(c)a(c) implicacoes. Portanto:")
    add_formula(doc, "C(N) = 3N^2[1 + C(N,2)] + SUMA_c [1 + k(c)a(c)]")
    count_rows = []
    for row in experiment_rows:
        size = int(row["N"])
        instance = make_instance(size)
        allowed = sum(len(allowed_tuples(size, cage)) for cage in instance.cages)
        count_rows.append((size, len(instance.cages), allowed, size**3, row["variaveis"], row["clausulas"]))
    add_table(doc, ["N", "Gaiolas", "Tuplas validas", "Vars. x", "Vars. totais", "Clausulas"], count_rows, [720, 1200, 1800, 1300, 1700, 2640])
    add_caption(doc, "Tabela 1 - Contagem exata das instancias geradas.")

    doc.add_heading("3 Implementacao", level=1)
    add_body(doc, "A implementacao foi escrita em Python e usa somente a biblioteca padrao. O modulo kendoku.py concentra a definicao das gaiolas, a enumeracao de tuplas e a codificacao. O arquivo gerador.py fornece a interface solicitada e escreve exclusivamente o DIMACS na saida padrao.")

    doc.add_heading("3.1 Mapeamento e geracao das clausulas", level=2)
    add_code(doc, [
        "def primary_variable(size, row, column, value):",
        "    return (row * size + column) * size + value",
        "",
        "def _exactly_one(clauses, variables):",
        "    clauses.append(variables)",
        "    for i, left in enumerate(variables):",
        "        for right in variables[i + 1:]:",
        "            clauses.append([-left, -right])",
    ])
    add_body(doc, "As clausulas sao armazenadas em uma lista antes da impressao. Dessa maneira, o cabecalho p cnf N M usa len(clauses), evitando divergencia entre o numero declarado e o conteudo efetivamente gerado.")

    doc.add_heading("3.2 Enumeracao das tuplas", level=2)
    add_code(doc, [
        "def allowed_tuples(size, cage):",
        "    domain = range(1, size + 1)",
        "    return [values for values in product(domain, repeat=len(cage.cells))",
        "            if operation_holds(cage.operation, cage.target, values)]",
    ])
    add_body(doc, "A abordagem e simples e adequada porque as gaiolas geradas possuem no maximo duas celulas. Para gaiolas grandes, a enumeracao poderia crescer exponencialmente em k(c), exigindo uma codificacao aritmetica diferente.")

    doc.add_heading("3.3 Interface e reconstrucao", level=2)
    add_code(doc, [
        "python gerador.py 4 > kendoku_4.cnf",
        "cadical kendoku_4.cnf > modelo_4.txt",
        "python decodificador.py 4 modelo_4.txt",
    ])
    add_body(doc, "O decodificador le os literais positivos x(i,j,v), monta a grade e valida novamente linhas, colunas e gaiolas. Essa verificacao posterior reduz o risco de aceitar uma saida incompleta ou um modelo associado a outra instancia.")

    doc.add_heading("3.4 Organizacao e testes", level=2)
    add_body(doc, "Os testes automatizados verificam tres propriedades: cada celula pertence a exatamente uma gaiola; o cabecalho DIMACS coincide com o numero real de clausulas; e as cinco instancias sao SAT e reconstruidas como tabuleiros validos. O codigo, as instancias e os resultados estao disponiveis em https://github.com/GabrielGrangeiroo/kendoku-sat-logica.")

    doc.add_heading("4 Experimentacao", level=1)
    doc.add_heading("4.1 Ambiente e procedimento", level=2)
    add_body(doc, "Os experimentos oficiais foram executados em 26 de agosto de 2026 em um computador com processador Intel Core i5-13420H, Windows e Ubuntu no WSL 2. Utilizou-se o CaDiCaL 3.0.1, compilado com g++ e otimizacao -O3. O script executar_solver.py gerou cada CNF, chamou o solver, salvou o modelo e registrou as estatisticas. A coluna de tempo usa o tempo real desde a inicializacao informado pelo proprio CaDiCaL, excluindo a inicializacao externa do WSL. A precisao apresentada pelo solver e de centesimos de segundo.")
    experiment_table = [
        (row["N"], row["variaveis"], row["clausulas"], row["resultado"], row["tempo_real_solver_s"])
        for row in official_rows
    ]
    add_table(doc, ["N", "Variaveis", "Clausulas", "Resultado", "Tempo CaDiCaL (s)"], experiment_table, [720, 1500, 1800, 1500, 3840])
    add_caption(doc, "Tabela 2 - Resultados oficiais obtidos com o CaDiCaL 3.0.1.")

    picture = doc.add_picture(str(chart_path), width=Inches(5.2))
    picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, "Figura 2 - Crescimento das variaveis e clausulas entre N=3 e N=7.")

    doc.add_heading("4.2 Solucao reconstruida", level=2)
    add_body(doc, "Para N=4, o modelo produzido foi reconstruido como o tabuleiro abaixo. Cada linha e coluna contem os valores de 1 a 4 exatamente uma vez e todas as metas aritmeticas sao satisfeitas.")
    add_code(doc, ["2 1 4 3", "3 2 1 4", "4 3 2 1", "1 4 3 2"])

    doc.add_heading("5 Analise e Conclusao", level=1)
    doc.add_heading("5.1 Comportamento observado", level=2)
    add_body(doc, "Todas as cinco instancias foram classificadas como SAT, o que era esperado pela construcao a partir de um quadrado latino. O numero de clausulas cresceu mais rapidamente que o numero de variaveis. De N=3 para N=7, as variaveis aumentaram aproximadamente 13 vezes, enquanto as clausulas aumentaram cerca de 27 vezes. O principal motivo e a codificacao por pares das restricoes exactly-one.")
    add_body(doc, "Mesmo com esse crescimento, as instancias permaneceram pequenas: o CaDiCaL informou tempos reais entre 0,01 e 0,03 segundo. Nao houve tendencia monotonicamente crescente, pois todas as medicoes ficaram proximas da resolucao temporal de 0,01 segundo e pequenas variacoes de inicializacao e entrada/saida dominam nessa escala. Portanto, os resultados sustentam que a formulacao e tratavel nesses tamanhos, mas nao permitem inferir uma lei precisa de crescimento do tempo.")

    doc.add_heading("5.2 Eficiencia e alternativas", level=2)
    add_body(doc, "A codificacao pairwise foi escolhida por sua transparencia. Cada restricao 'no maximo um' e visivel como clausulas binarias, o que facilita a demonstracao de correcao e a depuracao. O custo e C(N,2) clausulas por grupo. Como existem 3N^2 grupos, essa parte possui ordem O(N^4).")
    add_body(doc, "Uma alternativa e a codificacao sequencial de Sinz para at-most-one, que usa variaveis auxiliares e apenas O(N) clausulas por grupo. Ela reduziria o total assintotico dessa parte para O(N^3), mas aumentaria a quantidade de variaveis e tornaria o gerador menos imediato. Outra alternativa para as gaiolas e proibir diretamente cada tupla invalida. Para alvos restritivos, selecionar tuplas validas costuma gerar menos clausulas; para alvos com muitas combinacoes permitidas, a comparacao pode se inverter.")
    add_body(doc, "Tambem seria possivel codificar somas e produtos por circuitos booleanos seguidos de transformacao de Tseitin. Essa estrategia e mais apropriada para gaiolas grandes, mas adicionaria complexidade que nao e necessaria nas instancias deste trabalho.")

    doc.add_heading("5.3 Limitacoes", level=2)
    add_body(doc, "As instancias foram construidas para serem satisfativeis e usam gaiolas horizontais de ate duas celulas. Portanto, os experimentos avaliam o crescimento da codificacao e a reconstrucao do modelo, mas nao exploram casos UNSAT ou gaiolas grandes. Uma extensao natural seria alterar uma meta aritmetica para criar uma instancia impossivel e comparar o tempo para provar UNSAT.")

    doc.add_heading("5.4 Conclusao", level=2)
    add_body(doc, "A formalizacao proposta estabelece equivalencia entre solucoes do Kendoku e modelos da formula CNF. O gerador parametrizado produz cabecalhos DIMACS consistentes, o decodificador reconstrui e valida os tabuleiros e os testes cobrem as propriedades centrais. A experiencia evidencia como restricoes de permutacao e aritmetica podem ser decompostas em familias pequenas de clausulas e resolvidas por uma ferramenta SAT generica.")

    doc.add_heading("Pendencias antes da entrega", level=2)
    for item in [
        "Garantir que o historico Git contenha contribuicoes reais dos dois integrantes.",
        "Revisar o texto final e preparar a apresentacao de 20 minutos.",
    ]:
        paragraph = doc.add_paragraph(style="List Bullet")
        set_font(paragraph.add_run(item))

    doc.add_heading("Referencias", level=1)
    references = [
        "[1] BUSTAMANTE, Luis Henrique. Trabalho de Formalizacao em SAT: Modelagem de Problemas Computacionais em Logica Proposicional e SAT Solvers. UFCA, 2026.",
        "[2] BUSTAMANTE, Luis Henrique. Problemas para Formalizacao em Logica Proposicional e SAT. UFCA, 2026.",
        "[3] BIERE, Armin; HEULE, Marijn; VAN MAAREN, Hans; WALSH, Toby (org.). Handbook of Satisfiability. 2. ed. IOS Press, 2021.",
        "[4] TSEITIN, G. S. On the complexity of derivation in propositional calculus. Studies in Constructive Mathematics and Mathematical Logic, 1968.",
        "[5] CaDiCaL SAT Solver, versao 3.0.1. Repositorio oficial: https://github.com/arminbiere/cadical. Acesso em 26 ago. 2026.",
    ]
    for reference in references:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        set_font(paragraph.add_run(reference), size=10)

    doc.add_heading("Apendice A - Comandos de reproducao", level=1)
    add_code(doc, [
        "python -m unittest discover -v",
        "python experimentos.py",
        "python executar_solver.py /home/gabriel/cadical/build/cadical --wsl",
        "python decodificador.py 7 resultados/modelos/kendoku_7_oficial.txt",
    ])
    add_body(doc, "O codigo-fonte completo nao foi copiado para o relatorio, pois deve ser entregue separadamente no repositorio. Os trechos da Secao 3 registram apenas as decisoes de implementacao mais relevantes.")

    doc.core_properties.title = "Kendoku em Logica Proposicional e SAT"
    doc.core_properties.subject = "Trabalho de Formalizacao em SAT"
    doc.core_properties.author = "Gabriel Alexandre Grangeiro; Isaías Moniz da Costa Fernandes"
    doc.core_properties.keywords = "Kendoku, SAT, FNC, DIMACS"
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build_document()
