# Tocoginecologia HES: protocolos, treinamento e wiki

Site estático (MkDocs Material + paleta Nord) publicado no GitHub Pages:
<https://karlfilho.github.io/protocolos-gohes/>

Somente o dono do repositório publica. O site não tem login nem botão de edição.

## Como editar

A pasta `docs/` **é um cofre do Obsidian**: abra-a pelo Obsidian em *Open folder as vault*.
O conteúdo é mantido exclusivamente pelo Claude Code. O Obsidian serve só para visualizar
(grafo, backlinks, navegação) e o cofre tem cópia de segurança na nuvem.

| Onde | O quê | Como se edita |
|---|---|---|
| `docs/Protocolos/` | protocolos oficiais | **gerados** a partir do `protocolo.json` (skill protocolo-go-hes). Não edite o texto à mão. |
| `docs/Treinamento/` | tutoriais em texto e vídeo | livre, no Obsidian |
| `docs/Wiki/` | artigos de estudo (estilo enciclopédia) | escritos pelo Claude; publicados após aprovação |
| `docs/Para revisar/` | artigos aguardando aprovação | só na prévia local; fora do git |
| `docs/arquivos/` | imagens, PDFs, figuras | o Obsidian salva os anexos aqui |
| `docs/_modelos/` | modelos de página (plugin *Templates*) | não vão para o site |

Sintaxe do Obsidian que o site entende (via `hooks/wiki.py`):

- `[[Página]]`, `[[Página|texto]]`, `[[Página#Seção]]`: links pelo nome do arquivo ou por `aliases`.
- `![[figura.png]]`, `![[figura.png|400]]`, `![[arquivo.pdf]]`, `![[video.mp4]]`: anexos.
- `![](https://youtu.be/…)`: vídeo do YouTube incorporado (prefira YouTube "não listado" a subir vídeo no repositório).
- `> [!warning] Título`: callouts viram quadros coloridos (`+`/`-` = recolhível).
- `%% comentário %%`: não aparece no site.
- `<!-- lista: Pasta -->`: índice automático das páginas da pasta.
- `<!-- acesso-rapido -->` (página inicial): atalhos para protocolos (e fluxograma), calculadoras, textos-padrão e fluxos.
- `<!-- novidades: 3 -->`: as 3 entradas mais recentes de `Novidades.md`.
- Front matter `descricao:` aparece nos índices; `aliases:` são outros nomes para os wikilinks.

Um link para uma página que ainda não existe aparece com sublinhado tracejado e não quebra o build.

Outros recursos do site:

- **Menu:** `extra.ordem_menu` define a ordem das abas; `extra.agrupar_menu` junta seções pequenas numa aba (hoje, *Prontuário e fluxos* = Textos-padrão + Fluxos). Sobre e Fale conosco ficam fora das abas (`not_in_nav`) e aparecem no rodapé.
- **Avisar erro nesta página:** o hook põe no fim de cada página publicada um link de e-mail para `extra.contato`, já preenchido com o nome e o endereço da página.
- **Fontes:** Inter e JetBrains Mono são servidas de `docs/fontes/` (licença OFL), sem Google Fonts.
- **Uso sem rede:** o hook gera `site/sw.js` a partir de `hooks/sw.js` em cada build (páginas: rede primeiro, com cópia guardada; protocolos, ferramentas, textos-padrão e fluxos pré-carregados). `javascripts/offline.js` o registra, exceto na prévia local. `docs/manifest.webmanifest` e os ícones em `arquivos/` fazem o atalho na tela inicial.
- **Prévia ao compartilhar:** `overrides/main.html` escreve as etiquetas Open Graph (imagem `arquivos/compartilhar.png`).

## Protocolo novo ou revisado

```bash
.venv/bin/python ferramentas/json_para_md.py "<pasta do protocolo>" \
    --titulo "Nome da página" --codigo PRI-XXX --prefixo abc --pdf "<pdf oficial>"
.venv/bin/mkdocs build --strict
.venv/bin/python ferramentas/conferir_fidelidade.py "<pasta do protocolo>" site/protocolos/<slug>/index.html
```

Depois, atualize `docs/Novidades.md` e confira os artigos da Wiki que citam o protocolo (lista "Citado em" no fim da página do protocolo).

## Wiki

Artigos de estudo no formato de enciclopédia, escritos pelo Claude Code com base no dossiê de evidências de cada protocolo.

- **Revisão:** artigo novo ou alterado fica em `docs/Para revisar/` até a aprovação. Essa pasta é `draft_docs` (só aparece no `mkdocs serve`) e está no `.gitignore` (nunca vai ao GitHub). Aprovado, o artigo vai para `docs/Wiki/` com `publicado:`, `atualizado:` e `revisado_por:`.
- **Fundamentação:** `ferramentas/fundamentacao.json` diz quais artigos fundamentam cada seção de cada protocolo. O hook escreve a linha na página do protocolo; o PDF oficial não a traz.
- **Histórico:** todo artigo tem `historico:` no front matter, da entrada mais recente para a mais antiga (`- "DD/MM/AAAA: o que mudou"`). O hook escreve a seção "Histórico de atualizações" no fim da página. Mudou o `atualizado:` sem linha nova no histórico, o `build --strict` falha.
- **Recomendações:** toda recomendação de conduta remete ao protocolo, com link para o item: `[[Perda gestacional precoce#4.6.1. Esvaziamento medicamentoso|protocolo, item 4.6.1]]`. No site, esses links aparecem como etiqueta. O que as diretrizes externas dizem entra como conteúdo de estudo, ao lado do que o HES adota.
- **Referências:** cite com notas `[^chave]` e deixe `<!-- referencias -->` sob o título "Referências". As chaves vêm do campo `refs` dos `protocolo_fonte.json` e de `ferramentas/bibliografia.json`. Se a mesma chave tiver referências diferentes em dois protocolos (ex.: `nice` = NG126 e NG133), o `referencias.py` para sem escrever nada; resolva fixando a chave em `bibliografia.json`, que prevalece na Wiki. Ele também se recusa a trocar a referência de um artigo já publicado, salvo com `--trocar-publicadas`. `--conferir` confere sem escrever.

```bash
.venv/bin/python ferramentas/referencias.py     # escreve as referências no fim de cada artigo
.venv/bin/python ferramentas/gerar_siglas.py    # tabela de siglas (ferramentas/siglas.json)
.venv/bin/mkdocs serve --no-livereload          # prévia: http://127.0.0.1:8000/protocolos-gohes/para-revisar/
```

## Ver localmente e publicar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # primeira vez
.venv/bin/mkdocs serve        # http://127.0.0.1:8000/protocolos-gohes/, recarrega ao salvar
git add -A && git commit -m "…" && git push   # a Action publica em ~2 min
```
