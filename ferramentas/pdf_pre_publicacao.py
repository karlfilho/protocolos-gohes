"""PDF de revisão de um protocolo em pré-publicação.

Pega a prévia do protocolo (_previa/*.pdf, gerada do DOCX pela skill protocolo-go-hes), põe na frente
uma página de aviso (em revisão, prazo para opiniões, onde mandar) e a marca d'água "PRÉ-PUBLICAÇÃO"
em todas as páginas.

    uv run --with pypdf --with reportlab python ferramentas/pdf_pre_publicacao.py \\
        "<prévia.pdf>" "<saída.pdf>" --titulo "Hemorragia pós-parto" --assunto "<assunto>" \\
        --revisao 000 --divulgado 17/12/2026 --prazo 16/01/2027 --url <página> --contato <e-mail>
"""
import argparse
import io

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Frame, Paragraph

MARCA = 'PRÉ-PUBLICAÇÃO'


def marca_dagua(w, h):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    c.saveState()
    c.setFillColor(Color(0.75, 0.38, 0.30, alpha=0.16))
    c.translate(w / 2, h / 2)
    c.rotate(54)
    tam = min(w, h) * 0.13
    c.setFont('Helvetica-Bold', tam)
    c.drawCentredString(0, -tam / 3, MARCA)
    c.restoreState()
    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


def pagina_aviso(w, h, a):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    m = 2.2 * 72 / 2.54                                         # margem de 2,2 cm
    c.setFillColor(HexColor('#d08770'))
    c.rect(0, h - 1.1 * 72 / 2.54, w, 1.1 * 72 / 2.54, stroke=0, fill=1)
    c.setFillColor(HexColor('#ffffff'))
    c.setFont('Helvetica-Bold', 11)
    c.drawString(m, h - 0.72 * 72 / 2.54, 'VERSÃO PARA REVISÃO DA EQUIPE · NÃO ESTÁ EM VIGOR')

    base = ParagraphStyle('b', fontName='Helvetica', fontSize=11.5, leading=16.5,
                          textColor=HexColor('#2e3440'), spaceAfter=10)
    tit = ParagraphStyle('t', parent=base, fontName='Helvetica-Bold', fontSize=24, leading=29,
                         spaceAfter=6)
    sub = ParagraphStyle('s', parent=base, fontSize=12.5, textColor=HexColor('#4c566a'), spaceAfter=22)
    cab = ParagraphStyle('c', parent=base, fontName='Helvetica-Bold', fontSize=13, spaceBefore=10,
                         spaceAfter=6, textColor=HexColor('#bf616a'))
    prazo = ParagraphStyle('p', parent=base, fontSize=13, leading=19, backColor=HexColor('#fbefe9'),
                           borderColor=HexColor('#d08770'), borderWidth=1, borderPadding=10,
                           spaceBefore=12, spaceAfter=24)
    rod = ParagraphStyle('r', parent=base, fontSize=9.5, leading=13, textColor=HexColor('#4c566a'))

    corpo = [
        Paragraph(a.titulo, tit),
        Paragraph(f'{a.assunto} · revisão {a.revisao}', sub),
        Paragraph('Pré-publicação: este protocolo ainda não está em vigor', cab),
        Paragraph('Este documento está em revisão pela equipe da Coordenação Médica de Tocoginecologia '
                  'do Hospital Estadual de Sumaré e <b>não deve orientar condutas</b>. Os trechos grifados '
                  'são pontos ainda em discussão. Todas as páginas levam a marca '
                  f'"{MARCA}".', base),
        Paragraph('Leia e mande a sua opinião: cada sugestão será considerada antes da versão final, que '
                  'será publicada como documento oficial.', base),
        Paragraph(f'<b>Prazo para opiniões: até {a.prazo}</b><br/>'
                  f'30 dias a partir da divulgação desta versão de revisão, em {a.divulgado}.', prazo),
        Paragraph('<b>Como mandar a sua opinião</b>', base),
        Paragraph(f'Pelo botão <b>Enviar minha opinião</b> na página do protocolo:<br/>'
                  f'<link href="{a.url}" color="#5e81ac">{a.url}</link>', base),
        Paragraph(f'ou por e-mail: <link href="mailto:{a.contato}" color="#5e81ac">{a.contato}</link>. '
                  'Indique o item do protocolo a que a opinião se refere.', base),
        Paragraph('Não inclua dados de pacientes.', base),
    ]
    f = Frame(m, m + 40, w - 2 * m, h - 2 * m - 60, showBoundary=0, leftPadding=0, rightPadding=0)
    f.addFromList(corpo, c)
    Frame(m, m - 10, w - 2 * m, 50, showBoundary=0, leftPadding=0, rightPadding=0).addFromList(
        [Paragraph('Coordenação Médica de Tocoginecologia · Hospital Estadual de Sumaré', rod)], c)
    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('entrada')
    ap.add_argument('saida')
    for campo in ('titulo', 'assunto', 'revisao', 'divulgado', 'prazo', 'url', 'contato'):
        ap.add_argument('--' + campo, required=True)
    a = ap.parse_args()

    leitor = PdfReader(a.entrada)
    w = float(leitor.pages[0].mediabox.width)
    h = float(leitor.pages[0].mediabox.height)
    out = PdfWriter()
    out.add_page(pagina_aviso(w, h, a))
    for p in leitor.pages:
        out.add_page(p)
    for p in out.pages:                                     # anexada ao arquivo, a página aceita a sobreposição
        p.merge_page(marca_dagua(float(p.mediabox.width), float(p.mediabox.height)))
    out.add_metadata({'/Title': f'{a.titulo} · revisão {a.revisao} · PRÉ-PUBLICAÇÃO',
                      '/Author': 'Coordenação Médica de Tocoginecologia · HES'})
    with open(a.saida, 'wb') as fh:
        out.write(fh)
    print(f'ok: {a.saida} · {len(leitor.pages) + 1} páginas')


if __name__ == '__main__':
    main()
