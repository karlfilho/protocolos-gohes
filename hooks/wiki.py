"""Camada de wiki para o MkDocs: o site lê o cofre do Obsidian como ele é.

O que este hook faz (nada disso altera o conteúdo das páginas):
  [[Página]], [[Página|texto]], [[Página#Seção]]   → links (resolvidos pelo nome do arquivo ou aliases)
  ![[imagem.svg]], ![[imagem.png|400]]             → imagem (com largura opcional)
  ![[arquivo.pdf]]                                 → botão de download
  ![[video.mp4]]                                   → player de vídeo
  ![](https://youtu.be/…) / youtube.com/watch?v=… → vídeo do YouTube incorporado
  > [!warning] Título  (callouts do Obsidian)     → quadros coloridos do Material
  %% comentário %%                                 → removido do site
  <!-- lista: Pasta -->                            → índice automático das páginas da pasta
  front matter tipo: protocolo                     → cartão com código, revisão, PDF e relacionados
  fim de toda página                               → "Citado em": quem aponta para ela (backlinks)
  nomes de arquivo com espaço/acento               → URLs limpas (Perda gestacional precoce.md → perda-gestacional-precoce/)
  pasta "Para revisar/" (draft_docs)               → só no `mkdocs serve` local, com faixa "Em revisão";
                                                     fora do site e do git (.gitignore)
  <!-- referencias -->                             → lugar das notas de rodapé [^chave] (estilo Wikipedia)
  front matter tipo: artigo                        → linha "Publicado em / atualizado em / Autor"
  front matter historico: ["DD/MM/AAAA: o que mudou"] → seção "Histórico de atualizações" no fim do artigo
  <!-- acesso-rapido -->                           → atalhos para protocolos, calculadoras e fluxogramas
  <!-- novidades: N -->                            → as N entradas mais recentes de Novidades.md
  <!-- artigo-sugerido -->                         → artigo da Wiki sorteado a cada visita (javascripts/sugerido.js)
  fim de toda página publicada                     → link "Avisar erro nesta página" (e-mail já preenchido)
  ferramentas/fundamentacao.json                  → linha "Fundamentação" (artigos da Wiki) sob as seções do protocolo
  extra.agrupar_menu                               → junta seções pequenas numa aba só
  siglas dentro de títulos                         → sem o pontilhado de <abbr>
  fim do build                                     → sw.js (cache para uso sem rede)

Link para página que ainda não existe não quebra o build: vira texto com sublinhado
tracejado e aparece na lista "wikilinks pendentes" no fim do build.
"""
import hashlib
import html
import json
import logging
import os
import posixpath
import re
import unicodedata
from urllib.parse import quote, urlencode

from mkdocs.utils import meta as meta_util

log = logging.getLogger('mkdocs.hooks.wiki')

EXT_IMAGEM = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.avif'}
EXT_VIDEO = {'.mp4', '.webm', '.mov'}
WIKILINK = re.compile(r'(!?)\[\[([^\[\]\n]+?)\]\]')
CODIGO = re.compile(r'(^(?P<f>```|~~~).*?^(?P=f)[^\n]*$|`[^`\n]+`)', re.S | re.M)
YOUTUBE = re.compile(r'!\[([^\]]*)\]\((?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)([\w-]{11})[^)]*\)')
# ![[figura.svg]] seguido da legenda em negrito ("**Figura N – …**"): a legenda vira o texto alternativo
FIGURA_LEGENDA = re.compile(r'!\[\[([^\[\]|\n]+?\.(?:svg|png|jpe?g|gif|webp|avif))\]\](?=\s*\n(?:[ \t]*\n)*\*\*(Figura [^*\n]+)\*\*)', re.I)
LISTA = re.compile(r'<!--\s*lista:\s*(.+?)\s*-->')
ACESSO_RAPIDO = re.compile(r'<!--\s*acesso-rapido\s*-->')
NOVIDADES = re.compile(r'<!--\s*novidades:\s*(\d+)\s*-->')
SUGERIDO = re.compile(r'<!--\s*artigo-sugerido(\s*:\s*lateral)?\s*-->')
FERRAMENTAS = re.compile(r'<!--\s*ferramentas\s*-->')
ULTIMOS = re.compile(r'<!--\s*ultimos-artigos:\s*(\d+)\s*-->')
PAGINAS_DE_APOIO = ('Wiki/Categorias.md', 'Wiki/Siglas.md')     # ficam à parte da lista de artigos
TITULO_HTML = re.compile(r'(<h[1-6][^>]*>)(.*?)(</h[1-6]>)', re.S)
ABBR = re.compile(r'<abbr[^>]*>(.*?)</abbr>', re.S)
COMENTARIO = re.compile(r'%%.*?%%', re.S)

paginas = {}        # chave minúscula (nome, alias, caminho) -> File
arquivos = {}       # nome minúsculo do anexo -> File
metas = {}          # src_uri -> front matter
citado_por = {}     # src_uri alvo -> {src_uri origem}
pendentes = {}      # texto do link -> {páginas}
siglas = {}         # SIGLA -> significado (tabela de Wiki/Siglas.md) → dica ao passar o mouse
slugify_titulo = None
servindo = False    # mkdocs serve (prévia local) mostra a pasta "Para revisar"
REVISAO = 'Para revisar'
FUNDAMENTACAO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             'ferramentas', 'fundamentacao.json')
fundamentos = {}    # protocolo -> {título da seção, sem o número -> [artigos]}


# ------------------------------------------------------------------ utilidades
def slug(texto):
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-') or 'pagina'


def slug_caminho(src_uri):
    partes = src_uri.split('/')
    *pastas, nome = partes
    raiz, ext = posixpath.splitext(nome)
    return '/'.join([slug(p) for p in pastas] + [slug(raiz) + ext.lower()])


