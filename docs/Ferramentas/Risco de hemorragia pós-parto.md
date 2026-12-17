---
topico: Risco obstétrico, parto e cuidado materno
title: "Risco de hemorragia pós-parto"
descricao: Risco de hemorragia pós-parto na admissão, pelos fatores de médio e alto risco, e a conduta na gestante de alto risco.
---

# Risco de hemorragia pós-parto

Calcula o **risco de hemorragia pós-parto (HPP) na admissão**, pelos fatores de médio e alto risco, e mostra a conduta na gestante de alto risco. Os dados ficam só no seu navegador: nada é enviado nem guardado.

> [!info] Para saber mais
> - Protocolo [[Hemorragia pós-parto#4.2. Fatores de risco e gestante de alto risco|protocolo, item 4.2]]. Esse protocolo está em **pré-publicação**: ainda não está em vigor e está aberto à opinião da equipe.
> - Artigos da Wiki: [[Definição, etiologia e classificação da hemorragia pós-parto]] e [[Avaliação do volume do sangramento]].
> - Outra ferramenta: [[Índice de choque obstétrico]].

<div class="calc calc-risco" markdown="0">
  <fieldset>
    <legend>Fatores de <strong>alto</strong> risco (um basta)</legend>
    <div class="calc-checks">
      <label class="calc-check"><input type="checkbox" id="hpp-r-placenta" data-risco="alto" data-nome="Placenta prévia ou de inserção baixa"> Placenta prévia ou de inserção baixa</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-pe-grave" data-risco="alto" data-nome="Pré-eclâmpsia com sinais de gravidade"> Pré-eclâmpsia com sinais de gravidade</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-hto" data-risco="alto" data-nome="Hematócrito < 30%"> Hematócrito < 30% (conta se houver outro fator de risco marcado)</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-plaq" data-risco="alto" data-nome="Plaquetas < 100.000/mm³"> Plaquetas < 100.000/mm³</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-sang" data-risco="alto" data-nome="Sangramento ativo na admissão"> Sangramento ativo na admissão</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-coag" data-risco="alto" data-nome="Coagulopatia ou uso de anticoagulante"> Coagulopatia ou uso de anticoagulante</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-dpp" data-risco="alto" data-nome="Descolamento prematuro de placenta"> Descolamento prematuro de placenta</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-acreto" data-risco="alto" data-nome="Placentação anômala"> Placentação anômala (acretismo)</label>
    </div>
  </fieldset>
  <fieldset>
    <legend>Fatores de <strong>médio</strong> risco (dois ou mais = alto risco)</legend>
    <div class="calc-checks">
      <label class="calc-check"><input type="checkbox" id="hpp-r-cesarea" data-risco="medio" data-nome="Cesariana ou cirurgia uterina prévia"> Cesariana ou cirurgia uterina prévia</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-pe-leve" data-risco="medio" data-nome="Pré-eclâmpsia sem sinais de gravidade, ou hipertensão gestacional"> Pré-eclâmpsia sem sinais de gravidade, ou hipertensão gestacional</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-sobre" data-risco="medio" data-nome="Sobredistensão uterina"> Sobredistensão uterina</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-multi" data-risco="medio" data-nome="4 ou mais partos vaginais"> 4 ou mais partos vaginais</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-cori" data-risco="medio" data-nome="Corioamnionite"> Corioamnionite</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-hx" data-risco="medio" data-nome="História de atonia ou de hemorragia obstétrica"> História de atonia ou de hemorragia obstétrica</label>
      <label class="calc-check"><input type="checkbox" id="hpp-r-ob" data-risco="medio" data-nome="Obesidade"> Obesidade (IMC > 35 kg/m²)</label>
    </div>
  </fieldset>
  <div class="calc-resultado" id="hpp-risco" aria-live="polite"></div>
  <button type="button" class="md-button" id="hpp-limpar-risco">Limpar</button>
</div>

## Como a conta é feita

A maioria das HPP ocorre em mulheres sem fator de risco, por isso as medidas universais (uterotônico profilático, medida da perda e vigilância) valem para todas.[^who2025] Os fatores de risco servem para organizar o preparo da gestante de **alto risco**, que é a que tem **um fator de alto risco, ou dois ou mais fatores de médio risco**.[^opas2018] Toda gestante ou puérpera admitida com sangramento importante ou sinais de instabilidade hemodinâmica é de alto risco.[^opas2018]

A calculadora conta os fatores marcados: um fator de alto risco, ou dois ou mais de médio risco, indica alto risco. O hematócrito < 30% só entra como alto risco quando há outro fator de risco marcado, como na fonte.[^opas2018] A verificação deve ser repetida durante o trabalho de parto sempre que surgir um novo fator.

> [!warning] Limites
> - A lista segue a fonte e não é exaustiva: outros fatores (como anemia na gestação e primeiro filho após os 40 anos) também aumentam o risco e organizam o preparo, mas não definem sozinhos o alto risco.[^opas2018]
> - A conduta é a do protocolo em pré-publicação, adaptada da fonte citada. Ela apoia, mas não substitui, o julgamento clínico.

[^who2025]: World Health Organization. Consolidated guidelines for the prevention, diagnosis and treatment of postpartum haemorrhage. Geneva: WHO; 2025. Disponível em: https://iris.who.int/handle/10665/382923
[^opas2018]: Organização Pan-Americana da Saúde. Recomendações assistenciais para prevenção, diagnóstico e tratamento da hemorragia obstétrica. Brasília: OPAS; 2018. Disponível em: https://iris.paho.org/handle/10665.2/34879
