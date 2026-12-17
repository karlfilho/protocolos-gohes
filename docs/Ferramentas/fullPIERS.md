---
topico: Risco obstétrico, parto e cuidado materno
title: "fullPIERS"
descricao: Risco de complicação materna grave ou morte em 48 horas na pré-eclâmpsia, a partir de seis dados de rotina.
---

# fullPIERS

Estima a **probabilidade de complicação materna grave ou morte nas 48 horas seguintes** em gestante com pré-eclâmpsia (PE), pelo modelo fullPIERS, a partir de seis dados de rotina. Os dados ficam só no seu navegador: nada é enviado nem guardado.

> [!info] Para saber mais
> - Protocolo [[Síndromes hipertensivas da gestação#4.5.1. O que é o fullPIERS|protocolo, item 4.5.1]]. Esse protocolo está em **pré-publicação**: ainda não está em vigor e está aberto à opinião da equipe.
> - Outra ferramenta: [[Relação proteína/creatinina urinária]].

<div class="calc calc-fullpiers" markdown="0">
  <fieldset>
    <legend>Dados da gestante com PE</legend>
    <div class="calc-medidas calc-medidas-5">
      <label><span>Idade gestacional: semanas</span> <input type="text" id="fp-ig" inputmode="numeric" autocomplete="off" aria-describedby="fp-resultado"></label>
      <label><span>Idade gestacional: dias</span> <input type="text" id="fp-igd" inputmode="numeric" autocomplete="off" placeholder="0" aria-describedby="fp-resultado"></label>
      <label><span>Plaquetas (mil/µL)</span> <input type="text" id="fp-plq" inputmode="numeric" autocomplete="off" aria-describedby="fp-resultado"></label>
      <label><span>Creatinina (mg/dL)</span> <input type="text" id="fp-cr" inputmode="decimal" autocomplete="off" aria-describedby="fp-resultado"></label>
      <label><span>AST/TGO (U/L)</span> <input type="text" id="fp-ast" inputmode="numeric" autocomplete="off" aria-describedby="fp-resultado"></label>
      <label><span>SpO<sub>2</sub> (%)</span> <input type="text" id="fp-spo2" inputmode="numeric" autocomplete="off" placeholder="97" aria-describedby="fp-resultado"></label>
    </div>
    <p class="calc-ajuda">Idade gestacional em semanas completas e dias (0 a 6); deixe os dias em branco se forem zero. Sem oxímetro, deixe a SpO<sub>2</sub> em branco: a calculadora usa 97%. Use o pior valor de cada dado nas últimas 48 horas.</p>
    <label class="calc-check"><input type="checkbox" id="fp-dor"> <span>Dor torácica ou dispneia</span></label>
  </fieldset>
  <div class="calc-resultado" id="fp-resultado" aria-live="polite"></div>
  <button type="button" class="md-button" id="fp-limpar">Limpar</button>
</div>

## Como a conta é feita

O fullPIERS é um modelo de regressão logística desenvolvido e validado em 2.023 mulheres com PE internadas em centros terciários de países de alta renda, que prediz complicação materna grave ou morte em até 48 horas.[^vondadelszen2011] A equação publicada é:[^vondadelszen2011][^ukah2018]

logit(p) = 2,68 − 0,0541 × IG + 1,23 × DT − 0,0271 × Cr + 0,207 × Plq + 0,00004 × Plq² + 0,0101 × AST − 0,00000305 × AST² + 0,00025 × Cr × Plq − 0,0000699 × Plq × AST − 0,00256 × Plq × SpO<sub>2</sub>

e a probabilidade é p = 1 ÷ (1 + e<sup>−logit</sup>).

- **IG:** idade gestacional na elegibilidade, em semanas (semanas + dias ÷ 7). **DT:** dor torácica ou dispneia (1 se presente, 0 se ausente).
- **Cr:** creatinina em µmol/L; o site converte o valor em mg/dL multiplicando por 88,4. **Plq:** plaquetas em 10<sup>9</sup>/L (é o mesmo número de mil/µL). **AST** em U/L. **SpO<sub>2</sub>** em %.
- Sem oximetria, usa-se 97%, como no desenvolvimento do modelo.[^vondadelszen2011]

O modelo discrimina bem o risco (área sob a curva de 0,88) e manteve desempenho aceitável até 7 dias.[^vondadelszen2011] Na validação externa em países de renda alta, probabilidade ≥ 30% foi um bom ponto de corte para indicar alto risco, mas a calibração piora em serviços com conduta mais intervencionista.[^ukah2018] Não há ponto de corte universal: no Sudeste brasileiro, valores acima de 2,15% já se associaram a desfecho adverso.[^tondello2026] Segundo o protocolo, a tendência na mesma paciente vale mais que o valor isolado.

> [!warning] Limites
> - **Apoio à decisão, nunca critério isolado de parto.**
> - Não se aplica quando a complicação já está instalada (eclâmpsia, HELLP) e não prediz o desfecho do recém-nascido.[^vondadelszen2011]
> - Em um dos artigos de validação o termo plaquetas × AST aparece com sinal positivo e, em outros dois, negativo; esta calculadora usa o negativo. Antes de usar em decisão, confira o resultado na calculadora oficial do grupo (pre-empt.bcchr.ca/monitoring/fullpiers).
> - A conduta é a do protocolo em pré-publicação. O resultado apoia, mas não substitui, o julgamento clínico no momento do atendimento.

[^vondadelszen2011]: von Dadelszen P, Payne B, Li J, Ansermino JM, Broughton Pipkin F, Côté AM, et al. Prediction of adverse maternal outcomes in pre-eclampsia: development and validation of the fullPIERS model. Lancet. 2011;377(9761):219-27. doi:10.1016/S0140-6736(10)61351-7
[^ukah2018]: Ukah UV, Payne B, Karjalainen H, Kortelainen E, Seed PT, Conti-Ramsden FI, et al. Temporal and external validation of the fullPIERS model for the prediction of adverse maternal outcomes in women with pre-eclampsia. Pregnancy Hypertens. 2019;15:42-50. doi:10.1016/j.preghy.2018.01.004
[^tondello2026]: Tondello GC, Ramos JSC, et al. The burden of medically indicated preterm birth due to preeclampsia and its association to the fullpiers score in a high-risk maternity setting. Rev Bras Ginecol Obstet. 2026. doi:10.61622/rbgo/2026rbgo50