def titulo(f):
    m = metas.get(f.src_uri, {})
    if m.get('title'):
        return m['title']
    raiz = posixpath.splitext(posixpath.basename(f.src_uri))[0]
    if raiz == 'index':
        pasta = posixpath.dirname(f.src_uri)
        return posixpath.basename(pasta) if pasta else 'Início'
    return raiz


def proteger_codigo(md, funcao):
    """Aplica `funcao` só fora de blocos e trechos de código."""
    partes, ultimo = [], 0
    for m in CODIGO.finditer(md):
        partes.append(funcao(md[ultimo:m.start()]))
        partes.append(m.group(0))
        ultimo = m.end()
    partes.append(funcao(md[ultimo:]))
    return ''.join(partes)


def separar(alvo):
    """'Página#Seção|texto' -> ('Página', 'Seção', 'texto'); aceita '\\|' (link dentro de tabela)."""
    alvo, _, texto = alvo.replace('\\|', '|').partition('|')
    alvo, _, secao = alvo.partition('#')
    return alvo.strip(), secao.strip(), texto.strip()


def resolver_pagina(nome):
    chave = nome.lower().removesuffix('.md')
    return paginas.get(chave)


def link_relativo(origem, destino):
    rel = posixpath.relpath(destino.src_uri, posixpath.dirname(origem.src_uri) or '.')
    return quote(rel, safe='/#.-_~')


# ------------------------------------------------------------------ eventos
def on_startup(command, dirty):
    global servindo
    servindo = command == 'serve'


config_site = {}


def on_config(config):
    global slugify_titulo, config_site
    config_site = config
    toc = config['mdx_configs'].get('toc', {})
    slugify_titulo = toc.get('slugify')
    if slugify_titulo is None:
        from markdown.extensions.toc import slugify as slugify_titulo  # noqa: F811
    return config


def on_files(files, config):
    paginas.clear(); arquivos.clear(); metas.clear(); citado_por.clear(); pendentes.clear(); siglas.clear()
    duplicados = set()
    docs = config['docs_dir']
    for f in files:
        if f.src_dir != docs:
            continue
        if f.inclusion.is_excluded() and not (servindo and f.inclusion.is_in_serve()):
            continue                                    # rascunho fora do build do site
        if f.is_documentation_page():
            _, m = meta_util.get_data(f.content_string)
            metas[f.src_uri] = m or {}
            if f.src_uri == 'Wiki/Siglas.md':
                for sg, sig in re.findall(r'^\| *([^|*\s][^|]*?) *\| *([^|]+?) *\|', f.content_string, re.M)[1:]:
                    if not sg.startswith('-'):
                        siglas[sg] = sig
            raiz = posixpath.splitext(f.src_uri)[0]
            chaves = {raiz.lower(), posixpath.basename(raiz).lower()}
            aliases = (m or {}).get('aliases') or []
            chaves |= {str(x).lower() for x in ([aliases] if isinstance(aliases, str) else aliases)}
            if posixpath.basename(raiz) == 'index':
                chaves.discard('index')
                if posixpath.dirname(raiz):
                    chaves.add(posixpath.dirname(raiz).lower())
            for c in chaves:
                if c in paginas and paginas[c] is not f:
                    duplicados.add(c)
                paginas[c] = f
        else:
            arquivos[posixpath.basename(f.src_uri).lower()] = f
        f.dest_uri = slug_caminho(f.dest_uri)
    for c in duplicados:
        log.warning(f'wiki: o nome "{c}" vale para mais de uma página; use o caminho completo no link')

    with open(FUNDAMENTACAO, encoding='utf-8') as arq:
        fundamentos.clear(); fundamentos.update(json.load(arq))

    # backlinks: quem cita quem
    for f in files:
        if f.src_uri not in metas:
            continue
        texto = COMENTARIO.sub('', CODIGO.sub('', f.content_string))
        for m in WIKILINK.finditer(texto):
            if m.group(1):
                continue
            nome, _, _ = separar(m.group(2))
            alvo = resolver_pagina(nome) if nome else None
            if alvo and alvo is not f:
                citado_por.setdefault(alvo.src_uri, set()).add(f.src_uri)
    for protocolo, secoes in fundamentos.items():
        origem = resolver_pagina(protocolo)
        for nome in {n for nomes in secoes.values() for n in nomes}:
            alvo = resolver_pagina(nome)
            if origem and alvo:
                citado_por.setdefault(alvo.src_uri, set()).add(origem.src_uri)
    return files


def on_nav(nav, config, files):
    ordem = config['extra'].get('ordem_menu', [])

    for item in nav.items:          # o MkDocs troca o hífen do nome da pasta por espaço ("Textos-padrão")
        if item.is_section:
            for filho in item.children:
                if getattr(filho, 'file', None) and filho.file.src_uri.endswith('index.md'):
                    t = metas.get(filho.file.src_uri, {}).get('title', '')
                    if t and t.replace('-', ' ') == item.title:
                        item.title = t

    for item in nav.items:                          # Ferramentas: lista em ordem alfabética no menu da esquerda
        if item.is_section and item.title == 'Ferramentas':
            idx = [c for c in item.children if getattr(c, 'file', None) and c.file.src_uri.endswith('index.md')]
            resto = sorted((c for c in item.children if c not in idx),
                           key=lambda c: chave_alfabetica(c.title or titulo(c.file)))
            item.children = idx + resto

    renomear = config['extra'].get('nome_menu') or {}
    for item in nav.items:                          # nome da aba diferente do nome da pasta
        if item.is_section and item.title in renomear:
            item.title = renomear[item.title]

    from mkdocs.structure.nav import Section
    for grupo, nomes in (config['extra'].get('agrupar_menu') or {}).items():
        membros = [i for n in nomes for i in nav.items if i.is_section and i.title == n]
        if len(membros) < 2:
            continue                # só agrupa quando todas as seções existem
        sec = Section(grupo, membros)
        for i in membros:
            i.parent = sec
        pos = nav.items.index(membros[0])
        nav.items = [i for i in nav.items if i not in membros]
        nav.items.insert(pos, sec)

    def posicao(item):
        nome = item.title if item.is_section else posixpath.splitext(item.file.src_uri)[0]
        return ordem.index(nome) if nome in ordem else len(ordem)
    nav.items.sort(key=posicao)
    # "Anterior/Próximo" no rodapé seguem a ordem final do menu
    from mkdocs.structure.nav import _add_previous_and_next_links, _get_by_type
    from mkdocs.structure.pages import Page
    nav.pages = _get_by_type(nav.items, Page)
    _add_previous_and_next_links(nav.pages)
    return nav


