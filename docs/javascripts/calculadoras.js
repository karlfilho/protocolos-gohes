/* Calculadoras do site — sem dependências, tudo no navegador do usuário (nada é enviado). */
(function () {
  'use strict';

  const DIA = 86400000;

  /* "DD/MM/AAAA" -> dias desde 1970 (UTC), sem fuso horário; null se vazia, incompleta ou inexistente */
  function diaDe(valor) {
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec((valor || '').trim());
    if (!m) return null;
    const d = +m[1], mes = +m[2], a = +m[3];
    const t = new Date(Date.UTC(a, mes - 1, d));
    if (t.getUTCFullYear() !== a || t.getUTCMonth() !== mes - 1 || t.getUTCDate() !== d) return null;
    return Math.round(t.getTime() / DIA);
  }
  /* campo preenchido por inteiro mas com data que não existe (ex.: 31/02/2026) */
  function dataInvalida(valor) {
    return /^\d{2}\/\d{2}\/\d{4}$/.test((valor || '').trim()) && diaDe(valor) === null;
  }
  function dataDe(dias) {
    const d = new Date(dias * DIA);
    const p = (n) => String(n).padStart(2, '0');
    return `${p(d.getUTCDate())}/${p(d.getUTCMonth() + 1)}/${d.getUTCFullYear()}`;
  }
  function hojeBR() {
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`;
  }
  /* máscara dd/mm/aaaa: aceita só dígitos e põe as barras sozinha */
  function mascararData(e) {
    const i = e.target;
    if (!i.classList || !i.classList.contains('calc-data')) return;
    const dig = i.value.replace(/\D/g, '').slice(0, 8);
    let v = dig;
    if (dig.length > 4) v = `${dig.slice(0, 2)}/${dig.slice(2, 4)}/${dig.slice(4)}`;
    else if (dig.length > 2) v = `${dig.slice(0, 2)}/${dig.slice(2)}`;
    if (v !== i.value) i.value = v;
  }
  /* marca como inválidos (aria-invalid + borda vermelha) os campos com erro; limpa os demais */
  function marcarInvalidos(raiz, ids) {
    raiz.querySelectorAll('input').forEach((i) => {
      if (ids.has(i.id)) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid');
    });
  }
  function numero(valor) {
    const t = String(valor || '').trim().replace(',', '.');
    return t === '' ? null : Number(t);
  }
  function ig(dias) {
    const s = Math.floor(dias / 7), r = dias % 7;
    const sem = s === 1 ? 'semana' : 'semanas', dia = r === 1 ? 'dia' : 'dias';
    return `<strong>${s} ${sem} e ${r} ${dia}</strong> (${s}+${r})`;
  }

  /* ACOG Committee Opinion 700 (2017), Tabela 1: diferença entre USG e DUM que justifica redatar,
     pela IG calculada pela DUM no dia da USG (em dias) */
  const REDATAR = [
    { ate: 62, limite: 5, nome: 'até 8+6' },
    { ate: 97, limite: 7, nome: '9+0 a 13+6' },
    { ate: 111, limite: 7, nome: '14+0 a 15+6' },
    { ate: 153, limite: 10, nome: '16+0 a 21+6' },
    { ate: 195, limite: 14, nome: '22+0 a 27+6' },
    { ate: Infinity, limite: 21, nome: '28+0 ou mais',
      alerta: 'No terceiro trimestre, redatar arrisca mascarar um feto com restrição de crescimento: a decisão exige avaliar o quadro clínico completo e vigilância próxima.' },
  ];

  /* INTERGROWTH-21st (Papageorghiou et al., 2014): IG em dias a partir do CCN em mm, válida de 15 a 95 mm */
  function igPorCCN(ccn) {
    return 40.9041 + 3.21585 * Math.sqrt(ccn) + 0.348956 * ccn;
  }

  function iniciarIG(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);
    const ref = $('ig-ref');
    if (!ref.value) ref.value = hojeBR();

    function calcular() {
      const hoje = diaDe(ref.value);
      const saida = [], ruins = new Set();
      let dumDUM = null, dumUSG = null;
      [['ig-ref', 'de referência'], ['ig-dum', 'da DUM'], ['ig-usg-data', 'da USG']].forEach(([id, nome]) => {
        if (dataInvalida($(id).value)) { ruins.add(id); saida.push(`<p class="calc-erro">A data ${nome} não existe. Confira o dia e o mês.</p>`); }
      });

      /* 1. Pela DUM */
      const dum = diaDe($('ig-dum').value);
      if (dum !== null && hoje !== null) {
        const d = hoje - dum;
        if (d < 0) { ruins.add('ig-dum'); saida.push('<p class="calc-erro">A DUM é posterior à data de referência.</p>'); }
        else if (d > 44 * 7) { ruins.add('ig-dum'); saida.push('<p class="calc-erro">A DUM resulta em mais de 44 semanas. Confira a data.</p>'); }
        else {
          dumDUM = dum;
          saida.push(`<p><span class="calc-rotulo">Pela DUM</span> ${ig(d)} · DPP <strong>${dataDe(dum + 280)}</strong></p>`);
        }
      }

      /* 2. Pela USG: data do exame + IG no exame (informada ou pelo CCN) */
      const exame = diaDe($('ig-usg-data').value);
      const ccnTxt = $('ig-ccn').value.replace(',', '.');
      const sem = $('ig-usg-sem').value, dia = $('ig-usg-dia').value;
      let igExame = null, origem = '';
      if (ccnTxt !== '') {
        const ccn = parseFloat(ccnTxt);
        if (isNaN(ccn) || ccn < 15 || ccn > 84) {
          ruins.add('ig-ccn');
          saida.push('<p class="calc-erro">O CCN precisa estar entre 15 e 84 mm. Abaixo de 15 mm, a fórmula do INTERGROWTH-21st não vale; acima de 84 mm (cerca de 14 semanas), o CCN perde precisão e a datação usa outras medidas (DBP, CC, CA, CF). Fora dessa faixa, use a IG do laudo.</p>');
        } else {
          igExame = Math.round(igPorCCN(ccn));
          origem = `CCN ${ccn.toLocaleString('pt-BR')} mm → ${ig(igExame)} no dia do exame (INTERGROWTH-21st)`;
        }
      } else if (sem !== '') {
        const s = parseInt(sem, 10), r = dia === '' ? 0 : parseInt(dia, 10);
        if (isNaN(s) || isNaN(r) || s < 0 || s > 44 || r < 0 || r > 6) {
          if (isNaN(s) || s < 0 || s > 44) ruins.add('ig-usg-sem');
          if (isNaN(r) || r < 0 || r > 6) ruins.add('ig-usg-dia');
          saida.push('<p class="calc-erro">IG do laudo inválida: semanas de 0 a 44 e dias de 0 a 6.</p>');
        }
        else { igExame = s * 7 + r; origem = `IG do laudo: ${ig(igExame)} no dia do exame`; }
      }
      if (igExame !== null) {
        if (exame === null) { ruins.add('ig-usg-data'); saida.push('<p class="calc-erro">Informe a data da USG.</p>'); }
        else if (hoje !== null) {
          const d = hoje - exame + igExame;
          if (exame > hoje) { ruins.add('ig-usg-data'); saida.push('<p class="calc-erro">A data da USG é posterior à data de referência.</p>'); }
          else {
            dumUSG = exame - igExame;
            saida.push(`<p><span class="calc-rotulo">Pela USG</span> ${ig(d)} · DPP <strong>${dataDe(dumUSG + 280)}</strong><br><small>${origem}, em ${dataDe(exame)}.</small></p>`);
          }
        }
      }

      /* 3. Comparação e redatação pela tabela da ACOG (Committee Opinion 700, 2017) */
      if (dumDUM !== null && dumUSG !== null) {
        const dif = dumUSG - dumDUM;   /* positivo: a DUM dá IG maior que a USG */
        const abs = Math.abs(dif), d = (n) => `${n} ${n === 1 ? 'dia' : 'dias'}`;
        const txt = dif === 0 ? 'As duas datações coincidem.'
          : `A IG pela DUM está <strong>${d(abs)} ${dif > 0 ? 'à frente' : 'atrás'}</strong> da IG pela USG.`;
        const igDumNoExame = exame - dumDUM;   /* a tabela da ACOG usa a IG pela DUM no dia da USG */
        const faixa = REDATAR.find((f) => igDumNoExame <= f.ate);
        let conduta = '';
        if (igDumNoExame < 0) {
          conduta = 'A USG é anterior à DUM informada: confira as datas.';
        } else if (faixa) {
          const s = Math.floor(igDumNoExame / 7), r = igDumNoExame % 7;
          const base = `A USG foi feita com ${s}+${r} pela DUM; nessa faixa (${faixa.nome}), a ACOG recomenda adotar a datação da USG quando a diferença passa de ${d(faixa.limite)}.`;
          conduta = abs > faixa.limite
            ? `${base} <strong>A diferença passa do limite: adotar a datação da USG.</strong>`
            : `${base} <strong>A diferença está dentro do limite.</strong> Mudar a datação por diferenças menores é opcional e depende da IG do exame e da confiabilidade da DUM.`;
          if (faixa.alerta) conduta += ` ${faixa.alerta}`;
        }
        saida.push(`<p class="calc-nota">${txt} ${conduta}</p>`);
      }

      marcarInvalidos(raiz, ruins);
      $('ig-resultado').innerHTML = saida.length ? saida.join('')
        : '<p class="calc-vazio">Preencha a DUM, a USG ou as duas.</p>';
    }

    raiz.addEventListener('input', (e) => { mascararData(e); calcular(); });
    $('ig-limpar').addEventListener('click', () => {
      raiz.querySelectorAll('input').forEach((i) => { if (i !== ref) i.value = ''; });
      ref.value = hojeBR();
      calcular();
    });
    calcular();
  }

  /* ---------- Peso fetal estimado (Hadlock 1985) e percentil (Hadlock 1991) ---------- */

  /* Hadlock et al., 1985: log10(PFE em g), medidas em cm. A ordem define a preferência. */
  const FORMULAS = [
    { nome: 'CC, CA, CF e DBP', usa: ['dbp', 'cc', 'ca', 'cf'],
      f: (m) => 1.3596 + 0.0064 * m.cc + 0.0424 * m.ca + 0.174 * m.cf + 0.00061 * m.dbp * m.ca - 0.00386 * m.ca * m.cf },
    { nome: 'CC, CA e CF', usa: ['cc', 'ca', 'cf'],
      f: (m) => 1.326 - 0.00326 * m.ca * m.cf + 0.0107 * m.cc + 0.0438 * m.ca + 0.158 * m.cf },
    { nome: 'DBP, CA e CF', usa: ['dbp', 'ca', 'cf'],
      f: (m) => 1.335 + 0.0316 * m.dbp + 0.0457 * m.ca + 0.1623 * m.cf - 0.0034 * m.ca * m.cf },
    { nome: 'CA e CF', usa: ['ca', 'cf'],
      f: (m) => 1.304 + 0.05281 * m.ca + 0.1938 * m.cf - 0.004 * m.ca * m.cf },
  ];

  /* Hadlock et al., 1991: mediana do peso (g) para a IG em semanas; DP uniforme de 12,7% */
  function medianaHadlock(semanas) {
    return Math.exp(0.578 + 0.332 * semanas - 0.00354 * semanas * semanas);
  }
  /* distribuição normal acumulada (Abramowitz e Stegun 26.2.17) */
  function phi(z) {
    const t = 1 / (1 + 0.2316419 * Math.abs(z));
    const d = 0.3989422804014327 * Math.exp(-z * z / 2);
    const p = d * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
    return z > 0 ? 1 - p : p;
  }
  function gramas(g) {
    return Math.round(g).toLocaleString('pt-BR') + ' g';
  }

  function iniciarPFE(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);

    function calcular() {
      const saida = [];
      const m = {}, erros = [], ruins = new Set();
      [['dbp', 'DBP'], ['cc', 'CC'], ['ca', 'CA'], ['cf', 'CF']].forEach(([k, nome]) => {
        const v = numero($('pfe-' + k).value);
        if (v === null) return;
        if (isNaN(v) || v <= 0 || v > 500) { ruins.add('pfe-' + k); erros.push(`${nome} inválido.`); }
        else m[k] = v / 10;      /* mm -> cm */
      });
      erros.forEach((e) => saida.push(`<p class="calc-erro">${e} Informe a medida em milímetros.</p>`));

      const formula = FORMULAS.find((f) => f.usa.every((k) => k in m));
      let pfe = null;
      if (!erros.length && formula) {
        pfe = Math.pow(10, formula.f(m));
        saida.push(`<p><span class="calc-rotulo">PFE</span> <strong>${gramas(pfe)}</strong><br><small>Hadlock 1985, fórmula com ${formula.nome}.</small></p>`);
      } else if (!erros.length && Object.keys(m).length) {
        saida.push('<p class="calc-erro">Informe pelo menos a CA e o CF.</p>');
      }

      const sem = $('pfe-sem').value, dia = $('pfe-dia').value;
      if (sem !== '') {
        const s = parseInt(sem, 10), r = dia === '' ? 0 : parseInt(dia, 10);
        if (isNaN(s) || isNaN(r) || r < 0 || r > 6 || s < 10 || s > 40 || (s === 40 && r > 0)) {
          if (isNaN(s) || s < 10 || s > 40) ruins.add('pfe-sem');
          if (isNaN(r) || r < 0 || r > 6 || (s === 40 && r > 0)) ruins.add('pfe-dia');
          saida.push('<p class="calc-erro">A curva de Hadlock vai de 10 a 40 semanas: semanas de 10 a 40 e dias de 0 a 6.</p>');
        } else {
          const igSem = s + r / 7, med = medianaHadlock(igSem);
          const p10 = med * (1 - 1.2816 * 0.127), p90 = med * (1 + 1.2816 * 0.127);
          let linha = `<p><span class="calc-rotulo">Curva</span> mediana para ${s}+${r}: <strong>${gramas(med)}</strong> · p10 ${gramas(p10)} · p90 ${gramas(p90)}</p>`;
          if (pfe !== null) {
            const z = (pfe / med - 1) / 0.127, pc = phi(z) * 100;
            const txt = pc < 1 ? '< 1' : pc > 99 ? '> 99' : String(Math.round(pc));
            const faixa = pc < 10 ? ' — abaixo do p10' : pc > 90 ? ' — acima do p90' : '';
            linha = `<p><span class="calc-rotulo">Percentil</span> <strong>${txt}</strong>${faixa}</p>` + linha;
          }
          saida.push(linha);
        }
      }

      marcarInvalidos(raiz, ruins);
      $('pfe-resultado').innerHTML = saida.length ? saida.join('')
        : '<p class="calc-vazio">Preencha as medidas e a idade gestacional.</p>';
    }

    raiz.addEventListener('input', calcular);
    $('pfe-limpar').addEventListener('click', () => {
      raiz.querySelectorAll('input').forEach((i) => { i.value = ''; });
      calcular();
    });
    calcular();
  }

  /* ---------- Hemorragia pós-parto: risco (OPAS 2018) e índice de choque (FIGO 2022 e outros) ---------- */

  /* Faixas do índice de choque (FC ÷ PAS) e conduta: Quadro 5 do protocolo, adaptado de OPAS 2018,
     El Ayadi 2016, Nathan 2015 e FIGO 2022. A linha 'habitual' é a faixa esperada na puérpera (FIGO 2022). */
  const FAIXAS_IC = [
    { id: 'ic-17', de: 1.7, nome: '≥ 1,7', txt: 'alto risco de desfecho materno adverso',
      conduta: 'Como acima; controle cirúrgico do foco sem demora; UTI.' },
    { id: 'ic-14', de: 1.4, nome: '≥ 1,4', txt: 'necessidade de terapêutica agressiva, com urgência',
      conduta: 'Acionar o Alerta Vermelho; anestesiologista na sala; preparar a sala cirúrgica do CO.' },
    { id: 'ic-10', de: 1.0, nome: '> 1', txt: 'sinal hemodinâmico anormal', estrito: true,
      conduta: 'Com perda ≥ 300 mL, é HPP: iniciar o pacote de primeira resposta (T0).' },
    { id: 'ic-09', de: 0.9, nome: '≥ 0,9', txt: 'risco de transfusão',
      conduta: 'Reavaliar a perda e o foco; avisar a agência transfusional.' },
    { id: 'ic-00', de: 0, nome: '< 0,9', txt: 'dentro do esperado (habitual na puérpera: 0,7 a 0,9)',
      conduta: 'Sem conduta específica pelo índice; seguir a vigilância pós-parto de rotina.' },
  ];

  function iniciarRiscoHPP(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);
    const marcados = (grupo) => [...raiz.querySelectorAll(`input[data-risco="${grupo}"]:checked`)];
    function calcular() {
      const altos = marcados('alto'), medios = marcados('medio');
      const hto = raiz.querySelector('#hpp-r-hto');
      /* hematócrito < 30% só conta como alto risco "com outro fator de risco" */
      const outros = altos.filter((i) => i !== hto).length + medios.length;
      const altosValidos = altos.filter((i) => i !== hto || outros > 0);
      const motivos = altosValidos.map((i) => i.dataset.nome);
      if (medios.length >= 2) motivos.push(`${medios.length} fatores de médio risco`);
      const caixa = $('hpp-risco');
      if (!altos.length && !medios.length) {
        caixa.innerHTML = '<p class="calc-vazio">Marque os fatores presentes na admissão.</p>';
      } else if (motivos.length) {
        caixa.innerHTML = `<p><span class="calc-rotulo">Risco</span> <strong>ALTO risco para HPP</strong><br><small>${motivos.join('; ')}</small></p>`
          + '<p class="calc-nota"><strong>Conduta na gestante de alto risco:</strong></p><ul>'
          + ['Acesso venoso periférico calibroso (16G)', 'Hemograma e coagulograma na admissão', 'Reserva de 2 concentrados de hemácias',
            'Avisar o anestesiologista e a agência transfusional antes do parto', 'Observação pós-parto em local com monitorização']
            .map((t) => `<li>${t}</li>`).join('') + '</ul>';
      } else {
        caixa.innerHTML = '<p><span class="calc-rotulo">Risco</span> <strong>Sem critério de alto risco</strong>'
          + `<br><small>${medios.length ? '1 fator de médio risco (dois ou mais = alto risco)' : 'o hematócrito < 30% só conta como alto risco com outro fator de risco'}</small></p>`
          + '<p class="calc-nota">Segue as medidas universais: uterotônico profilático, medida da perda e vigilância pós-parto.</p>';
      }
    }
    raiz.addEventListener('input', calcular);
    $('hpp-limpar-risco').addEventListener('click', () => {
      raiz.querySelectorAll('input').forEach((i) => { i.checked = false; });
      calcular();
    });
    calcular();
  }

  function iniciarIC(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);
    function calcular() {
      const fc = numero($('hpp-fc').value), pas = numero($('hpp-pas').value);
      const ruins = new Set(), saida = [];
      if (fc !== null && (isNaN(fc) || fc <= 0 || fc > 300)) { ruins.add('hpp-fc'); saida.push('<p class="calc-erro">FC inválida.</p>'); }
      if (pas !== null && (isNaN(pas) || pas <= 0 || pas > 300)) { ruins.add('hpp-pas'); saida.push('<p class="calc-erro">PAS inválida: informe um valor maior que zero.</p>'); }
      marcarInvalidos(raiz, ruins);
      let ativa = null;
      if (!ruins.size && fc !== null && pas !== null) {
        const ic = fc / pas, icc = ic + 1e-9;      /* evita 0,8999… por arredondamento binário */
        const faixa = FAIXAS_IC.find((f) => (f.estrito ? ic > f.de + 1e-9 : icc >= f.de));
        ativa = faixa.id;
        saida.push(`<p><span class="calc-rotulo">Índice de choque</span> <strong>${ic.toFixed(2).replace('.', ',')}</strong> — ${faixa.txt}</p>`
          + `<p class="calc-nota"><strong>Conduta:</strong> ${faixa.conduta}</p>`);
      }
      $('hpp-resultado').innerHTML = saida.length ? saida.join('')
        : '<p class="calc-vazio">Informe a FC e a PAS.</p>';
      raiz.querySelectorAll('.calc-faixas tr[data-faixa]').forEach((tr) => {
        tr.classList.toggle('calc-faixa-ativa', tr.dataset.faixa === ativa);
      });
    }
    raiz.addEventListener('input', calcular);
    $('hpp-limpar-ic').addEventListener('click', () => { raiz.querySelectorAll('input').forEach((i) => { i.value = ''; }); calcular(); });
    calcular();
  }

  /* ---------- Relação proteína/creatinina urinária (RBEHG 2025; CAISM 2024): corte de 0,3 mg/mg ---------- */

  function iniciarRPC(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);
    function calcular() {
      const p = numero($('rpc-prot').value), c = numero($('rpc-creat').value);
      const ruins = new Set(), saida = [];
      if (p !== null && (isNaN(p) || p < 0 || p > 100000)) { ruins.add('rpc-prot'); saida.push('<p class="calc-erro">Proteína urinária inválida.</p>'); }
      if (c !== null && (isNaN(c) || c <= 0 || c > 10000)) { ruins.add('rpc-creat'); saida.push('<p class="calc-erro">Creatinina urinária inválida: informe um valor maior que zero.</p>'); }
      marcarInvalidos(raiz, ruins);
      if (!ruins.size && p !== null && c !== null) {
        const r = p / c;
        const txt = r >= 0.3
          ? 'Atinge o critério de proteinúria da pré-eclâmpsia (RPC ≥ 0,3 mg/mg).'
          : 'Abaixo de 0,3 mg/mg: não atinge o critério de proteinúria. Isso não exclui pré-eclâmpsia, que também se diagnostica por disfunção orgânica sem proteinúria.';
        saida.push(`<p><span class="calc-rotulo">RPC</span> <strong>${r.toFixed(2).replace('.', ',')} mg/mg</strong></p><p class="calc-nota">${txt}</p>`);
      }
      $('rpc-resultado').innerHTML = saida.length ? saida.join('')
        : '<p class="calc-vazio">Preencha a proteína e a creatinina da mesma amostra de urina.</p>';
    }
    raiz.addEventListener('input', calcular);
    $('rpc-limpar').addEventListener('click', () => { raiz.querySelectorAll('input').forEach((i) => { i.value = ''; }); calcular(); });
    calcular();
  }

  function iniciarFullPIERS(raiz) {
    const $ = (id) => raiz.querySelector('#' + id);
    function calcular() {
      const campos = [['fp-ig', 'Semanas', 20, 42], ['fp-plq', 'Plaquetas', 1, 1500], ['fp-cr', 'Creatinina', 0.1, 20], ['fp-ast', 'AST', 1, 10000]];
      const v = {}, ruins = new Set(), saida = [];
      campos.forEach(([id, nome, mn, mx]) => {
        v[id] = numero($(id).value);
        if (v[id] !== null && (isNaN(v[id]) || v[id] < mn || v[id] > mx)) { ruins.add(id); saida.push(`<p class="calc-erro">${nome} fora do intervalo esperado (${String(mn).replace('.', ',')} a ${mx}).</p>`); }
      });
      let dias = numero($('fp-igd').value);
      if (dias !== null && (isNaN(dias) || dias < 0 || dias > 6 || !Number.isInteger(dias))) { ruins.add('fp-igd'); saida.push('<p class="calc-erro">Dias: informe um número inteiro de 0 a 6.</p>'); }
      if (v['fp-ig'] !== null && !Number.isInteger(v['fp-ig']) && !ruins.has('fp-ig')) { ruins.add('fp-ig'); saida.push('<p class="calc-erro">Semanas: informe um número inteiro; os dias vão no campo ao lado.</p>'); }
      let spo2 = numero($('fp-spo2').value);
      if (spo2 !== null && (isNaN(spo2) || spo2 < 50 || spo2 > 100)) { ruins.add('fp-spo2'); saida.push('<p class="calc-erro">SpO2 fora do intervalo esperado (50 a 100).</p>'); }
      marcarInvalidos(raiz, ruins);
      if (!ruins.size && campos.every(([id]) => v[id] !== null)) {
        const usou97 = spo2 === null; if (usou97) spo2 = 97;
        const ig = v['fp-ig'] + (dias || 0) / 7, plq = v['fp-plq'], cr = v['fp-cr'] * 88.4, ast = v['fp-ast'], dt = $('fp-dor').checked ? 1 : 0;
        const logit = 2.68 - 5.41e-2 * ig + 1.23 * dt - 2.71e-2 * cr + 2.07e-1 * plq + 4.00e-5 * plq * plq
          + 1.01e-2 * ast - 3.05e-6 * ast * ast + 2.50e-4 * cr * plq - 6.99e-5 * plq * ast - 2.56e-3 * plq * spo2;
        const pc = 100 / (1 + Math.exp(-logit));
        const txt = pc < 0.1 ? '< 0,1' : pc.toFixed(pc < 10 ? 2 : 1).replace('.', ',');
        saida.push(`<p><span class="calc-rotulo">Risco em 48 h</span> <strong>${txt}%</strong></p>`
          + (usou97 ? '<p class="calc-nota">SpO2 não informada: usado 97%.</p>' : '')
          + '<p class="calc-nota">Referências: ≥ 30% = alto risco (validação externa); no Sudeste brasileiro, > 2,15% já se associou a desfecho adverso. Compare com o valor anterior da mesma paciente: a tendência importa mais que o valor isolado.</p>');
      }
      $('fp-resultado').innerHTML = saida.length ? saida.join('')
        : '<p class="calc-vazio">Preencha idade gestacional, plaquetas, creatinina e AST.</p>';
    }
    raiz.addEventListener('input', calcular);
    raiz.addEventListener('change', calcular);
    $('fp-limpar').addEventListener('click', () => { raiz.querySelectorAll('input').forEach((i) => { if (i.type === 'checkbox') i.checked = false; else i.value = ''; }); calcular(); });
    calcular();
  }

  function iniciar() {
    document.querySelectorAll('.calc-ig').forEach(iniciarIG);
    document.querySelectorAll('.calc-pfe').forEach(iniciarPFE);
    document.querySelectorAll('.calc-risco').forEach(iniciarRiscoHPP);
    document.querySelectorAll('.calc-ic').forEach(iniciarIC);
    document.querySelectorAll('.calc-rpc').forEach(iniciarRPC);
    document.querySelectorAll('.calc-fullpiers').forEach(iniciarFullPIERS);
  }
  if (typeof document$ !== 'undefined') document$.subscribe(iniciar);
  else document.addEventListener('DOMContentLoaded', iniciar);
})();
