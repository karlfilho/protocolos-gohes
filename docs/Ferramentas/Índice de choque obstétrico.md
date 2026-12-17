---
topico: Risco obstétrico, parto e cuidado materno
title: "Índice de choque obstétrico"
descricao: Índice de choque (FC ÷ PAS) da puérpera, com a interpretação e a conduta para cada faixa.
---

# Índice de choque obstétrico

Calcula o **índice de choque (IC)** da puérpera, a partir da frequência cardíaca e da pressão arterial sistólica, e mostra a interpretação e a conduta para cada faixa. Os dados ficam só no seu navegador: nada é enviado nem guardado.

> [!info] Para saber mais
> - Protocolo [[Hemorragia pós-parto#4.5. Diagnóstico e reconhecimento da gravidade|protocolo, item 4.5]]. Esse protocolo está em **pré-publicação**: ainda não está em vigor e está aberto à opinião da equipe.
> - Artigos da Wiki: [[Instabilidade hemodinâmica]], [[Avaliação do volume do sangramento]] e [[Definição, etiologia e classificação da hemorragia pós-parto]].
> - Outra ferramenta: [[Risco de hemorragia pós-parto]].

<div class="calc calc-ic" markdown="0">
  <fieldset>
    <legend>Sinais vitais da puérpera</legend>
    <div class="calc-medidas">
      <label>FC (bpm) <input type="text" id="hpp-fc" inputmode="numeric" autocomplete="off" aria-describedby="hpp-resultado"></label>
      <label>PAS (mmHg) <input type="text" id="hpp-pas" inputmode="numeric" autocomplete="off" aria-describedby="hpp-resultado"></label>
    </div>
    <p class="calc-ajuda">FC: frequência cardíaca · PAS: pressão arterial sistólica.</p>
  </fieldset>
  <div class="calc-resultado" id="hpp-resultado" aria-live="polite"></div>
  <table class="calc-faixas">
    <caption>Índice de choque (FC ÷ PAS) na HPP: interpretação e conduta</caption>
    <thead><tr><th scope="col">IC</th><th scope="col">Interpretação</th><th scope="col">Conduta</th></tr></thead>
    <tbody>
      <tr data-faixa="ic-00"><td>&lt; 0,9</td><td>Dentro do esperado (habitual na puérpera: 0,7 a 0,9)</td><td>Sem conduta específica pelo índice; seguir a vigilância pós-parto de rotina.</td></tr>
      <tr data-faixa="ic-09"><td>≥ 0,9</td><td>Risco de transfusão</td><td>Reavaliar a perda e o foco; avisar a agência transfusional.</td></tr>
      <tr data-faixa="ic-10"><td>&gt; 1</td><td>Sinal hemodinâmico anormal</td><td>Com perda ≥ 300 mL, é HPP: iniciar o pacote de primeira resposta (T0).</td></tr>
      <tr data-faixa="ic-14"><td>≥ 1,4</td><td>Necessidade de terapêutica agressiva, com urgência</td><td>Acionar o Alerta Vermelho; anestesiologista na sala; preparar a sala cirúrgica do CO.</td></tr>
      <tr data-faixa="ic-17"><td>≥ 1,7</td><td>Alto risco de desfecho materno adverso</td><td>Como acima; controle cirúrgico do foco sem demora; UTI.</td></tr>
    </tbody>
  </table>
  <button type="button" class="md-button" id="hpp-limpar-ic">Limpar</button>
</div>

## Como a conta é feita

O índice de choque é a frequência cardíaca dividida pela pressão arterial sistólica:[^figo2022]

IC = FC ÷ PAS

O valor habitual na puérpera é de 0,7 a 0,9.[^figo2022] Os pontos de corte da tabela vêm de recomendações e de estudos de coorte em puérperas:[^opas2018][^elayadi2016][^nathan2015][^figo2022] acima de 1 é o sinal hemodinâmico anormal usado no critério de HPP da Organização Mundial da Saúde (OMS), que é perda medida ≥ 500 mL, ou ≥ 300 mL com FC > 100 bpm, IC > 1, PAS < 100 mmHg ou PAD < 60 mmHg, nas primeiras 24 horas após o parto.[^who2025]

O IC é o sinal vital isolado que melhor prediz desfecho adverso na HPP, mas mede **gravidade** e não serve como rastreamento: aos 15 e 30 minutos após o parto vaginal, ele não prediz a HPP.[^madar2024]

> [!warning] Limites
> - **O IC falha quando a FC não sobe.** Na bradicardia, ele pode ficar abaixo de 0,9 mesmo em choque grave. FC normal ou baixa não exclui choque.
> - Em hipertensas e na pré-eclâmpsia o IC é menos acurado, e uma pressão "normal" pode já ser hipotensão relativa.[^kuhrt2025]
> - A conduta da tabela é a do protocolo em pré-publicação, adaptada das fontes citadas. Ela apoia, mas não substitui, o julgamento clínico no momento do atendimento.

[^who2025]: World Health Organization. Consolidated guidelines for the prevention, diagnosis and treatment of postpartum haemorrhage. Geneva: WHO; 2025. Disponível em: https://iris.who.int/handle/10665/382923
[^opas2018]: Organização Pan-Americana da Saúde. Recomendações assistenciais para prevenção, diagnóstico e tratamento da hemorragia obstétrica. Brasília: OPAS; 2018. Disponível em: https://iris.paho.org/handle/10665.2/34879
[^figo2022]: Escobar MF, Nassar AH, Theron G, Barnea ER, Nicholson W, Ramasauskaite D, et al. FIGO recommendations on the management of postpartum hemorrhage 2022. Int J Gynaecol Obstet. 2022;157 Suppl 1:3-50. doi:10.1002/ijgo.14116
[^elayadi2016]: El Ayadi AM, Nathan HL, Seed PT, Butrick EA, Hezelgrave NL, Shennan AH, et al. Vital sign prediction of adverse maternal outcomes in women with hypovolemic shock: the role of shock index. PLoS One. 2016;11(2):e0148729. doi:10.1371/journal.pone.0148729
[^nathan2015]: Nathan HL, El Ayadi A, Hezelgrave NL, Seed P, Butrick E, Miller S, et al. Shock index: an effective predictor of outcome in postpartum haemorrhage? BJOG. 2015;122(2):268-75. doi:10.1111/1471-0528.13206
[^kuhrt2025]: Kuhrt K, Janneh F, Cole R, Ridout A, Fernandez-Turienzo C, Seed PT, et al. Evaluating shock index for prediction of adverse maternal outcomes related to postpartum haemorrhage and maternal sepsis in Sierra Leone: a prospective observational cohort study. EClinicalMedicine. 2025;89:103578. doi:10.1016/j.eclinm.2025.103578
[^madar2024]: Madar H, Deneux-Tharaux C, Sentilhes L; TRAAP Study Group. Shock index as a predictor of postpartum haemorrhage after vaginal delivery: secondary analysis of a multicentre randomised controlled trial. BJOG. 2024;131(3):343-52. doi:10.1111/1471-0528.17634