def on_page_markdown(markdown, page, config, files):
    f = page.file
    m = metas.get(f.src_uri, {})
    if m.get('tipo') == 'protocolo':
        markdown = fundamentacao(markdown, f, config)
    markdown = proteger_codigo(markdown, lambda t: transformar(t, f, files))
    topo = cartao_protocolo(m, f, config) if m.get('tipo') == 'protocolo' else ''
    em_revisao = f.src_uri.startswith(REVISAO + '/') and not f.src_uri.endswith('index.md')
    if m.get('tipo') == 'artigo':
        topo = linha_datas(m, em_revisao) + topo
    if em_revisao:
        topo = ('!!! danger "Em revisão — não publicado"\n'
                '    Esta página só aparece na prévia local. Vai ao site depois da sua aprovação.\n\n') + topo
    markdown = markdown.replace('<!-- referencias -->', '///Footnotes Go Here///')
    abrev = ''.join(f'\n*[{sg}]: {sig}' for sg, sig in siglas.items())
    aviso = '' if em_revisao or f.src_uri in ('index.md', 'Fale conosco.md') else avisar_erro(page, f, config)
    return (topo + markdown + historico(m, f, em_revisao) + rodape_backlinks(f, files) + aviso
            + ('\n' + abrev + '\n' if abrev else ''))


def fundamentacao(markdown, f, config):
    """Escreve, sob cada seção do protocolo, os artigos da Wiki que a fundamentam.

    O mapa fica em ferramentas/fundamentacao.json e não no protocolo.json, porque o documento oficial
    (DOCX/PDF Funcamp) não cita a Wiki: a linha só existe no site. Artigo em revisão só aparece na prévia."""
    secoes = fundamentos.get(titulo(f), {})
    rascunhos = os.path.join(config['docs_dir'], REVISAO)
    for secao, nomes in secoes.items():
        links = []
        for nome in nomes:
            alvo = resolver_pagina(nome)
            if alvo:
                revisar = ' *(em revisão)*' if alvo.src_uri.startswith(REVISAO + '/') else ''
                links.append(f'[[{nome}]]{revisar}')
            elif os.path.isdir(rascunhos) and not os.path.exists(os.path.join(rascunhos, nome + '.md')):
                log.warning(f'wiki: fundamentacao.json: o artigo "{nome}" não existe ({titulo(f)}, {secao})')
        cabecalho = re.compile(r'^#{2,5} (?:\d+\.)+ ' + re.escape(secao) + r'[ \t]*$', re.M)
        achados = len(cabecalho.findall(markdown))
        if achados != 1:
            log.warning(f'wiki: fundamentacao.json: a seção "{secao}" aparece {achados} vezes em {titulo(f)}')
        elif links:
            linha = ('\n\n<div class="fundamentacao" markdown>\n\n**Fundamentação:** ' + ' · '.join(links)
                     + '\n\n</div>\n')
            markdown = cabecalho.sub(lambda c: c.group(0) + linha, markdown)
    return markdown


def avisar_erro(page, f, config):
    """E-mail já preenchido com o nome e o endereço da página. Nada é registrado pelo site."""
    link = link_email(config, f, f'Erro no site: {titulo(f)}', 'O que está errado ou confuso:',
                      'Avisar erro nesta página', 'alert-circle-outline')
    return f'\n\n<p class="avisar-erro" markdown="span">{link}</p>\n' if link else ''


def on_page_content(html_, page, config, files):
    """Sigla dentro de título fica sem o pontilhado (a dica continua no corpo do texto)."""
    return TITULO_HTML.sub(lambda m: m.group(1) + ABBR.sub(r'\1', m.group(2)) + m.group(3), html_)


def linha_datas(m, em_revisao):
    if em_revisao:
        partes = ['Em revisão'] + ([f'atualizado em {m["atualizado"]}'] if m.get('atualizado') else [])
    else:
        partes = [f'Publicado em {m["publicado"]}'] if m.get('publicado') else []
        if m.get('atualizado') and m.get('atualizado') != m.get('publicado'):
            partes.append(f'atualizado em {m["atualizado"]}')
        if m.get('revisado_por'):
            partes.append(f'Autor {m["revisado_por"]}')
        if m.get('historico'):
            partes.append('<a href="#historico-de-atualizacoes">Histórico</a>')
    return f'<p class="artigo-datas">{" · ".join(partes)}</p>\n\n' if partes else ''


def _ordem(data):
    return tuple(reversed(data.split('/')))


