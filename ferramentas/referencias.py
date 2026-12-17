#!/usr/bin/env python3
"""Preenche as referências (notas de rodapé) dos artigos da Wiki.

    .venv/bin/python ferramentas/referencias.py              # confere e escreve
    .venv/bin/python ferramentas/referencias.py --conferir   # só confere, não escreve nada

Nos artigos, cite com [^chave] (ex.: [^nice2019], [^febrasgo2025]). Este script reescreve, no fim
de cada artigo, as definições [^chave]: <referência Vancouver>, tiradas da bibliografia conferida
dos protocolos (campo "refs" de cada protocolo_fonte.json) e de ferramentas/bibliografia.json
(referências extras, também conferidas na Crossref).

Regras de segurança (tudo ou nada: se alguma falhar, nenhum arquivo é escrito):
- Chave desconhecida interrompe o script.
- Chave ambígua interrompe o script: a mesma chave com referências diferentes em dois
  protocolos (ex.: "nice" = NG126 em um e NG133 em outro). Antes, a última lida vencia em
  silêncio e trocava a referência de artigos já publicados. Para resolver, fixe a chave em
  ferramentas/bibliografia.json (que prevalece sobre os protocolos, só na Wiki) ou renomeie-a
  no protocolo novo.
- Artigo publicado (docs/Wiki) que teria uma referência já escrita trocada por outra é listado
  e interrompe o script; passe --trocar-publicadas para aceitar a troca de propósito.
"""
import glob, json, os, re, sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
MARCA = '%% Referências: geradas por ferramentas/referencias.py. %%'
CONFERIR = '--conferir' in sys.argv
TROCAR = '--trocar-publicadas' in sys.argv


def norm(t):
    return ' '.join(t.split())


# chave -> {texto normalizado: (texto, [origens])}
fontes = defaultdict(dict)
for nome, c in json.load(open(os.path.join(AQUI, 'protocolos.json'), encoding='utf-8')).items():
    arq = os.path.join(os.path.expanduser(c['pasta']), 'protocolo_fonte.json')
    for k, t in json.load(open(arq, encoding='utf-8')).get('refs', {}).items():
        fontes[k].setdefault(norm(t), (t, []))[1].append(f'protocolo "{nome}"')

extra = os.path.join(AQUI, 'bibliografia.json')
fixas = json.load(open(extra, encoding='utf-8')) if os.path.exists(extra) else {}

bib, ambiguas = {}, {}
for k, textos in fontes.items():
    if k in fixas:
        continue
    if len(textos) > 1:
        ambiguas[k] = [f'{", ".join(o)}: {t[:90]}…' for t, o in textos.values()]
    else:
        bib[k] = next(iter(textos.values()))[0]
bib.update(fixas)

erros, trocas, saidas = [], [], []
for p in sorted(glob.glob(os.path.join(RAIZ, 'docs', '**', '*.md'), recursive=True)):
    s = open(p, encoding='utf-8').read()
    if not re.search(r'^tipo: artigo$', s, re.M):
        continue
    rel = os.path.relpath(p, RAIZ)
    partes = s.split('\n' + MARCA)
    corpo = partes[0].rstrip() + '\n'
    usadas = []
    for k in re.findall(r'\[\^([\w-]+)\](?!:)', corpo):
        if k not in usadas:
            usadas.append(k)
    if not usadas:
        continue
    for k in usadas:
        if k in ambiguas:
            erros.append(f'{rel}: chave ambígua [^{k}]:\n    ' + '\n    '.join(ambiguas[k]))
        elif k not in bib:
            erros.append(f'{rel}: chave sem referência [^{k}]')
    if any(k not in bib for k in usadas):
        continue
    if rel.startswith(os.path.join('docs', 'Wiki')) and len(partes) > 1:
        atuais = dict(re.findall(r'^\[\^([\w-]+)\]: (.*)$', partes[1], re.M))
        for k in usadas:
            if k in atuais and norm(atuais[k]) != norm(bib[k]):
                trocas.append(f'{rel}: [^{k}]\n    era:  {atuais[k][:90]}…\n    seria: {bib[k][:90]}…')
    defs = '\n'.join(f'[^{k}]: {bib[k]}' for k in usadas)
    novo = corpo + '\n' + MARCA + '\n\n' + defs + '\n'
    saidas.append((p, rel, novo, s, len(usadas)))

if erros:
    sys.exit('Nada foi escrito.\n' + '\n'.join(erros) +
             '\nResolva fixando a chave em ferramentas/bibliografia.json ou renomeando-a no protocolo.')
if trocas and not TROCAR:
    sys.exit('Nada foi escrito: a referência de artigo publicado mudaria.\n' + '\n'.join(trocas) +
             '\nSe a troca for intencional, rode de novo com --trocar-publicadas.')

for p, rel, novo, antigo, n in saidas:
    if novo == antigo:
        continue
    if CONFERIR:
        print(f'mudaria: {rel} · {n} referências')
        continue
    open(p, 'w', encoding='utf-8').write(novo)
    print(f'ok: {rel} · {n} referências')
print('conferência: sem chave ambígua nem desconhecida' + (' (nada escrito)' if CONFERIR else ''))