def historico(m, f, em_revisao):
    """Histórico de atualizações do artigo, da mais recente para a mais antiga (campo `historico:`).

    Artigo publicado sem histórico, ou com `atualizado:` mais novo que a última entrada, gera aviso
    (e derruba o `build --strict`): toda mudança de conteúdo precisa de uma linha."""
    if (m.get('tipo') != 'artigo' or f.src_uri in PAGINAS_DE_APOIO
            or not f.src_uri.startswith(('Wiki/', REVISAO + '/'))):
        return ''
    itens = []
    for e in m.get('historico') or []:
        x = re.fullmatch(r'(\d{2}/\d{2}/\d{4}): (.+)', str(e))
        if x:
            itens.append(x.groups())
        else:
            log.warning(f'wiki: {f.src_uri}: entrada de histórico fora do formato "DD/MM/AAAA: texto": {e}')
    if not em_revisao:
        datas = [str(m[c]) for c in ('publicado', 'atualizado') if m.get(c)]
        ultima = max(datas, key=_ordem) if datas else ''
        if not itens or (ultima and _ordem(max((d for d, _ in itens), key=_ordem)) < _ordem(ultima)):
            log.warning(f'wiki: {f.src_uri}: falta no histórico a entrada de {ultima or "publicação"}')
    if not itens:
        return ''
    itens.sort(key=lambda i: _ordem(i[0]), reverse=True)
    linhas = '\n'.join(f'- **{d}:** {t}' for d, t in itens)
    return ('\n\n## Histórico de atualizações { #historico-de-atualizacoes }\n\n'
            f'<div class="historico" markdown>\n\n{linhas}\n\n</div>\n')


def _avisar_pendentes():
    if pendentes:
        linhas = [f'  [[{n}]] em: {", ".join(sorted(p))}' for n, p in sorted(pendentes.items())]
        log.info('wiki: wikilinks pendentes (páginas ainda não criadas):\n' + '\n'.join(linhas))


# ------------------------------------------------------------------ transformações
def transformar(texto, pagina, files):
    texto = COMENTARIO.sub('', texto)
    texto = callouts(texto)
    texto = YOUTUBE.sub(lambda m: youtube(m.group(2), m.group(1)), texto)
    texto = FIGURA_LEGENDA.sub(lambda m: f'![[{m.group(1)}|{m.group(2).strip()}]]', texto)
    texto = LISTA.sub(lambda m: lista(m.group(1), pagina), texto)
    texto = ACESSO_RAPIDO.sub(lambda m: acesso_rapido(pagina), texto)
    texto = NOVIDADES.sub(lambda m: novidades(int(m.group(1))), texto)
    texto = SUGERIDO.sub(lambda m: artigo_sugerido(pagina, bool(m.group(1))), texto)
    texto = FERRAMENTAS.sub(lambda m: indice_ferramentas(pagina), texto)
    texto = ULTIMOS.sub(lambda m: ultimos_artigos(int(m.group(1)), pagina), texto)
    return WIKILINK.sub(lambda m: wikilink(m, pagina), texto)


def wikilink(m, pagina):
    embutir, bruto = m.group(1), m.group(2)
    nome, secao, texto = separar(bruto)

    if embutir:
        anexo = arquivos.get(nome.lower())
        if anexo is None:
            pendentes.setdefault(nome, set()).add(pagina.src_uri)
            return pendente(nome, 'arquivo ainda não publicado')
        url = link_relativo(pagina, anexo)
        raiz, ext = posixpath.splitext(nome)
        ext = ext.lower()
        if ext in EXT_IMAGEM:
            # texto alternativo: o texto do link, senão o nome do arquivo legível; nunca vazio,
            # porque a imagem é o único conteúdo do link para o original
            alt = texto if texto and not texto.isdigit() else 'Imagem: ' + re.sub(r'[-_]+', ' ', raiz)
            attrs = 'loading="lazy"' + (f' width="{texto}"' if texto.isdigit() else '')
            alt = alt.replace('[', '(').replace(']', ')')
            return f'[![{html.escape(alt, quote=False)}]({url}){{ {attrs} }}]({url})'
        if ext in EXT_VIDEO:
            rotulo = texto or 'Vídeo: ' + re.sub(r'[-_]+', ' ', raiz)
            return (f'<video controls preload="metadata" aria-label="{html.escape(rotulo)}" '
                    f'src="{anexo.url_relative_to(pagina)}"></video>')
        rotulo = texto or nome
        return f'[:material-file-download-outline: {rotulo}]({url}){{ .md-button }}'

    if not nome:                                    # [[#Seção]] na própria página
        return f'[{texto or secao}](#{slugify_titulo(secao, "-")})'
    if nome.lower() in arquivos:                    # [[arquivo.pdf]]: link para o anexo
        anexo = arquivos[nome.lower()]
        icone = ':material-file-pdf-box: ' if nome.lower().endswith('.pdf') else ':material-paperclip: '
        return f'[{icone}{texto or nome}]({link_relativo(pagina, anexo)}){{ .md-button }}'
    alvo = resolver_pagina(nome)
    if alvo is None:
        pendentes.setdefault(nome, set()).add(pagina.src_uri)
        return pendente(texto or nome, 'página ainda não publicada')
    url = link_relativo(pagina, alvo)
    if secao:
        url += '#' + slugify_titulo(secao, '-')
    rotulo = texto or (f'{nome} › {secao}' if secao else nome)     # como no Obsidian: o texto escrito
    if secao and metas.get(alvo.src_uri, {}).get('tipo') == 'protocolo' \
            and metas.get(pagina.src_uri, {}).get('tipo') != 'protocolo':
        if pre_publicacao(alvo):                                  # protocolo ainda não vigente
            return (f'[{rotulo} (em revisão)]({url}){{ .link-protocolo .em-revisao '
                    f'title="Protocolo em pré-publicação: ainda não está em vigor" }}')
        return f'[{rotulo}]({url}){{ .link-protocolo }}'            # remissão a item de protocolo: etiqueta
    return f'[{rotulo}]({url})'


def pendente(rotulo, motivo):
    """Link para o que ainda não existe: texto tracejado; o motivo vai na dica (mouse) e no leitor de tela."""
    return (f'<span class="wikilink-pendente" title="{motivo.capitalize()}">{html.escape(rotulo)}'
            f'<span class="so-leitor"> ({motivo})</span></span>')


TIPOS_CALLOUT = {'todo': 'info', 'hint': 'tip', 'important': 'tip', 'caution': 'warning',
                 'attention': 'warning', 'error': 'danger', 'cite': 'quote', 'faq': 'question',
                 'help': 'question', 'check': 'success', 'done': 'success', 'fail': 'failure',
                 'missing': 'failure', 'summary': 'abstract', 'tldr': 'abstract'}
INICIO_CALLOUT = re.compile(r'^(?P<ind>[ \t]*)>[ \t]*\[!(?P<tipo>[\w-]+)\](?P<dobra>[+-]?)[ \t]*(?P<titulo>.*)$')


def callouts(texto):
    """> [!tipo]± Título / > conteúdo  →  !!! tipo "Título" / ⎵⎵⎵⎵conteúdo (recursivo)."""
    linhas, out, i = texto.split('\n'), [], 0
    while i < len(linhas):
        m = INICIO_CALLOUT.match(linhas[i])
        if not m:
            out.append(linhas[i]); i += 1
            continue
        ind = m['ind']
        corpo, i = [], i + 1
        while i < len(linhas) and re.match(rf'^{re.escape(ind)}>', linhas[i]):
            corpo.append(re.sub(rf'^{re.escape(ind)}> ?', '', linhas[i]))
            i += 1
        tipo = m['tipo'].lower()
        if tipo in ('questao', 'questão'):
            out += questao(m['titulo'].strip(), corpo)
            continue
        tipo = TIPOS_CALLOUT.get(tipo, tipo)
        marca = {'': '!!!', '+': '???+', '-': '???'}[m['dobra']]
        titulo_c = m['titulo'].strip().replace('"', '&quot;')
        cab = f'{ind}{marca} {tipo}' + (f' "{titulo_c}"' if titulo_c else '')
        out += ['', cab]
        out += [(ind + '    ' + ln) if ln.strip() else '' for ln in callouts('\n'.join(corpo)).split('\n')]
        out.append('')
    return '\n'.join(out)


ALTERNATIVA = re.compile(r'^\s*[-*] \[(?P<x>[ xX])\]\s+(?P<texto>.+)$')


def questao(enunciado, corpo):
    """> [!questao] Enunciado / > - [ ] errada / > - [x] certa / > comentário  →  questão clicável.
    No Obsidian, o mesmo texto aparece como quadro com a alternativa certa marcada."""
    antes, alts, depois = [], [], []
    for ln in corpo:
        m = ALTERNATIVA.match(ln)
        if m:
            alts.append((m['x'] != ' ', m['texto'].strip()))
        elif alts:
            depois.append(ln)
        else:
            antes.append(ln)
    html_ = ['', '<div class="quiz" markdown="1">', '',
             f'<p class="quiz-enunciado" markdown="span">{enunciado}</p>', '']
    html_ += antes + ['', '<ol class="quiz-alternativas" markdown="1">']
    # cada alternativa é um item da lista com um botão dentro: o leitor de tela anuncia
    # "item 2 de 4" e o botão funciona com Enter/Espaço sem JS extra
    html_ += [f'<li markdown="span"><button type="button" class="quiz-alt" data-certa="{int(certa)}">{txt}</button></li>'
              for certa, txt in alts]
    html_ += ['</ol>', '', '<p class="quiz-aviso" role="status"></p>', '',
              '<div class="quiz-comentario" hidden markdown="1">', '']
    html_ += depois + ['', '</div>', '', '</div>', '']
    return html_


def youtube(video_id, titulo=''):
    titulo = html.escape(titulo.strip() or 'Vídeo do YouTube')
    return (f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{video_id}" '
            f'title="{titulo}" allowfullscreen loading="lazy" '
            f'allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"></iframe></div>')


def lista(pasta, pagina):
    """Índice automático das páginas de uma pasta (ordem alfabética).
    Filtro opcional: "Protocolos | publicados" ou "Protocolos | pre-publicacao"."""
    pasta, _, filtro = pasta.partition('|')
    pasta, filtro = pasta.strip().strip('/'), filtro.strip()
    itens = sorted(
        (f for f in {id(v): v for v in paginas.values()}.values()
         if posixpath.dirname(f.src_uri) == pasta and not f.src_uri.endswith('index.md')
         and f.src_uri not in PAGINAS_DE_APOIO
         and (not filtro or (filtro == 'pre-publicacao') == pre_publicacao(f))),
        key=lambda f: titulo(f).lower())
    if not itens:
        if filtro == 'pre-publicacao':
            return '*Nenhum protocolo em pré-publicação no momento.*'
        if pasta == 'Fluxos/Externos':
            return '*Os fluxos para outros serviços estão em preparação.*'
        return ('*Nenhum artigo aguardando revisão.*' if pasta == REVISAO
                else '*Nenhuma página publicada ainda.*')
    if filtro == 'pre-publicacao':
        linhas = ['| Protocolo | Revisão em preparo | Divulgado em | Opiniões até |', '|---|---|---|---|']
        for f in itens:
            m = metas[f.src_uri]
            linhas.append(f'| [{titulo(f)}]({link_relativo(pagina, f)}) | {m.get("revisao", "")} '
                          f'| {m.get("divulgado", "")} | {prazo_revisao(m)} |')
        return '\n'.join(linhas)
    if any(metas[f.src_uri].get('codigo') for f in itens):
        linhas = ['| Protocolo | Código | Revisão | Data |', '|---|---|---|---|']
        for f in itens:
            m = metas[f.src_uri]
            linhas.append(f'| [{titulo(f)}]({link_relativo(pagina, f)}) | {m.get("codigo", "")} '
                          f'| {m.get("revisao", "")} | {m.get("data_revisao", "")} |')
        return '\n'.join(linhas)
    if pasta == REVISAO:
        linhas = ['| Artigo | Assunto | Atualizado em |', '|---|---|---|']
        for f in itens:
            m = metas[f.src_uri]
            linhas.append(f'| [{titulo(f)}]({link_relativo(pagina, f)}) | {m.get("descricao", "")} '
                          f'| {m.get("atualizado", "")} |')
        return '\n'.join(linhas)
    linhas = []
    for f in itens:
        desc = metas[f.src_uri].get('descricao', '')
        linhas.append(f'- [{titulo(f)}]({link_relativo(pagina, f)})' + (f' — {desc}' if desc else ''))
    return '\n'.join(linhas)


def links_de_propriedade(valor, pagina):
    """Propriedade do Obsidian com links ("[[A]]" ou lista deles) → links Markdown."""
    valores = valor if isinstance(valor, list) else [valor]
    out = []
    for v in valores:
        for m in WIKILINK.finditer(str(v)):
            out.append(wikilink(m, pagina))
    return out


def pre_publicacao(f):
    """Protocolo ainda não vigente, em revisão pela equipe (front matter situacao: pre-publicacao)."""
    m = metas.get(f.src_uri, {})
    return m.get('tipo') == 'protocolo' and m.get('situacao') == 'pre-publicacao'


PRAZO_REVISAO = 30     # dias para a equipe opinar, contados da divulgação da versão de revisão


def prazo_revisao(m):
    """Data-limite das opiniões (DD/MM/AAAA) de um protocolo em pré-publicação, ou ''."""
    from datetime import datetime, timedelta
    try:
        d = datetime.strptime(str(m.get('divulgado', '')).strip(), '%d/%m/%Y')
    except ValueError:
        return ''
    return (d + timedelta(days=PRAZO_REVISAO)).strftime('%d/%m/%Y')


def link_email(config, f, assunto, corpo, rotulo, icone):
    """Link de e-mail já preenchido com o nome e o endereço da página. Nada é registrado pelo site."""
    contato = config['extra'].get('contato')
    if not contato:
        return ''
    url = (config.get('site_url') or '').rstrip('/') + '/' + f.url
    corpo = f'Página: {url}\n\n{corpo}\n\n\nNão inclua dados de pacientes.'
    href = f'mailto:{contato}?' + urlencode({'subject': assunto, 'body': corpo}, quote_via=quote)
    return f'[:material-{icone}: {rotulo}](<{href}>)'


def cartao_protocolo(m, pagina, config):
    dados = [('Código', m.get('codigo')), ('Revisão', m.get('revisao')),
             ('Data da revisão', m.get('data_revisao')), ('Emissão', m.get('emissao')),
             ('Elaborado por', m.get('elaborado_por')), ('Aprovado por', m.get('aprovado_por'))]
    def valor(r, v):
        v = html.escape(str(v))
        if r == 'Revisão':          # o histórico (transcrito do documento oficial) fica no fim da página
            return f'<a href="#{slugify_titulo("Histórico de revisões", "-")}" title="Ver o histórico de revisões">{v}</a>'
        return v
    celulas = ''.join(f'<div><span>{r}</span><strong>{valor(r, v)}</strong></div>'
                      for r, v in dados if str(v or '').strip('\u200b \n'))
    partes = [f'<div class="ficha-protocolo">{celulas}</div>', '']
    if m.get('pdf'):
        partes += [' '.join(links_de_propriedade(m['pdf'], pagina)), '']
    rel = links_de_propriedade(m.get('relacionados') or [], pagina)
    if rel:
        partes += ['**Veja também:** ' + ' · '.join(rel), '']
    nome = titulo(pagina)
    opiniao = link_email(config, pagina, f'Opinião sobre o protocolo: {nome}',
                         'Item do protocolo:\n\nMinha opinião ou sugestão:', 'Enviar minha opinião',
                         'comment-text-outline')
    if pre_publicacao(pagina):
        partes += ['!!! warning "Pré-publicação: este protocolo ainda não está em vigor"',
                   '    Este texto está em revisão pela equipe de Tocoginecologia e ainda não deve orientar condutas. '
                   'Os trechos grifados são pontos ainda em discussão.',
                   '',
                   '    Leia e mande a sua opinião: cada sugestão será considerada antes da versão final.',
                   '']
        prazo = prazo_revisao(m)
        if prazo:
            partes += [f'    **Prazo para opiniões: até {prazo}** ({PRAZO_REVISAO} dias a partir da divulgação '
                       f'desta versão de revisão, em {m["divulgado"]}).', '']
        erro = link_email(config, pagina, f'Erro no protocolo: {nome}', 'O que está errado ou confuso:',
                          'Reportar erro', 'alert-circle-outline')
        if erro or opiniao:
            partes += ['    ' + ' · '.join(x for x in (erro, opiniao) if x), '']
    else:
        erro = link_email(config, pagina, f'Erro no protocolo: {nome}', 'O que está errado ou confuso:',
                          'Reportar erro', 'alert-circle-outline')
        partes += ['!!! info "Este protocolo não substitui o julgamento clínico"',
                   '    Casos não cobertos ou não previstos pelo protocolo devem ser reportados à Coordenação, '
                   'e prevalece o julgamento clínico no momento do atendimento.', '']
        if erro or opiniao:
            partes += ['    ' + ' · '.join(x for x in (erro, opiniao) if x), '']
    return '\n'.join(partes) + '\n'


def rodape_backlinks(f, files):
    fontes = sorted(citado_por.get(f.src_uri, ()), key=lambda s: titulo(files.get_file_from_path(s)).lower())
    if not fontes:
        return ''
    links = [f'[{titulo(files.get_file_from_path(s))}]({link_relativo(f, files.get_file_from_path(s))})'
             for s in fontes]
    return ('\n\n<div class="citado-em" markdown>\n\n**Citado em:** ' + ' · '.join(links) + '\n\n</div>\n')


# ------------------------------------------------------------------ página inicial
def paginas_da_pasta(pasta):
    return sorted((f for f in {id(v): v for v in paginas.values()}.values()
                   if posixpath.dirname(f.src_uri) == pasta and not f.src_uri.endswith('index.md')),
                  key=lambda f: titulo(f).lower())


def acesso_rapido(pagina):
    """Atalhos do plantão: cada protocolo (com o fluxograma), as calculadoras e os textos-padrão."""
    blocos = []
    prot = [f for f in paginas_da_pasta('Protocolos') if not pre_publicacao(f)]   # só os vigentes
    if prot:
        itens = []
        for f in prot:
            url = link_relativo(pagina, f)
            itens.append(f'<li><a href="{url}">{html.escape(titulo(f))}</a>'
                         f' <a class="atalho-sub" href="{url}#{slugify_titulo("5. Fluxograma", "-")}">fluxograma</a></li>')
        blocos.append(('Protocolos', itens))
    for pasta, rotulo in (('Ferramentas', 'Calculadoras'), ('Textos-padrão', 'Prontuário'),
                          ('Fluxos', 'Fluxos assistenciais')):
        fs = paginas_da_pasta(pasta)
        if pasta == 'Fluxos':                       # internos e externos ficam em subpastas
            fs = fs + paginas_da_pasta('Fluxos/Internos') + paginas_da_pasta('Fluxos/Externos')
        if fs:
            blocos.append((rotulo, [f'<li><a href="{link_relativo(pagina, f)}">{html.escape(titulo(f))}</a></li>'
                                    for f in fs]))
    if not blocos:
        return ''
    out = ['<nav class="acesso-rapido" aria-label="Acesso rápido">']
    for rotulo, itens in blocos:
        out.append(f'<div><h2 class="acesso-titulo">{rotulo}</h2><ul>{"".join(itens)}</ul></div>')
    out.append('</nav>')
    return '\n'.join(out)


def novidades(n):
    """As n primeiras entradas (as mais recentes) de Novidades.md, como lista."""
    f = paginas.get('novidades')
    if f is None:
        return ''
    corpo = f.content_string
    itens = re.findall(r'^- (.+)$', corpo, re.M)[:n]
    if not itens:
        return ''
    return ('<div class="novidades-recentes" markdown="1">\n\n'
            + '\n'.join(f'- {i}' for i in itens)
            + '\n\n</div>')


# ------------------------------------------------------------------ uso sem rede
def on_post_build(config):
    _avisar_pendentes()
    escrever_service_worker(config)


def escrever_service_worker(config):
    """sw.js na raiz do site: guarda as páginas abertas e pré-carrega protocolos e ferramentas.
    A versão muda a cada build, e o navegador troca o cache antigo sozinho."""
    site = config['site_dir']
    precarga = ['./']
    for pasta in ('protocolos', 'ferramentas', 'textos-padrao', 'fluxos'):
        raiz = os.path.join(site, pasta)
        for dirpath, _, nomes in os.walk(raiz):
            if 'index.html' in nomes:
                rel = os.path.relpath(dirpath, site).replace(os.sep, '/')
                precarga.append(rel + '/')
    for nome in sorted(os.listdir(os.path.join(site, 'arquivos'))):
        if nome.endswith(('.pdf', '.svg')) and not nome.startswith('compartilhar'):
            precarga.append('arquivos/' + nome)
    h = hashlib.sha1()
    for dirpath, _, nomes in sorted(os.walk(site)):
        for nome in sorted(nomes):
            if nome.endswith(('.html', '.css', '.js', '.json')) and nome != 'sw.js':
                with open(os.path.join(dirpath, nome), 'rb') as arq:
                    h.update(arq.read())
    modelo = open(os.path.join(os.path.dirname(__file__), 'sw.js'), encoding='utf-8').read()
    texto = (modelo.replace('__VERSAO__', h.hexdigest()[:12])
                   .replace('__PRECARGA__', json.dumps(sorted(set(precarga)), ensure_ascii=False)))
    with open(os.path.join(site, 'sw.js'), 'w', encoding='utf-8') as arq:
        arq.write(texto)


# ------------------------------------------------------------------ artigo sugerido
def texto_simples(md):
    """Primeiro parágrafo do artigo em texto puro: sem links, negrito, notas nem siglas marcadas."""
    md = re.sub(r'\[\^[^\]]+\]', '', md)                                   # notas de rodapé
    md = WIKILINK.sub(lambda m: separar(m.group(2))[2] or separar(m.group(2))[0], md)
    md = re.sub(r'\[([^\]]+)\]\([^)]*\)(\{[^}]*\})?', r'\1', md)            # links markdown
    md = re.sub(r'[*_]{1,3}([^*_]+)[*_]{1,3}', r'\1', md)
    md = re.sub(r'==([^=]+)==', r'\1', md)
    return re.sub(r'\s+', ' ', md).strip()


def resumo_artigo(f, limite=320):
    corpo = COMENTARIO.sub('', meta_util.get_data(f.content_string)[0])
    for bloco in re.split(r'\n\s*\n', corpo):
        b = bloco.strip()
        if b and not b.startswith(('#', '>', '|', '!', '-', '<', '%')):
            t = texto_simples(b)
            if len(t) > limite:
                t = t[:limite].rsplit(' ', 1)[0].rstrip(',;:') + '…'
            return t
    return metas.get(f.src_uri, {}).get('descricao', '')


temas_ferramentas = []      # (título, id) dos temas da página Ferramentas: alimenta o "Índice temático"


def indice_ferramentas(pagina):
    """Ferramentas agrupadas por tema (front matter 'topico:'), nos temas de extra.topicos_ferramentas,
    como blocos recolhíveis com a contagem. Temas sem ferramenta aparecem como "em preparação".
    A busca (javascripts/ferramentas.js) filtra pelo nome; o índice da direita é montado em on_page_context."""
    from mkdocs.utils import get_relative_url
    ordem = config_site['extra'].get('topicos_ferramentas') or []
    grupos = {}
    for f in paginas_da_pasta('Ferramentas'):
        grupos.setdefault(metas[f.src_uri].get('topico') or 'Outras ferramentas', []).append(f)
    nomes = list(ordem) + sorted(t for t in grupos if t not in ordem)
    total = sum(len(v) for v in grupos.values())
    temas_ferramentas.clear()
    out = ['<div class="ferr-busca"><label for="ferr-busca">Buscar ferramenta</label>'
           '<input type="search" id="ferr-busca" placeholder="Nome ou assunto" autocomplete="off">'
           f'<span class="ferr-contagem" aria-live="polite">{total} ferramentas</span></div>',
           '<div class="ferr-topicos">']
    for t in nomes:
        ident = slugify_titulo(t, '-')
        temas_ferramentas.append((t, ident))
        fs = sorted(grupos.get(t, []), key=lambda f: chave_alfabetica(titulo(f)))
        n = len(fs)
        itens = ''.join(
            f'<li data-busca="{html.escape((titulo(f) + " " + metas[f.src_uri].get("descricao", "")).lower())}">'
            f'<a href="{get_relative_url(f.url, pagina.url)}">{html.escape(titulo(f))}</a>'   # HTML puro: endereço final
            f'<span>{html.escape(metas[f.src_uri].get("descricao", ""))}</span></li>' for f in fs)
        corpo = f'<ul>{itens}</ul>' if fs else '<p class="ferr-prep">Ferramentas em preparação.</p>'
        rotulo = f'{n} {"ferramenta" if n == 1 else "ferramentas"}' if n else 'em preparação'
        out.append(f'<details class="ferr-topico" id="{ident}"{" open" if fs else ""}><summary>{html.escape(t)} '
                   f'<span class="ferr-n">{rotulo}</span></summary>{corpo}</details>')
    out.append('<p class="ferr-vazio" hidden>Nenhuma ferramenta encontrada.</p></div>')
    return '\n'.join(out)


def on_page_context(context, page, config, nav):
    """Ferramentas: o índice da direita lista os temas (título "Índice temático", no front matter)."""
    if page.file.src_uri == 'Ferramentas/index.md' and temas_ferramentas:
        from mkdocs.structure.toc import AnchorLink
        page.toc.items = [AnchorLink(t, i, 2) for t, i in temas_ferramentas]
    return context


def chave_alfabetica(texto):
    """Ordem alfabética sem acento nem maiúscula ("Índice" entre "Idade" e "Peso")."""
    import unicodedata
    return unicodedata.normalize('NFD', texto.lower()).encode('ascii', 'ignore').decode()


def ultimos_artigos(n, pagina):
    """Os n artigos da Wiki publicados mais recentemente (data de 'publicado:')."""
    from datetime import datetime

    def data(f):
        try:
            return datetime.strptime(str(metas[f.src_uri].get('publicado', '')).strip(), '%d/%m/%Y')
        except ValueError:
            return datetime.min
    arts = [f for f in paginas_da_pasta('Wiki')
            if metas.get(f.src_uri, {}).get('tipo') == 'artigo' and f.src_uri not in PAGINAS_DE_APOIO
            and data(f) > datetime.min]
    arts.sort(key=lambda f: (data(f), titulo(f).lower()), reverse=True)
    if not arts:
        return ''
    linhas = []
    for f in arts[:n]:
        desc = metas[f.src_uri].get('descricao', '')
        linhas.append(f'- [{titulo(f)}]({link_relativo(pagina, f)}) · *{metas[f.src_uri]["publicado"]}*'
                      + (f'  \n  {desc}' if desc else ''))
    return '\n'.join(linhas)


def artigo_sugerido(pagina, lateral=False):
    arts = [f for f in paginas_da_pasta('Wiki')
            if metas.get(f.src_uri, {}).get('tipo') == 'artigo' and f.src_uri not in PAGINAS_DE_APOIO]
    if not arts:
        return ''
    from mkdocs.utils import get_relative_url
    # HTML puro não passa pela conversão de links do MkDocs: endereço final da página
    dados = [{'t': titulo(f), 'u': get_relative_url(f.url, pagina.url), 'r': resumo_artigo(f)} for f in arts]
    primeiro = dados[0]
    js = json.dumps(dados, ensure_ascii=False).replace('</', '<\\/')
    return (f'<div class="artigo-sugerido{" sugerido-lateral" if lateral else ""}" aria-live="polite">'
            + ('<p class="sugerido-rotulo">Artigo sugerido</p>' if lateral else '')
            + f'<p class="sugerido-titulo"><a href="{primeiro["u"]}">{html.escape(primeiro["t"])}</a></p>'
            f'<p class="sugerido-resumo">{html.escape(primeiro["r"])}</p>'
            f'<p class="sugerido-acoes"><a class="sugerido-ler" href="{primeiro["u"]}">Ler o artigo</a>'
            f'<button type="button" class="sugerido-outro" hidden>Sugerir outro</button></p>'
            f'<script type="application/json" class="sugerido-dados">{js}</script></div>')
