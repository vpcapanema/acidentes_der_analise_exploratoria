/* Painel Integrado de Sinistros e Vítimas — DER/SP
 * Filtragem cruzada: todo filtro (controles, clique em gráfico, área do mapa,
 * clique em município) recalcula mapa, indicadores, gráficos e tabela.
 * Cada gráfico ignora o próprio filtro para manter as demais categorias visíveis
 * (destacando as selecionadas), como no "cross-highlight" do Power BI.
 */
(() => {
  'use strict';

  // ---------------------------------------------------------------- constantes
  // Cores dos dados: lidas do registro único em static/painel.css (:root --pn-*).
  // Mesmo dado = mesma cor no mapa, nos gráficos, nos cartões e nas legendas.
  let COR_SEV, COR_TOTAL, COR_ANO, RAMPA, COR_EQUIP, COR_SEM_DADO, COR_MALHA;
  // rampa sequencial de um único matiz gerada da cor-base do dado (a mesma dos gráficos/cartões):
  // 4 tons claros → cor-base (5º tom) → 2 tons escuros
  function rampaDe(base) {
    const h = base.replace('#', ''), rgb = [0, 2, 4].map((k) => parseInt(h.slice(k, k + 2), 16));
    const mix = (alvo, t) => '#' + rgb.map((c) => Math.round(c + (alvo - c) * t).toString(16).padStart(2, '0')).join('');
    return [mix(255, 0.88), mix(255, 0.68), mix(255, 0.46), mix(255, 0.24), base, mix(0, 0.22), mix(0, 0.42)];
  }
  function carregarCores() {
    const css = getComputedStyle(document.documentElement);
    const v = (n) => css.getPropertyValue(n).trim();
    COR_SEV = [0, 1, 2].map((k) => v(`--pn-sev-${k}`));
    COR_TOTAL = v('--pn-total');
    RAMPA = { total: rampaDe(COR_TOTAL), sev0: rampaDe(COR_SEV[0]), sev1: rampaDe(COR_SEV[1]), sev2: rampaDe(COR_SEV[2]) };
    COR_ANO = new Proxy({}, { get: (_, a) => v(`--pn-ano-${a}`) || COR_TOTAL });
    COR_EQUIP = { 1: v('--pn-equip-sim'), 0: v('--pn-equip-nao'), 2: v('--pn-equip-si') };
    COR_SEM_DADO = v('--pn-sem-dado');
    COR_MALHA = { dup: v('--pn-malha-dup'), simples: v('--pn-malha-simples') };
  }
  const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
  const MESES_LONGOS = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
  const DIAS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
  const CLS_CURTO = ['Sem vítima', 'Com vítima', 'Com vítima fatal'];
  const GRAV_CURTO = ['Leve', 'Grave', 'Fatal'];
  const FONTE = 'Roboto, Arial, sans-serif';
  const TXT = '#1c3d59', MUDO = '#5a6570', GRADE = '#e6ebf0';
  const fmt = new Intl.NumberFormat('pt-BR');
  const fmt1 = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const $ = (s, r = document) => r.querySelector(s);

  // ------------------------------------------------------------------ estado
  let D, N, E;                    // dados brutos, nº de eventos, colunas derivadas
  const F = {};                   // filtros: chave -> Set | {min,max} | bounds
  let falhas, chaveFalha;         // nº de filtros que reprovam cada evento / qual
  let mapa, camadaPontos, camadaCalor, camadaMun, modoMapa = 'trechos', filtrarArea = false;
  let munGeo = null, malhaGeo = null, camadaMalha = null, camadaRef = null, mostrarRef = true;
  const RENDER_LINHAS = L.canvas({ padding: 0.3, tolerance: 6 });
  // Classes de sinistro exibidas NO MAPA (botões da barra do mapa; não alteram os filtros do painel)
  const VIS = new Set([0, 1, 2]);
  const segCls = new Map(); // subtrecho selecionado -> classe clicada no gráfico (0 sem vítima, 1 com vítima, 2 fatal)
  const idxVis = (i) => VIS.has(D.ev.cls[i]);
  // rampa de um tom só: a da classe quando só uma está ativa; o azul-marinho do cartão "Total" quando há várias
  const rampaVis = () => (VIS.size === 1 ? RAMPA['sev' + [...VIS][0]] : RAMPA.total);

  const ROTULOS = {
    ano: 'Ano', mes: 'Mês', ym: 'Mês/ano', reg: 'Regional', rod: 'Rodovia', km: 'Km',
    tipo: 'Tipo de sinistro', cls: 'Classificação', sent: 'Sentido', mun: 'Município',
    uba: 'UBA', veic: 'Veículo envolvido', tveic: 'Veículo da vítima', dow: 'Dia da semana',
    hora: 'Hora', periodo: 'Período', area: 'Área do mapa', sel: 'Seleção da tabela',
    adm: 'Administração da via', pista: 'Tipo de pista', seg: 'Subtrecho da malha',
  };

  // -------------------------------------------------------------- utilidades
  const diaDe = (min) => Math.floor(min / 1440);
  const dataTxt = (min) => { const d = new Date(min * 60000); return d.toISOString().slice(0, 10).split('-').reverse().join('/'); };
  const horaTxt = (min) => new Date(min * 60000).toISOString().slice(11, 16);
  const kmTxt = (v) => (v == null ? '—' : fmt1.format(v / 10));
  const pct = (a, b) => (b ? (100 * a / b) : 0);
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  function derivar() {
    const ev = D.ev;
    N = ev.prot.length;
    E = {
      ano: new Int16Array(N), mes: new Int8Array(N), ym: new Int16Array(N), dow: new Int8Array(N),
      hora: new Int8Array(N), dia: new Int32Array(N), vit: new Int32Array(N),
      lat: new Float32Array(N), lon: new Float32Array(N), temGeo: new Uint8Array(N),
    };
    for (let i = 0; i < N; i++) {
      const d = new Date(ev.t[i] * 60000);
      E.ano[i] = d.getUTCFullYear(); E.mes[i] = d.getUTCMonth() + 1;
      E.ym[i] = (E.ano[i] - 2023) * 12 + E.mes[i] - 1;
      E.dow[i] = d.getUTCDay(); E.hora[i] = d.getUTCHours(); E.dia[i] = diaDe(ev.t[i]);
      E.vit[i] = ev.L[i] + ev.G[i] + ev.F[i];
      if (ev.lat[i] != null) { E.lat[i] = ev.lat[i] / 1e5; E.lon[i] = ev.lon[i] / 1e5; E.temGeo[i] = 1; }
    }
    E.anos = [...new Set(E.ano)].sort();
    E.nYm = (E.anos[E.anos.length - 1] - 2023 + 1) * 12;
    // vítimas do cadastro individual ligadas ao evento
    E.vitPorEv = new Map();
    D.vit.ev.forEach((e, j) => { if (!E.vitPorEv.has(e)) E.vitPorEv.set(e, []); E.vitPorEv.get(e).push(j); });
    E.chavesVeic = D.dic.veic.map((v) => v.k);
    // atributos da malha do DER ligados a cada sinistro
    E.adm = []; E.pista = []; E.segAdm = new Int8Array(N).fill(-1); E.segPista = new Int8Array(N).fill(-1);
    if (malhaGeo) {
      const P = malhaGeo.features.map((f) => f.properties);
      E.adm = [...new Set(P.map((p) => p.adm || 'Sem informação'))].sort();
      E.pista = [...new Set(P.map((p) => p.pista || 'Sem informação'))].sort();
      E.segP = P;
      E.extAdm = new Array(E.adm.length).fill(0); E.extPista = new Array(E.pista.length).fill(0);
      P.forEach((p) => { if (p.tipo !== 'Eixo') return; E.extAdm[E.adm.indexOf(p.adm || 'Sem informação')] += p.ext; E.extPista[E.pista.indexOf(p.pista || 'Sem informação')] += p.ext; });
      P.forEach((p) => { p._adm = E.adm.indexOf(p.adm || 'Sem informação'); p._pista = E.pista.indexOf(p.pista || 'Sem informação'); });
      for (let i = 0; i < N; i++) { const sg = ev.seg[i]; if (sg >= 0) { E.segAdm[i] = P[sg]._adm; E.segPista[i] = P[sg]._pista; } }
    }
  }

  // ----------------------------------------------------------- filtragem
  function teste(chave) {
    const ev = D.ev, f = F[chave];
    switch (chave) {
      case 'ano': return (i) => f.has(E.ano[i]);
      case 'mes': return (i) => f.has(E.mes[i]);
      case 'ym': return (i) => f.has(E.ym[i]);
      case 'dow': return (i) => f.has(E.dow[i]);
      case 'hora': return (i) => f.has(E.hora[i]);
      case 'reg': case 'rod': case 'tipo': case 'cls': case 'sent': case 'mun': case 'uba':
        return (i) => f.has(ev[chave][i]);
      case 'km': return (i) => ev.km[i] != null && ev.km[i] >= f.min * 10 && ev.km[i] <= f.max * 10;
      case 'periodo': return (i) => E.dia[i] >= f.min && E.dia[i] <= f.max;
      case 'veic': return (i) => { for (const k of f) if (ev['v_' + k][i] > 0) return true; return false; };
      case 'tveic': return (i) => { const l = E.vitPorEv.get(i); if (!l) return false; for (const j of l) if (f.has(D.vit.tveic[j])) return true; return false; };
      case 'area': return (i) => E.temGeo[i] && f.contains([E.lat[i], E.lon[i]]);
      case 'sel': return (i) => f.has(i);
      case 'adm': return (i) => f.has(E.segAdm[i]);
      case 'pista': return (i) => f.has(E.segPista[i]);
      case 'seg': return (i) => f.has(ev.seg[i]);
      default: return () => true;
    }
  }

  function aplicar() {
    falhas = new Uint8Array(N); chaveFalha = new Array(N);
    for (const chave of Object.keys(F)) {
      const t = teste(chave);
      for (let i = 0; i < N; i++) if (!t(i)) { falhas[i]++; chaveFalha[i] = chave; }
    }
  }
  /** passa em todos os filtros, exceto (opcionalmente) os informados */
  const passa = (i, exceto) => falhas[i] === 0 || (exceto && falhas[i] === 1 && exceto.includes(chaveFalha[i]));

  function alternar(chave, valor, unico = false) {
    if (!(F[chave] instanceof Set)) F[chave] = new Set();
    const s = F[chave];
    if (s.has(valor)) s.delete(valor); else { if (unico) s.clear(); s.add(valor); }
    if (!s.size) delete F[chave];
    atualizar();
  }
  function definir(chave, valor) { if (valor == null) delete F[chave]; else F[chave] = valor; atualizar(); }

  // ----------------------------------------------------------- atualização
  const atualizar = debounce(() => {
    aplicar();
    sincronizarControles();
    desenharChips();
    desenharKpis();
    desenharPeriodos();
    desenharMapa();
    desenharGraficos();
    Tabela.recarregar();
  }, 30);

  /** período (data inicial a final) dos sinistros que atendem aos filtros, no título de cada gráfico */
  function desenharPeriodos() {
    let tMin = Infinity, tMax = -Infinity;
    for (let i = 0; i < N; i++) {
      if (falhas[i]) continue;
      const t = D.ev.t[i]; if (t < tMin) tMin = t; if (t > tMax) tMax = t;
    }
    const txt = tMin === Infinity ? 'sem sinistros no filtro atual' : `${dataTxt(tMin)} a ${dataTxt(tMax)}`;
    for (const sp of document.querySelectorAll('.pn-periodo')) sp.textContent = txt;
  }
  function prepararPeriodos() {
    for (const corpo of document.querySelectorAll('.pn-card__corpo')) {
      if (!corpo.querySelector('.pn-grafico')) continue;
      const rot = corpo.previousElementSibling;
      if (!rot || !rot.classList.contains('pn-card__rotulo') || rot.querySelector('.pn-periodo')) continue;
      const sp = document.createElement('span'); sp.className = 'pn-periodo';
      const extra = rot.querySelector('.pn-card__extra');
      extra ? rot.insertBefore(sp, extra) : rot.appendChild(sp);
    }
  }

  // ----------------------------------------------------------- controles
  function preencherSelect(sel, opcoes, rotuloTodos = 'Todos') {
    sel.innerHTML = `<option value="">${rotuloTodos}</option>` + opcoes.map(([v, t]) => `<option value="${v}">${t}</option>`).join('');
  }
  function contarPor(arr) { const c = new Map(); for (const v of arr) c.set(v, (c.get(v) || 0) + 1); return c; }

  function montarControles() {
    const dic = D.dic, ev = D.ev;
    preencherSelect($('#f-ano'), E.anos.map((a) => [a, a]));
    preencherSelect($('#f-mes'), MESES_LONGOS.map((m, i) => [i + 1, m]));
    preencherSelect($('#f-reg'), dic.reg.map((r, i) => [i, r]).sort((a, b) => a[1].localeCompare(b[1])));
    const cRod = contarPor(ev.rod);
    preencherSelect($('#f-rod'), dic.rod.map((r, i) => [i, `${r} (${fmt.format(cRod.get(i) || 0)})`]).sort((a, b) => dic.rod[a[0]].localeCompare(dic.rod[b[0]], 'pt-BR', { numeric: true })));
    preencherSelect($('#f-tipo'), dic.tipo.map((r, i) => [i, r]).sort((a, b) => a[1].localeCompare(b[1])));
    preencherSelect($('#f-cls'), dic.cls.map((r, i) => [i, CLS_CURTO[i]]));
    const cSent = contarPor(ev.sent);
    preencherSelect($('#f-sent'), dic.sent.map((r, i) => [i, r]).filter(([i]) => cSent.get(i) >= 10).sort((a, b) => a[1].localeCompare(b[1])));
    const cMun = contarPor(ev.mun);
    preencherSelect($('#f-mun'), dic.mun.map((r, i) => [i, r]).filter(([i]) => cMun.get(i)).sort((a, b) => a[1].localeCompare(b[1], 'pt-BR')));
    preencherSelect($('#f-uba'), dic.uba.map((r, i) => [i, r]).sort((a, b) => a[1].localeCompare(b[1], 'pt-BR')));
    preencherSelect($('#f-veic'), dic.veic.map((v) => [v.k, v.rotulo]));
    preencherSelect($('#f-adm'), E.adm.map((a, i) => [i, a]));
    preencherSelect($('#f-pista'), E.pista.map((a, i) => [i, a]));
    preencherSelect($('#f-dow'), DIAS.map((d, i) => [i, ['Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado'][i]]));
    const minDia = Math.min(...E.dia), maxDia = Math.max(...E.dia);
    const iso = (d) => new Date(d * 86400000).toISOString().slice(0, 10);
    for (const id of ['#f-de', '#f-ate']) { $(id).min = iso(minDia); $(id).max = iso(maxDia); }

    const simples = { 'f-ano': 'ano', 'f-mes': 'mes', 'f-reg': 'reg', 'f-rod': 'rod', 'f-tipo': 'tipo', 'f-cls': 'cls', 'f-sent': 'sent', 'f-mun': 'mun', 'f-uba': 'uba', 'f-veic': 'veic', 'f-dow': 'dow', 'f-adm': 'adm', 'f-pista': 'pista' };
    for (const [id, chave] of Object.entries(simples)) {
      $('#' + id).addEventListener('change', (e) => {
        const v = e.target.value;
        if (v === '') definir(chave, null);
        else definir(chave, new Set([chave === 'veic' ? v : Number(v)]));
      });
    }
    const lerPeriodo = () => {
      const de = $('#f-de').value, ate = $('#f-ate').value;
      if (!de && !ate) return definir('periodo', null);
      definir('periodo', { min: de ? Date.parse(de) / 86400000 : -1e9, max: ate ? Date.parse(ate) / 86400000 : 1e9 });
    };
    $('#f-de').addEventListener('change', lerPeriodo); $('#f-ate').addEventListener('change', lerPeriodo);
    const lerKm = () => {
      const a = $('#f-kmde').value, b = $('#f-kmate').value;
      if (a === '' && b === '') return definir('km', null);
      definir('km', { min: a === '' ? 0 : Number(a), max: b === '' ? 1e5 : Number(b) });
    };
    $('#f-kmde').addEventListener('change', lerKm); $('#f-kmate').addEventListener('change', lerKm);
    $('#f-limpar').addEventListener('click', () => { for (const k of Object.keys(F)) delete F[k]; filtrarArea = false; $('#m-area').setAttribute('aria-pressed', 'false'); atualizar(); });
  }

  function sincronizarControles() {
    const mapa1 = { ano: '#f-ano', mes: '#f-mes', reg: '#f-reg', rod: '#f-rod', tipo: '#f-tipo', cls: '#f-cls', sent: '#f-sent', mun: '#f-mun', uba: '#f-uba', veic: '#f-veic', dow: '#f-dow', adm: '#f-adm', pista: '#f-pista' };
    for (const [chave, sel] of Object.entries(mapa1)) {
      const f = F[chave];
      $(sel).value = f instanceof Set && f.size === 1 ? String([...f][0]) : '';
    }
    const iso = (d) => new Date(d * 86400000).toISOString().slice(0, 10);
    $('#f-de').value = F.periodo && F.periodo.min > -1e8 ? iso(F.periodo.min) : '';
    $('#f-ate').value = F.periodo && F.periodo.max < 1e8 ? iso(F.periodo.max) : '';
    $('#f-kmde').value = F.km && F.km.min > 0 ? F.km.min : '';
    $('#f-kmate').value = F.km && F.km.max < 1e5 ? F.km.max : '';
  }

  function textoFiltro(chave, f) {
    const dic = D.dic;
    const lista = (fn) => { const a = [...f].map(fn); return a.length > 3 ? a.slice(0, 3).join(', ') + ` +${a.length - 3}` : a.join(', '); };
    switch (chave) {
      case 'ano': case 'hora': return lista((v) => (chave === 'hora' ? v + 'h' : v));
      case 'mes': return lista((v) => MESES_LONGOS[v - 1]);
      case 'ym': return lista((v) => `${MESES[v % 12]}/${2023 + Math.floor(v / 12)}`);
      case 'dow': return lista((v) => DIAS[v]);
      case 'cls': return lista((v) => CLS_CURTO[v]);
      case 'veic': return lista((v) => dic.veic.find((x) => x.k === v).rotulo);
      case 'tveic': return lista((v) => dic.tveic[v]);
      case 'km': return `${f.min} a ${f.max >= 1e5 ? '∞' : f.max}`;
      case 'periodo': return `${f.min > -1e8 ? dataTxt(f.min * 1440) : 'início'} a ${f.max < 1e8 ? dataTxt(f.max * 1440) : 'hoje'}`;
      case 'area': return 'extensão visível';
      case 'sel': return `${f.size} sinistro(s)`;
      case 'adm': return lista((v) => E.adm[v]);
      case 'pista': return lista((v) => E.pista[v]);
      case 'seg': return lista((v) => { const p = E.segP[v]; return `${p.rod} km ${fmt1.format(p.kmi)}–${fmt1.format(p.kmf)}`; });
      default: return lista((v) => dic[chave][v]);
    }
  }

  function desenharChips() {
    const box = $('#pn-ativos');
    const chaves = Object.keys(F);
    if (!chaves.length) { box.innerHTML = '<span class="pn-ativos__titulo">Filtros ativos:</span><span class="pn-ativos__vazio">nenhum — clique em barras, células, municípios ou pontos do mapa para filtrar</span>'; }
    else {
      box.innerHTML = '<span class="pn-ativos__titulo">Filtros ativos:</span>' + chaves.map((k) =>
        `<span class="pn-chip" title="${ROTULOS[k]}: ${textoFiltro(k, F[k])}"><span><strong>${ROTULOS[k]}:</strong> ${textoFiltro(k, F[k])}</span><button type="button" data-k="${k}" aria-label="Remover filtro ${ROTULOS[k]}">✕</button></span>`).join('');
      box.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
        if (b.dataset.k === 'area') { filtrarArea = false; $('#m-area').setAttribute('aria-pressed', 'false'); }
        definir(b.dataset.k, null);
      }));
    }
    let n = 0; for (let i = 0; i < N; i++) if (falhas[i] === 0) n++;
    $('#pn-status').innerHTML = `Exibindo <strong>${fmt.format(n)}</strong> de ${fmt.format(N)} sinistros (${fmt1.format(pct(n, N))}%)`;
  }

  // ------------------------------------------------------------ indicadores
  function desenharKpis() {
    const ev = D.ev;
    const c = [0, 0, 0]; let L = 0, G = 0, Fa = 0, n = 0, comVit = 0;
    for (let i = 0; i < N; i++) {
      if (falhas[i]) continue;
      n++; c[ev.cls[i]]++; L += ev.L[i]; G += ev.G[i]; Fa += ev.F[i]; if (E.vit[i] > 0) comVit++;
    }
    const v = L + G + Fa;
    const set = (id, val) => { $(id).textContent = fmt.format(val); };
    set('#k-sem', c[0]); set('#k-com', c[1]); set('#k-fat', c[2]); set('#k-tot', n);
    set('#k-leve', L); set('#k-grave', G); set('#k-fatal', Fa); set('#k-vit', v);
    $('#i-letal').textContent = fmt1.format(pct(Fa, n) * 10) ;
    $('#i-pcom').textContent = fmt1.format(pct(c[1] + c[2], n)) + '%';
    $('#i-media').textContent = comVit ? fmt1.format(v / comVit) : '—';
    $('#i-grav').textContent = fmt1.format(pct(G + Fa, v)) + '%';
    $('#i-ufs').textContent = fmt1.format(pct(Fa, v)) + '%';
  }

  // ------------------------------------------------------------------- mapa
  const CamadaPontos = L.Layer.extend({
    onAdd(m) {
      this._m = m;
      this._c = L.DomUtil.create('canvas', 'leaflet-zoom-hide');
      this._c.style.position = 'absolute';
      m.getPanes().overlayPane.appendChild(this._c);
      m.on('moveend zoomend resize', this._redesenhar, this);
      this._redesenhar();
    },
    onRemove(m) { L.DomUtil.remove(this._c); m.off('moveend zoomend resize', this._redesenhar, this); },
    definir(idx) { this._idx = idx; if (this._m) this._redesenhar(); },
    _redesenhar() {
      const m = this._m, tam = m.getSize(), c = this._c, dpr = window.devicePixelRatio || 1;
      const tl = m.containerPointToLayerPoint([0, 0]);
      L.DomUtil.setPosition(c, tl);
      c.width = tam.x * dpr; c.height = tam.y * dpr; c.style.width = tam.x + 'px'; c.style.height = tam.y + 'px';
      const ctx = c.getContext('2d'); ctx.scale(dpr, dpr);
      const z = m.getZoom(), r = z <= 7 ? 1.8 : z <= 9 ? 2.6 : z <= 11 ? 3.6 : 5;
      const ev = D.ev, b = m.getBounds().pad(0.05);
      const pts = [];
      // desenha sem vítima → com vítima → fatal (fatais por cima)
      for (const cls of [0, 1, 2]) {
        ctx.fillStyle = COR_SEV[cls]; ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.lineWidth = r > 3 ? 1 : 0.5;
        ctx.globalAlpha = cls === 0 ? 0.55 : 0.8;
        const rr = cls === 2 && z >= 10 ? r + 1 : r;
        for (const i of this._idx || []) {
          if (ev.cls[i] !== cls) continue;
          if (!b.contains([E.lat[i], E.lon[i]])) continue;
          const p = m.latLngToContainerPoint([E.lat[i], E.lon[i]]);
          ctx.beginPath(); ctx.arc(p.x, p.y, rr, 0, 6.2832); ctx.fill(); if (r > 2) ctx.stroke();
          pts.push([p.x, p.y, i]);
        }
      }
      this._pts = pts;
    },
    maisProximo(pt, raio = 8) {
      let melhor = null, d2 = raio * raio;
      for (const [x, y, i] of this._pts || []) { const d = (x - pt.x) ** 2 + (y - pt.y) ** 2; if (d <= d2) { d2 = d; melhor = i; } }
      return melhor;
    },
    vizinhos(pt, raio = 8) { return (this._pts || []).filter(([x, y]) => (x - pt.x) ** 2 + (y - pt.y) ** 2 <= raio * raio).map((p) => p[2]); },
  });

  function popupEvento(i, extra = 0) {
    const ev = D.ev, dic = D.dic;
    const veics = dic.veic.filter((v) => ev['v_' + v.k][i] > 0).map((v) => `${v.rotulo} (${ev['v_' + v.k][i]})`).join(', ') || '—';
    const geo = ['SIRGEO (coordenada do evento)', 'Marco quilométrico SIRGEO mais próximo', '—', 'GPS do sinistro (planilha DER 2026)'][ev.geo[i]];
    return `<div class="pn-pop"><h4>Sinistro ${ev.prot[i]}</h4><table>
      <tr><td>Data e hora</td><td>${dataTxt(ev.t[i])} ${horaTxt(ev.t[i])} (${DIAS[E.dow[i]]})</td></tr>
      <tr><td>Rodovia</td><td>${dic.rod[ev.rod[i]]} · km ${kmTxt(ev.km[i])} · ${dic.sent[ev.sent[i]]}</td></tr>
      <tr><td>Município</td><td>${ev.mun[i] >= 0 ? dic.mun[ev.mun[i]] : '—'}</td></tr>
      <tr><td>Regional / UBA</td><td>${dic.reg[ev.reg[i]]} · ${dic.uba[ev.uba[i]]}</td></tr>
      <tr><td>Tipo</td><td>${dic.tipo[ev.tipo[i]]}</td></tr>
      <tr><td>Classificação</td><td><span class="pn-kpi__sev" style="background:${COR_SEV[ev.cls[i]]}"></span>${CLS_CURTO[ev.cls[i]]}</td></tr>
      <tr><td>Vítimas</td><td>${ev.L[i]} leve(s) · ${ev.G[i]} grave(s) · ${ev.F[i]} fatal(is)</td></tr>
      <tr><td>Veículos</td><td>${veics}</td></tr>
      <tr><td>Localização</td><td>${geo}</td></tr>
      ${ev.seg[i] >= 0 ? `<tr><td>Subtrecho DER</td><td>${E.segP[ev.seg[i]].id} · ${E.segP[ev.seg[i]].adm} · ${E.segP[ev.seg[i]].pista}</td></tr>` : ''}</table>
      ${extra ? `<div class="pn-pop__mais">+${extra} sinistro(s) sobrepostos neste ponto — aproxime o mapa para separá-los.</div>` : ''}</div>`;
  }

  function corSeq(v, max) {
    if (!v) return '#f3f5f7';
    const t = Math.log1p(v) / Math.log1p(max);
    const R = rampaVis();
    return R[Math.min(R.length - 1, Math.floor(t * R.length))];
  }

  function montarMapa() {
    mapa = L.map('pn-mapa', { preferCanvas: true, zoomSnap: 0.5 }).setView([-22.3, -48.6], 7);
    const cinza = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
      attribution: 'Base: Esri, HERE, Garmin, &copy; OpenStreetMap', maxZoom: 16,
    }).addTo(mapa);
    const osm = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap', maxZoom: 19 });
    const sat = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { attribution: 'Imagem: Esri, Maxar, Earthstar Geographics', maxZoom: 19 });
    L.control.layers({ 'Cinza claro': cinza, 'OpenStreetMap': osm, 'Imagem de satélite': sat }, null, { position: 'topright' }).addTo(mapa);
    L.control.scale({ imperial: false }).addTo(mapa);
    camadaPontos = new CamadaPontos().addTo(mapa);
    mapa.on('click', (e) => {
      if (modoMapa !== 'pontos') return;
      const pt = mapa.latLngToContainerPoint(e.latlng);
      const i = camadaPontos.maisProximo(pt);
      if (i == null) return;
      const viz = camadaPontos.vizinhos(pt, 3).length - 1;
      L.popup({ maxWidth: 360 }).setLatLng([E.lat[i], E.lon[i]]).setContent(popupEvento(i, Math.max(0, viz))).openOn(mapa);
    });
    mapa.on('mousemove', (e) => {
      if (modoMapa !== 'pontos') return;
      mapa.getContainer().style.cursor = camadaPontos.maisProximo(mapa.latLngToContainerPoint(e.latlng)) != null ? 'pointer' : '';
    });
    mapa.on('moveend', () => { if (filtrarArea) definir('area', mapa.getBounds()); });

    document.querySelectorAll('#m-modo button').forEach((b) => b.addEventListener('click', () => {
      modoMapa = b.dataset.modo;
      document.querySelectorAll('#m-modo button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      desenharMapa();
    }));
    $('#m-area').addEventListener('click', (e) => {
      filtrarArea = !filtrarArea;
      e.currentTarget.setAttribute('aria-pressed', String(filtrarArea));
      definir('area', filtrarArea ? mapa.getBounds() : null);
    });
    $('#m-ajustar').addEventListener('click', ajustarAoFiltro);
    document.querySelectorAll('#m-classes button').forEach((b) => b.addEventListener('click', () => {
      const c = Number(b.dataset.cls);
      if (VIS.has(c)) { if (VIS.size === 1) return; VIS.delete(c); } else VIS.add(c);
      b.setAttribute('aria-pressed', String(VIS.has(c)));
      atualizar();
    }));
    $('#m-ref').addEventListener('change', (e) => { mostrarRef = e.target.checked; desenharMapa(); });
    if (malhaGeo) {
      mapa.createPane('malhaRef'); mapa.getPane('malhaRef').style.zIndex = 390;
      camadaRef = L.geoJSON(malhaGeo, { pane: 'malhaRef', renderer: L.canvas({ pane: 'malhaRef' }), interactive: false,
        style: (f) => ({ color: f.properties.pista === 'Duplicada' ? COR_MALHA.dup : COR_MALHA.simples, weight: f.properties.tipo === 'Eixo' ? 1.6 : 1, opacity: 0.9 }) });
    }
  }

  function ajustarAoFiltro() {
    let s = 90, n = -90, w = 180, e = -180, k = 0;
    for (let i = 0; i < N; i++) if (!falhas[i] && E.temGeo[i]) { k++; s = Math.min(s, E.lat[i]); n = Math.max(n, E.lat[i]); w = Math.min(w, E.lon[i]); e = Math.max(e, E.lon[i]); }
    if (k) mapa.fitBounds([[s, w], [n, e]], { padding: [20, 20], maxZoom: 14 });
  }

  function desenharMapa() {
    if (!mapa) return;
    const idx = [];
    for (let i = 0; i < N; i++) if (E.temGeo[i] && idxVis(i) && passa(i, ['area'])) idx.push(i);
    const leg = $('#pn-legenda');
    if (camadaCalor) { mapa.removeLayer(camadaCalor); camadaCalor = null; }
    if (camadaMun) { mapa.removeLayer(camadaMun); camadaMun = null; }
    if (camadaMalha) { mapa.removeLayer(camadaMalha); camadaMalha = null; }
    if (camadaRef) { const quer = mostrarRef && modoMapa !== 'trechos'; if (quer && !mapa.hasLayer(camadaRef)) camadaRef.addTo(mapa); if (!quer && mapa.hasLayer(camadaRef)) mapa.removeLayer(camadaRef); }
    if (modoMapa === 'trechos' && malhaGeo) desenharTrechos(idx, leg);
    if (modoMapa === 'pontos') {
      if (!mapa.hasLayer(camadaPontos)) camadaPontos.addTo(mapa);
      camadaPontos.definir(idx);
      leg.innerHTML = `<strong>Classificação do sinistro</strong>${[2, 1, 0].map((c) => `<div><i style="background:${COR_SEV[c]}"></i>${CLS_CURTO[c]}</div>`).join('')}<div style="margin-top:4px;color:#5a6570">${fmt.format(idx.length)} pontos · clique para detalhes</div>`;
    } else {
      mapa.removeLayer(camadaPontos);
    }
    if (modoMapa === 'calor') {
      // densidade de sinistros: rampa da cor do cartão "Total de sinistros"
      const QTD = rampaVis();
      const pts = idx.map((i) => [E.lat[i], E.lon[i], 1]);
      const grad = {}; QTD.slice(2).forEach((c, j, a) => { grad[(0.25 + 0.75 * j / (a.length - 1)).toFixed(2)] = c; });
      camadaCalor = L.heatLayer(pts, { radius: 14, blur: 16, maxZoom: 11, minOpacity: 0.25, max: 4, gradient: grad }).addTo(mapa);
      leg.innerHTML = `<strong>Densidade de sinistros</strong><div class="pn-rampa" style="background:linear-gradient(90deg,${QTD.slice(2).join(',')})"></div><div class="pn-rampa-rot"><span>menor</span><span>maior</span></div><div style="margin-top:4px;color:#5a6570">${VIS.size === 1 ? 'Cor da classe ' + CLS_CURTO[[...VIS][0]].toLowerCase() : 'Cor do cartão "Total de sinistros"'}</div>`;
    }
    if (modoMapa === 'municipios' && munGeo) {
      const cont = new Map(), fat = new Map();
      for (const i of idx) { const m = D.ev.mun[i]; if (m < 0) continue; cont.set(m, (cont.get(m) || 0) + 1); fat.set(m, (fat.get(m) || 0) + D.ev.F[i]); }
      const max = Math.max(1, ...cont.values());
      const selMun = F.mun;
      camadaMun = L.geoJSON(munGeo, {
        style: (ft) => {
          const k = ft.properties.i, v = cont.get(k) || 0;
          const sel = selMun && selMun.has(k);
          const R = rampaVis(), corMun = corSeq(v, max);
          if (selMun && selMun.size) {
            return sel ? { color: R[R.length - 1], weight: 3, fillColor: corMun, fillOpacity: 1 }
              : { color: '#ffffff', weight: 0.6, fillColor: corMun, fillOpacity: 0.12 };
          }
          return { color: '#ffffff', weight: 0.6, fillColor: corMun, fillOpacity: v ? 0.85 : 0.35 };
        },
        onEachFeature: (ft, lyr) => {
          const k = ft.properties.i;
          lyr.bindTooltip(`<strong>${ft.properties.nome}</strong><br>${fmt.format(cont.get(k) || 0)} sinistros · ${fmt.format(fat.get(k) || 0)} vítimas fatais<br><small>clique para filtrar</small>`, { sticky: true });
          lyr.on('click', () => alternar('mun', k));
        },
      }).addTo(mapa);
      const QTD = rampaVis();
      const passos = QTD.map((c, j) => Math.round(Math.expm1((j / QTD.length) * Math.log1p(max))));
      leg.innerHTML = `<strong>Sinistros por município</strong><div class="pn-rampa" style="background:linear-gradient(90deg,${QTD.join(',')})"></div><div class="pn-rampa-rot"><span>${fmt.format(Math.max(1, passos[0]))}</span><span>${fmt.format(Math.round(Math.sqrt(max)))}</span><span>${fmt.format(max)}</span></div><div style="margin-top:4px;color:#5a6570">${VIS.size === 1 ? 'Cor da classe ' + CLS_CURTO[[...VIS][0]].toLowerCase() : 'Cor do cartão "Total de sinistros"'} · escala logarítmica · clique num município para filtrar</div>`;
    }
  }

  function estatTrechos(idx) {
    const st = new Map();
    for (const i of idx) {
      const sg = D.ev.seg[i]; if (sg < 0) continue;
      let s = st.get(sg); if (!s) { s = { n: 0, c: [0, 0, 0], L: 0, G: 0, F: 0 }; st.set(sg, s); }
      s.n++; s.c[D.ev.cls[i]]++; s.L += D.ev.L[i]; s.G += D.ev.G[i]; s.F += D.ev.F[i];
    }
    return st;
  }

  // Subtrechos da malha DER: UM cálculo para o mapa e para o gráfico "Subtrechos críticos".
  // Cor = a pior classe de sinistro do subtrecho entre as classes ativas (azul / amarelo / vermelho,
  // as mesmas dos gráficos). Ignora o próprio filtro de subtrecho: a seleção vira destaque.
  function calcTrechos() {
    const idx = [];
    for (let i = 0; i < N; i++) if (idxVis(i) && passa(i, ['area', 'seg'])) idx.push(i);
    const st = estatTrechos(idx);
    const pior = (s0) => (s0.c[2] ? 2 : s0.c[1] ? 1 : 0);
    return { st, pior, idx };
  }

  function desenharTrechos(_idxGeo, leg) {
    const { st, pior } = calcTrechos();
    const nMax = Math.max(1, ...[...st.values()].map((x) => x.n));
    const pesoBase = () => { const z = mapa.getZoom(); return z <= 7 ? 2 : z <= 9 ? 2.8 : z <= 11 ? 3.6 : 5; };
    const selSeg = F.seg;
    const haSel = !!(selSeg && selSeg.size);
    const estilo = (p) => {
      const w = pesoBase(), s0 = st.get(p.i);
      if (haSel) {
        // com seleção: o subtrecho escolhido fica forte, na cor da classe clicada no gráfico;
        // os demais ficam quase transparentes (mantêm a própria cor, só esmaecida)
        if (selSeg.has(p.i)) {
          const c = segCls.has(p.i) ? segCls.get(p.i) : (s0 ? pior(s0) : 0);
          return { color: COR_SEV[c], weight: w + 5, opacity: 1 };
        }
        return { color: s0 ? COR_SEV[pior(s0)] : COR_SEM_DADO, weight: w, opacity: 0.12 };
      }
      if (!s0) return { color: COR_SEM_DADO, weight: w * 0.8, opacity: 0.9 };
      return { color: COR_SEV[pior(s0)], weight: w + 2.2 * Math.sqrt(s0.n / nMax), opacity: 1 };
    };
    const contorno = L.geoJSON(malhaGeo, { renderer: RENDER_LINHAS, interactive: false,
      style: () => ({ color: '#6f7c87', weight: pesoBase() + 1.4, opacity: haSel ? 0.05 : 0.45 }) });
    const cores = L.geoJSON(malhaGeo, {
      renderer: RENDER_LINHAS,
      style: (ft) => estilo(ft.properties),
      onEachFeature: (ft, lyr) => {
        const p = ft.properties;
        lyr.bindTooltip(() => { const s0 = st.get(p.i); return `<strong>${p.rod}</strong> km ${fmt1.format(p.kmi)}–${fmt1.format(p.kmf)}<br>${s0 ? `${fmt.format(s0.n)} sinistros · ${s0.c[0]} sem vítima · ${s0.c[1]} com vítima · ${s0.c[2]} fatais` : 'Sem sinistros no filtro atual'}`; }, { sticky: true });
        lyr.on('click', (e) => { L.DomEvent.stopPropagation(e); L.popup({ maxWidth: 380 }).setLatLng(e.latlng).setContent(popupTrecho(p, st.get(p.i))).openOn(mapa); });
      },
    });
    camadaMalha = L.layerGroup([contorno, cores]).addTo(mapa);
    if (haSel) cores.eachLayer((l) => { if (selSeg.has(l.feature.properties.i)) l.bringToFront(); });
    const aoZoom = () => {
      contorno.setStyle({ weight: pesoBase() + 1.4 });
      cores.eachLayer((l) => l.setStyle(estilo(l.feature.properties)));
      if (haSel) cores.eachLayer((l) => { if (selSeg.has(l.feature.properties.i)) l.bringToFront(); });
    };
    mapa.off('zoomend', camadaMalha._aoZoom || (() => {}));
    camadaMalha._aoZoom = aoZoom; mapa.on('zoomend', aoZoom);
    camadaMalha.on('remove', () => mapa.off('zoomend', aoZoom));
    const cont = [0, 0, 0]; st.forEach((s0) => { cont[pior(s0)]++; });
    const sem = malhaGeo.features.length - st.size;
    leg.innerHTML = `<strong>Subtrechos da malha DER</strong><div style="color:#5a6570;margin-bottom:3px">Cor = pior classe de sinistro no subtrecho</div>${[2, 1, 0].filter((c) => VIS.has(c)).map((c) => `<div><i class="pn-leg-baixo" style="background:${COR_SEV[c]}"></i>${CLS_CURTO[c]} · ${fmt.format(cont[c])} subtrechos</div>`).join('')}<div><i class="pn-leg-baixo" style="background:${COR_SEM_DADO}"></i>Sem sinistros no filtro · ${fmt.format(sem)}</div><div style="margin-top:4px;color:#5a6570">Espessura = nº de sinistros</div>`;
  }

  function popupTrecho(p, s) {
    s = s || { n: 0, c: [0, 0, 0], L: 0, G: 0, F: 0 };
    return `<div class="pn-pop"><h4>${p.rod}${p.denom ? ' — ' + p.denom : ''}</h4><table>
      <tr><td>Subtrecho</td><td>${p.id} (${p.tipo})</td></tr>
      <tr><td>Km</td><td>${fmt1.format(p.kmi)} a ${fmt1.format(p.kmf)} · ${fmt1.format(p.ext)} km</td></tr>
      <tr><td>Início</td><td>${p.ini || '—'}</td></tr>
      <tr><td>Fim</td><td>${p.fim || '—'}</td></tr>
      <tr><td>Município</td><td>${p.mun || '—'}${p.urb ? ' · perímetro urbano' : ''}</td></tr>
      <tr><td>Administração</td><td>${p.adm || '—'} · conservação ${p.cons || '—'}</td></tr>
      <tr><td>Pista</td><td>${p.pista || '—'} · jurisdição ${p.jur || '—'}</td></tr>
      <tr><td>Regional DER</td><td>${p.dr || '—'}</td></tr>
      <tr><td colspan="2" style="padding-top:6px;color:#003b5a;font-weight:700">No filtro atual</td></tr>
      <tr><td>Sinistros</td><td><b>${fmt.format(s.n)}</b> (${fmt1.format(s.n / Math.max(p.ext, 0.1))}/km) · ${s.c[0]} sem vítima · ${s.c[1]} com vítima · ${s.c[2]} fatais</td></tr>
      <tr><td>Vítimas</td><td>${s.L} leve(s) · ${s.G} grave(s) · ${s.F} fatal(is)</td></tr></table>
      <div style="margin-top:8px"><button type="button" class="pn-botao pn-botao--primario" onclick="window.__pnFiltrarTrecho(${p.i})">Filtrar o painel por este trecho</button></div></div>`;
  }
  function focarTrecho(k) {
    const f = malhaGeo && malhaGeo.features[k];
    if (f) mapa.fitBounds(L.geoJSON(f).getBounds(), { padding: [40, 40], maxZoom: 13 });
  }
  window.__pnFiltrarTrecho = (k) => { mapa.closePopup(); segCls.delete(k); alternar('seg', k, true); };

  // ---------------------------------------------------------------- gráficos
  const LAYOUT = (extra = {}) => ({
    font: { family: FONTE, size: 11.5, color: TXT },
    paper_bgcolor: '#fff', plot_bgcolor: '#fff',
    margin: { l: 50, r: 14, t: 8, b: 40 },
    hoverlabel: { font: { family: FONTE, size: 12 }, bgcolor: '#fff', bordercolor: '#c9d3dc' },
    legend: { orientation: 'h', x: 0, y: 1.1, font: { size: 11 }, traceorder: 'normal' },
    xaxis: { gridcolor: GRADE, zeroline: false, linecolor: '#c9d3dc', tickfont: { color: MUDO }, automargin: true, fixedrange: true },
    yaxis: { gridcolor: GRADE, zeroline: false, linecolor: '#c9d3dc', tickfont: { color: MUDO }, automargin: true, fixedrange: true, separatethousands: true },
    bargap: 0.25, barcornerradius: 3, separators: ',.',
    ...extra,
  });
  const CONFIG = { displaylogo: false, responsive: true, locale: 'pt-BR', modeBarButtonsToRemove: ['select2d', 'lasso2d', 'zoom2d', 'pan2d', 'autoScale2d', 'zoomIn2d', 'zoomOut2d', 'resetScale2d'], toImageButtonOptions: { format: 'png', scale: 2 } };
  const ligados = new Set();
  /** a legenda fica sempre abaixo do gráfico: legenda HTML em uma linha (quebra só se faltar largura) */
  function legendaAbaixo(el, traces, layout) {
    const itens = [];
    for (const t of traces) {
      if (t.showlegend === false || !t.name) continue;
      let cor = (t.marker && t.marker.color) || (t.line && t.line.color) || (t.marker && t.marker.line && t.marker.line.color);
      if (Array.isArray(cor)) cor = cor[0];
      if (typeof cor === 'string' && !itens.some((x) => x[0] === t.name)) itens.push([t.name, cor, t.type === 'scatter' && t.mode === 'lines']);
    }
    let leg = document.getElementById(el.id + '-leg');
    if (!leg) { leg = document.createElement('div'); leg.id = el.id + '-leg'; leg.className = 'pn-leg-baixo'; el.insertAdjacentElement('afterend', leg); }
    layout.showlegend = false;
    leg.innerHTML = itens.length >= 2 ? itens.map(([n, c, linha]) => `<span><i style="background:${c};${linha ? 'height:3px;vertical-align:3px;' : ''}"></i>${n}</span>`).join('') : '';
    leg.hidden = itens.length < 2;
  }
  function plot(id, traces, layout, aoClicar) {
    const el = document.getElementById(id);
    legendaAbaixo(el, traces, layout);
    Plotly.react(el, traces, layout, CONFIG);
    if (aoClicar && !ligados.has(id)) { el.on('plotly_click', (ev) => { const p = ev.points[0]; if (p) aoClicar(p); }); ligados.add(id); }
  }
  /** opacidade por categoria: selecionadas plenas, demais esmaecidas */
  const opac = (chave, valores) => { const f = F[chave]; return f instanceof Set ? valores.map((v) => (f.has(v) ? 1 : 0.3)) : 1; };

  function agregar(exceto, chaveFn, n, valFn = null) {
    // retorna matriz [categoria][classe 0..2] ou soma de valFn
    const out = Array.from({ length: n }, () => [0, 0, 0]);
    const ev = D.ev;
    for (let i = 0; i < N; i++) {
      if (!passa(i, exceto)) continue;
      const k = chaveFn(i); if (k < 0 || k >= n) continue;
      if (valFn) { const v = valFn(i); out[k][0] += v[0]; out[k][1] += v[1]; out[k][2] += v[2]; }
      else out[k][ev.cls[i]]++;
    }
    return out;
  }
  const vitDe = (i) => [D.ev.L[i], D.ev.G[i], D.ev.F[i]];

  function barrasEmpilhadas(cats, mat, nomes, cores, { horizontal = false, chave = null, valores = null, sufixo = 'sinistros' } = {}) {
    const op = chave ? opac(chave, valores) : 1;
    return [0, 1, 2].map((c) => {
      const y = mat.map((r) => r[c]);
      const tot = mat.map((r) => r[0] + r[1] + r[2]);
      const t = {
        type: 'bar', name: nomes[c], marker: { color: cores[c], opacity: op, line: { color: '#fff', width: 1 } },
        customdata: tot,
        hovertemplate: `%{${horizontal ? 'y' : 'x'}}<br>${nomes[c]}: <b>%{${horizontal ? 'x' : 'y'}:,}</b> ${sufixo}<br>Total: %{customdata:,}<extra></extra>`,
      };
      if (horizontal) { t.orientation = 'h'; t.y = cats; t.x = y; } else { t.x = cats; t.y = y; }
      return t;
    });
  }

  function desenharGraficos() {
    const ev = D.ev, dic = D.dic;

    // 1. Série mensal (linha do tempo), empilhada por classificação
    {
      const mat = agregar(['ym', 'mes', 'periodo'], (i) => E.ym[i], E.nYm);
      const cats = Array.from({ length: E.nYm }, (_, k) => `${MESES[k % 12]}/${String(2023 + Math.floor(k / 12)).slice(2)}`);
      const ultimo = mat.reduce((u, r, k) => (r[0] + r[1] + r[2] ? k : u), 0);
      plot('g-serie', barrasEmpilhadas(cats.slice(0, ultimo + 1), mat.slice(0, ultimo + 1), CLS_CURTO, COR_SEV, { chave: 'ym', valores: [...Array(ultimo + 1).keys()] }),
        LAYOUT({ barmode: 'stack', bargap: 0.15, xaxis: { ...LAYOUT().xaxis, tickangle: -45, tickfont: { size: 10, color: MUDO } } }),
        (p) => alternar('ym', p.pointIndex));
    }
    // 2. Vítimas fatais por mês (linha do tempo)
    {
      const mat = agregar(['ym', 'mes', 'periodo'], (i) => E.ym[i], E.nYm, vitDe);
      const ultimo = mat.reduce((u, r, k) => (r[0] + r[1] + r[2] ? k : u), 0);
      const cats = Array.from({ length: ultimo + 1 }, (_, k) => `${MESES[k % 12]}/${String(2023 + Math.floor(k / 12)).slice(2)}`);
      plot('g-fatais-mes', [{
        type: 'scatter', mode: 'lines+markers', x: cats, y: mat.slice(0, ultimo + 1).map((r) => r[2]), name: 'Vítimas fatais',
        line: { color: COR_SEV[2], width: 2 }, marker: { size: 6, color: COR_SEV[2] },
        hovertemplate: '%{x}<br>Vítimas fatais: <b>%{y}</b><extra></extra>',
      }, {
        type: 'scatter', mode: 'lines', x: cats, y: mat.slice(0, ultimo + 1).map((r) => r[1]), name: 'Vítimas graves',
        line: { color: COR_SEV[1], width: 2 }, hovertemplate: '%{x}<br>Vítimas graves: <b>%{y}</b><extra></extra>',
      }], LAYOUT({ hovermode: 'x unified', xaxis: { ...LAYOUT().xaxis, tickangle: -45, tickfont: { size: 10, color: MUDO } } }),
      (p) => alternar('ym', p.pointIndex));
    }
    // 3. Histórico anual de vítimas por gravidade (BI: "Histórico Total de Vítimas")
    {
      const anos = E.anos;
      const mat = agregar(['ano', 'ym', 'periodo'], (i) => anos.indexOf(E.ano[i]), anos.length, vitDe);
      const op = opac('ano', anos);
      const traces = [0, 1, 2].map((c) => ({
        type: 'bar', name: ['Vítimas leves', 'Vítimas graves', 'Vítimas fatais'][c], x: anos.map(String), y: mat.map((r) => r[c]),
        marker: { color: COR_SEV[c], opacity: op }, text: mat.map((r) => fmt.format(r[c])), textposition: 'outside', cliponaxis: false,
        textfont: { size: 10, color: TXT }, hovertemplate: `%{x}<br>${GRAV_CURTO[c]}: <b>%{y:,}</b><extra></extra>`,
      }));
      plot('g-anual', traces, LAYOUT({ barmode: 'group', bargap: 0.2, bargroupgap: 0.08 }), (p) => alternar('ano', Number(p.x)));
    }
    // 4. Sinistros por mês do ano, comparando anos (sazonalidade)
    {
      const traces = E.anos.map((a) => {
        const y = new Array(12).fill(0);
        for (let i = 0; i < N; i++) if (E.ano[i] === a && passa(i, ['ano', 'mes', 'ym', 'periodo'])) y[E.mes[i] - 1]++;
        const ultimo = y.reduce((u, v, k) => (v ? k : u), -1);
        return { type: 'scatter', mode: 'lines+markers', name: String(a), x: MESES.slice(0, ultimo + 1), y: y.slice(0, ultimo + 1),
          line: { color: COR_ANO[a], width: 2 }, marker: { size: 6, color: COR_ANO[a] }, opacity: F.ano && !F.ano.has(a) ? 0.3 : 1,
          hovertemplate: `${a} · %{x}: <b>%{y:,}</b> sinistros<extra></extra>` };
      });
      const rotulos = traces.filter((t) => t.x.length).map((t) => ({ x: t.x[t.x.length - 1], y: t.y[t.y.length - 1], text: `<b>${t.name}</b>`, showarrow: false, xanchor: 'left', xshift: 6, yshift: 0, font: { size: 11, color: t.line.color } }));
      // afasta rótulos de fim de linha que ficariam sobrepostos (mesmo mês final, valores próximos)
      const todosY = traces.flatMap((t) => t.y), faixa = (Math.max(...todosY) - Math.min(...todosY)) || 1;
      rotulos.sort((a, b) => b.y - a.y);
      for (let k = 1; k < rotulos.length; k++) {
        const a = rotulos[k - 1], b = rotulos[k];
        if (a.x === b.x) { const dist = ((a.y - b.y) / faixa) * 300 + (a.yshift - b.yshift); if (dist < 14) b.yshift -= 14 - dist; }
      }
      plot('g-sazonal', traces, LAYOUT({ hovermode: 'x unified', annotations: rotulos, margin: { l: 50, r: 44, t: 8, b: 40 } }), (p) => alternar('mes', p.pointIndex + 1));
    }
    // 5. Sinistros por regional (CGR)
    {
      const ordem = dic.reg.map((r, i) => i).sort((a, b) => dic.reg[a].localeCompare(dic.reg[b]));
      const mat0 = agregar(['reg'], (i) => ev.reg[i], dic.reg.length);
      const vis = ordem.filter((k) => mat0[k][0] + mat0[k][1] + mat0[k][2] > 0);
      plot('g-reg', barrasEmpilhadas(vis.map((k) => dic.reg[k]), vis.map((k) => mat0[k]), CLS_CURTO, COR_SEV, { chave: 'reg', valores: vis }),
        LAYOUT({ barmode: 'stack' }), (p) => alternar('reg', vis[p.pointIndex]));
    }
    // 6. Ranking das rodovias por vítimas (BI: "Ranking Rodovias por Total de Vítimas")
    {
      const mat = agregar(['rod'], (i) => ev.rod[i], dic.rod.length, vitDe);
      const top = mat.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 15).reverse().map((x) => x[0]);
      plot('g-rod', barrasEmpilhadas(top.map((k) => dic.rod[k]), top.map((k) => mat[k]), GRAV_CURTO.map((g) => 'Vítima ' + g.toLowerCase()), COR_SEV, { horizontal: true, chave: 'rod', valores: top, sufixo: 'vítimas' }),
        LAYOUT({ barmode: 'stack', margin: { l: 90, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('rod', top[p.pointIndex]));
    }
    // 7. Subtrechos críticos: os mesmos subtrechos do mapa, ordenados pela gravidade
    //    (sinistros com vítima fatal, depois com vítima, depois sem vítima) e nas cores da classificação
    if (malhaGeo) {
      const T = calcTrechos(), P = E.segP;
      const top = [...T.st.entries()].sort((a, b) => b[1].c[2] - a[1].c[2] || b[1].c[1] - a[1].c[1] || b[1].c[0] - a[1].c[0]).slice(0, 15).reverse();
      const ids = top.map((x) => x[0]);
      const cats = ids.map((k) => `${P[k].rod} · km ${fmt1.format(P[k].kmi)}–${fmt1.format(P[k].kmf)}`);
      const detalhe = ids.map((k) => `${P[k].mun || ''} · extensão ${fmt1.format(P[k].ext)} km<br>Vítimas: ${T.st.get(k).G} grave(s) · ${T.st.get(k).F} fatal(is)`);
      const traces = barrasEmpilhadas(cats, top.map((x) => x[1].c), CLS_CURTO, COR_SEV, { horizontal: true, chave: 'seg', valores: ids });
      traces.forEach((t) => { t.customdata = t.customdata.map((tot, j) => tot + '<br>' + detalhe[j]); t.hovertemplate = t.hovertemplate.replace('Total: %{customdata:,}', 'Total: %{customdata}'); });
      // quantidade total depois das barras (traço de texto, fora da legenda)
      traces.push({ type: 'scatter', mode: 'text', x: top.map((x) => x[1].n), y: cats, text: top.map((x) => fmt.format(x[1].n)),
        textposition: 'middle right', textfont: { size: 11, color: TXT }, cliponaxis: false, showlegend: false, hoverinfo: 'skip' });
      plot('g-trechos', traces, LAYOUT({
        barmode: 'stack', margin: { l: 150, r: 46, t: 8, b: 46 }, bargap: 0.2,
        showlegend: false,
        xaxis: { ...LAYOUT().xaxis, title: { text: 'Sinistros', font: { size: 11, color: MUDO } } },
      }), (p) => {
        if (p.curveNumber > 2) return;
        const k = ids[p.pointIndex];
        segCls.set(k, p.curveNumber);
        alternar('seg', k, true);
        if (F.seg && F.seg.has(k)) setTimeout(() => focarTrecho(k), 80);
      });
    }
    // 8. Tipos de sinistro
    {
      const mat = agregar(['tipo'], (i) => ev.tipo[i], dic.tipo.length);
      const ord = mat.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
      plot('g-tipo', barrasEmpilhadas(ord.map((k) => dic.tipo[k]), ord.map((k) => mat[k]), CLS_CURTO, COR_SEV, { horizontal: true, chave: 'tipo', valores: ord }),
        LAYOUT({ barmode: 'stack', margin: { l: 150, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('tipo', ord[p.pointIndex]));
    }
    // 9. Dia da semana × hora
    {
      const z = Array.from({ length: 7 }, () => new Array(24).fill(0));
      for (let i = 0; i < N; i++) if (passa(i, ['dow', 'hora'])) z[E.dow[i]][E.hora[i]]++;
      const ordem = [1, 2, 3, 4, 5, 6, 0];
      plot('g-calor', [{
        type: 'heatmap', z: ordem.map((d) => z[d]), x: [...Array(24).keys()].map((h) => h + 'h'), y: ordem.map((d) => DIAS[d]),
        colorscale: RAMPA.total.map((c, j, a) => [j / (a.length - 1), c]), xgap: 2, ygap: 2,
        hovertemplate: '%{y}, %{x}: <b>%{z:,}</b> sinistros<extra></extra>', colorbar: { thickness: 10, outlinewidth: 0, tickfont: { size: 10, color: MUDO } },
      }], LAYOUT({ margin: { l: 44, r: 10, t: 8, b: 34 }, yaxis: { ...LAYOUT().yaxis, autorange: 'reversed' }, xaxis: { ...LAYOUT().xaxis, gridcolor: 'rgba(0,0,0,0)' } }), (p) => {
        F.dow = new Set([ordem[p.pointNumber[0]]]); F.hora = new Set([p.pointNumber[1]]); atualizar();
      });
    }
    // 10. Veículos envolvidos (todos os sinistros vs. fatais)
    {
      const ks = E.chavesVeic;
      const mat = ks.map(() => [0, 0, 0]);
      for (let i = 0; i < N; i++) { if (!passa(i, ['veic'])) continue; ks.forEach((k, j) => { const q = ev['v_' + k][i]; if (q) mat[j][ev.cls[i]] += q; }); }
      const ord = ks.map((k, j) => j).sort((a, b) => (mat[a][0] + mat[a][1] + mat[a][2]) - (mat[b][0] + mat[b][1] + mat[b][2]));
      plot('g-veic', barrasEmpilhadas(ord.map((j) => dic.veic[j].rotulo), ord.map((j) => mat[j]), CLS_CURTO, COR_SEV, { horizontal: true, chave: 'veic', valores: ord.map((j) => ks[j]), sufixo: 'veículos' }),
        LAYOUT({ barmode: 'stack', margin: { l: 150, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('veic', ks[ord[p.pointIndex]]));
    }
    // 11. Sentido
    {
      const mat = agregar(['sent'], (i) => ev.sent[i], dic.sent.length);
      const ord = mat.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1] >= 10).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
      plot('g-sent', barrasEmpilhadas(ord.map((k) => dic.sent[k]), ord.map((k) => mat[k]), CLS_CURTO, COR_SEV, { horizontal: true, chave: 'sent', valores: ord }),
        LAYOUT({ barmode: 'stack', margin: { l: 150, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('sent', ord[p.pointIndex]));
    }
    // 12. Municípios
    {
      const mat = agregar(['mun'], (i) => ev.mun[i], dic.mun.length, vitDe);
      const cnt = agregar(['mun'], (i) => ev.mun[i], dic.mun.length);
      const top = cnt.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 15).reverse().map((x) => x[0]);
      plot('g-mun', barrasEmpilhadas(top.map((k) => dic.mun[k]), top.map((k) => cnt[k]), CLS_CURTO, COR_SEV, { horizontal: true, chave: 'mun', valores: top }),
        LAYOUT({ barmode: 'stack', margin: { l: 140, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('mun', top[p.pointIndex]));
      void mat;
    }
    // 12b/12c. Administração da via e tipo de pista (malha DER), com taxa por km
    if (malhaGeo) {
      for (const [id, chave, cats, ext, arr] of [['g-adm', 'adm', E.adm, E.extAdm, E.segAdm], ['g-pista', 'pista', E.pista, E.extPista, E.segPista]]) {
        const mat = agregar([chave], (i) => arr[i], cats.length);
        const ord = cats.map((c, k) => k).filter((k) => mat[k][0] + mat[k][1] + mat[k][2] > 0).sort((a, b) => (mat[a][0] + mat[a][1] + mat[a][2]) - (mat[b][0] + mat[b][1] + mat[b][2]));
        const tr = barrasEmpilhadas(ord.map((k) => cats[k]), ord.map((k) => mat[k]), CLS_CURTO, COR_SEV, { horizontal: true, chave, valores: ord });
        const lab = ord.map((k) => { const t = mat[k][0] + mat[k][1] + mat[k][2]; return ext[k] ? `${fmt1.format(t / ext[k])} sinistros/km · ${fmt.format(Math.round(ext[k]))} km` : ''; });
        tr.push({ type: 'scatter', mode: 'text', y: ord.map((k) => cats[k]), x: ord.map((k) => mat[k][0] + mat[k][1] + mat[k][2]), text: lab, textposition: 'middle right', textfont: { size: 10.5, color: MUDO }, hoverinfo: 'skip', showlegend: false, cliponaxis: false });
        plot(id, tr, LAYOUT({ barmode: 'stack', margin: { l: 175, r: 170, t: 40, b: 30 }, bargap: 0.3, legend: { orientation: 'h', x: 0, y: 1.16, font: { size: 11 }, traceorder: 'normal' } }), (p) => { if (p.curveNumber < 3) alternar(chave, ord[p.pointIndex]); });
      }
    }
    // 13-15. Cadastro individual de vítimas
    desenharVitimas();
  }

  function desenharVitimas() {
    const V = D.vit, dic = D.dic;
    const passaV = (j, exceto) => passa(V.ev[j], exceto);
    // 13. Vítimas por tipo de veículo e gravidade (BI: 100% empilhado)
    {
      const mat = dic.tveic.map(() => [0, 0, 0]);
      for (let j = 0; j < V.ev.length; j++) if (passaV(j, ['tveic'])) mat[V.tveic[j]][V.grav[j]]++;
      const ord = mat.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
      plot('g-vveic', barrasEmpilhadas(ord.map((k) => dic.tveic[k]), ord.map((k) => mat[k]), GRAV_CURTO.map((g) => 'Vítima ' + g.toLowerCase()), COR_SEV, { horizontal: true, chave: 'tveic', valores: ord, sufixo: 'vítimas' }),
        LAYOUT({ barmode: 'stack', barnorm: $('#vv-pct').checked ? 'percent' : '', margin: { l: 150, r: 14, t: 8, b: 30 }, bargap: 0.2 }), (p) => alternar('tveic', ord[p.pointIndex]));
    }
    // 14. Tipo de vítima
    {
      const mat = dic.tvit.map(() => [0, 0, 0]);
      for (let j = 0; j < V.ev.length; j++) if (passaV(j)) mat[V.tvit[j]][V.grav[j]]++;
      const ord = mat.map((r, k) => [k, r[0] + r[1] + r[2]]).filter((x) => x[1]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
      plot('g-tvit', barrasEmpilhadas(ord.map((k) => dic.tvit[k]), ord.map((k) => mat[k]), GRAV_CURTO.map((g) => 'Vítima ' + g.toLowerCase()), COR_SEV, { horizontal: true, sufixo: 'vítimas' }),
        LAYOUT({ barmode: 'stack', margin: { l: 100, r: 14, t: 8, b: 30 }, bargap: 0.2 }));
    }
    // 15. Equipamentos de segurança
    {
      const linhas = [['Cinto (ocupantes de veículos)', 'cinto', (j) => !['Motocicleta', 'Bicicleta', 'Pedestre'].includes(dic.tveic[V.tveic[j]])],
        ['Capacete (motocicletas)', 'capacete', (j) => dic.tveic[V.tveic[j]] === 'Motocicleta']];
      const nomes = ['Usava', 'Não usava', 'Sem informação'], cores = [COR_EQUIP[1], COR_EQUIP[0], COR_EQUIP[2]];
      const traces = [1, 0, 2].map((estado, t) => ({
        type: 'bar', orientation: 'h', name: nomes[t], y: linhas.map((l) => l[0]), marker: { color: cores[t] },
        x: linhas.map(([, campo, elegivel]) => { let c = 0; for (let j = 0; j < V.ev.length; j++) if (passaV(j) && elegivel(j) && V[campo][j] === estado) c++; return c; }),
        hovertemplate: `%{y}<br>${nomes[t]}: <b>%{x:,}</b> vítimas<extra></extra>`,
      }));
      plot('g-seg', traces, LAYOUT({ barmode: 'stack', barnorm: 'percent', margin: { l: 175, r: 14, t: 8, b: 30 }, bargap: 0.35, xaxis: { ...LAYOUT().xaxis, ticksuffix: '%' } }));
    }
  }

  // ------------------------------------------------------------------ tabela
  const Tabela = (() => {
    const POR_PAG = 15;
    const GRUPOS = [
      { id: 'quando', nome: 'Data e hora', cor: '#116593' },
      { id: 'onde', nome: 'Localização', cor: '#1c3d59' },
      { id: 'oque', nome: 'Ocorrência', cor: '#16539c' },
      { id: 'vit', nome: 'Vítimas', cor: '#003b5a' },
      { id: 'veic', nome: 'Veículos', cor: '#455a64' },
    ];
    const COLS = [
      { id: 'prot', t: 'Protocolo', g: null, v: (i) => D.ev.prot[i], link: true },
      { id: 'data', t: 'Data', g: 'quando', v: (i) => dataTxt(D.ev.t[i]), ord: (i) => D.ev.t[i] },
      { id: 'hora', t: 'Hora', g: 'quando', v: (i) => horaTxt(D.ev.t[i]) },
      { id: 'dow', t: 'Dia', g: 'quando', v: (i) => DIAS[E.dow[i]] },
      { id: 'rod', t: 'Rodovia', g: 'onde', v: (i) => D.dic.rod[D.ev.rod[i]] },
      { id: 'km', t: 'Km', g: 'onde', v: (i) => kmTxt(D.ev.km[i]) },
      { id: 'sent', t: 'Sentido', g: 'onde', v: (i) => D.dic.sent[D.ev.sent[i]] },
      { id: 'mun', t: 'Município', g: 'onde', v: (i) => (D.ev.mun[i] >= 0 ? D.dic.mun[D.ev.mun[i]] : '—') },
      { id: 'reg', t: 'Regional', g: 'onde', v: (i) => D.dic.reg[D.ev.reg[i]] },
      { id: 'uba', t: 'UBA', g: 'onde', v: (i) => D.dic.uba[D.ev.uba[i]] },
      { id: 'adm', t: 'Administração', g: 'onde', v: (i) => (E.segAdm[i] >= 0 ? E.adm[E.segAdm[i]] : '—') },
      { id: 'pista', t: 'Pista', g: 'onde', v: (i) => (E.segPista[i] >= 0 ? E.pista[E.segPista[i]] : '—') },
      { id: 'tipo', t: 'Tipo de sinistro', g: 'oque', v: (i) => D.dic.tipo[D.ev.tipo[i]] },
      { id: 'cls', t: 'Classificação', g: 'oque', v: (i) => CLS_CURTO[D.ev.cls[i]], esq: true },
      { id: 'L', t: 'Leves', g: 'vit', v: (i) => D.ev.L[i] },
      { id: 'G', t: 'Graves', g: 'vit', v: (i) => D.ev.G[i] },
      { id: 'F', t: 'Fatais', g: 'vit', v: (i) => D.ev.F[i] },
      ...['auto', 'moto', 'cam', 'util', 'onib', 'bici', 'trat', 'evad'].map((k) => ({
        id: 'v_' + k, t: { auto: 'Automóvel', moto: 'Moto', cam: 'Caminhão', util: 'Utilitário', onib: 'Ônibus', bici: 'Bicicleta', trat: 'Trator', evad: 'Evadido' }[k], g: 'veic', v: (i) => D.ev['v_' + k][i] })),
    ];
    let linhas = [], pagina = 1, filtroCol = '', filtroVal = '', inverter = false;
    const sel = new Set(), gruposVis = new Set(GRUPOS.map((g) => g.id));

    function montar() {
      const fcol = $('#t-fcol');
      fcol.innerHTML = '<option value="">Coluna</option>' + COLS.filter((c) => c.id !== 'prot').map((c) => `<option value="${c.id}">${c.t}</option>`).join('');
      fcol.addEventListener('change', () => { filtroCol = fcol.value; filtroVal = ''; preencherValores(); recarregar(); });
      $('#t-fval').addEventListener('change', (e) => { filtroVal = e.target.value; pagina = 1; recarregar(); });
      $('#t-inverter').addEventListener('click', () => { inverter = !inverter; $('#t-inverter').setAttribute('aria-pressed', String(inverter)); pagina = 1; recarregar(); });
      $('#t-limpar-filtro').addEventListener('click', () => { filtroCol = ''; filtroVal = ''; inverter = false; fcol.value = ''; preencherValores(); recarregar(); });
      $('#t-grupos').innerHTML = GRUPOS.map((g) => `<button type="button" class="tp-grupo-btn" data-g="${g.id}" aria-pressed="true" style="background:${g.cor}" title="Mostrar/ocultar colunas de ${g.nome}">${g.nome}</button>`).join('');
      $('#t-grupos').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
        const g = b.dataset.g; if (gruposVis.has(g)) gruposVis.delete(g); else gruposVis.add(g);
        b.setAttribute('aria-pressed', String(gruposVis.has(g))); desenhar();
      }));
      $('#t-prim').addEventListener('click', () => { pagina = 1; desenhar(); });
      $('#t-ant').addEventListener('click', () => { pagina--; desenhar(); });
      $('#t-prox').addEventListener('click', () => { pagina++; desenhar(); });
      $('#t-ult').addEventListener('click', () => { pagina = Math.ceil(linhas.length / POR_PAG); desenhar(); });
      $('#t-ver').addEventListener('click', verNoMapa);
      $('#t-exportar').addEventListener('click', () => exportar([...sel], 'sinistros_selecionados'));
      $('#t-limpar-sel').addEventListener('click', () => { sel.clear(); desenhar(); });
      $('#t-filtrar-sel').addEventListener('click', () => { definir('sel', new Set(sel)); });
      $('#t-exportar-todos').addEventListener('click', () => exportar(linhas, 'sinistros_filtrados'));
      preencherValores();
    }
    function preencherValores() {
      const s = $('#t-fval');
      if (!filtroCol) { s.innerHTML = '<option value="">Valor</option>'; s.disabled = true; return; }
      const c = COLS.find((x) => x.id === filtroCol);
      const vals = new Map();
      for (let i = 0; i < N; i++) if (falhas[i] === 0) { const v = String(c.v(i)); vals.set(v, (vals.get(v) || 0) + 1); }
      const ord = [...vals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 400);
      s.innerHTML = '<option value="">Valor</option>' + ord.map(([v, n]) => `<option value="${v.replace(/"/g, '&quot;')}">${v} (${fmt.format(n)})</option>`).join('');
      s.disabled = false; s.value = filtroVal;
    }
    function recarregar() {
      const c = filtroCol && filtroVal !== '' ? COLS.find((x) => x.id === filtroCol) : null;
      linhas = [];
      for (let i = 0; i < N; i++) {
        if (falhas[i]) continue;
        if (c) { const ok = String(c.v(i)) === filtroVal; if (ok === inverter) continue; }
        linhas.push(i);
      }
      linhas.sort((a, b) => D.ev.t[b] - D.ev.t[a]);
      if (filtroCol) preencherValores();
      pagina = 1; desenhar();
    }
    function desenhar() {
      const total = linhas.length, paginas = Math.max(1, Math.ceil(total / POR_PAG));
      pagina = Math.min(Math.max(1, pagina), paginas);
      const vis = COLS.filter((c) => !c.g || gruposVis.has(c.g));
      const pag = linhas.slice((pagina - 1) * POR_PAG, pagina * POR_PAG);
      // cabeçalho de grupos
      let gr = '<tr class="tp-grupos-linha"><th class="tp-selcol tp-vazio"></th>';
      let k = 0;
      while (k < vis.length) {
        const g = vis[k].g; let n = 0; while (k + n < vis.length && vis[k + n].g === g) n++;
        const G = GRUPOS.find((x) => x.id === g);
        gr += G ? `<th colspan="${n}" style="background:${G.cor}">${G.nome}</th>` : `<th colspan="${n}" class="tp-vazio"></th>`;
        k += n;
      }
      gr += '</tr>';
      const todosSel = pag.length && pag.every((i) => sel.has(i));
      const cab = `<tr><th class="tp-selcol"><input type="checkbox" id="t-todos" aria-label="Selecionar todos os sinistros da página" ${todosSel ? 'checked' : ''}></th>${vis.map((c) => `<th>${c.t}</th>`).join('')}</tr>`;
      const corpo = pag.map((i) => `<tr class="${sel.has(i) ? 'tp-sel' : ''}" data-i="${i}"><td class="tp-selcol"><input type="checkbox" aria-label="Selecionar sinistro ${D.ev.prot[i]}" ${sel.has(i) ? 'checked' : ''}></td>${vis.map((c) => {
        const v = c.v(i);
        if (c.link) return `<td><button type="button" class="tp-link" data-ver="${i}">${v}</button></td>`;
        return `<td class="${c.esq ? 'tp-esq' : ''}">${v}</td>`;
      }).join('')}</tr>`).join('') || `<tr><td colspan="${vis.length + 1}" style="text-align:center;padding:14px">Nenhum sinistro atende aos filtros.</td></tr>`;
      $('#t-tabela').innerHTML = `<thead>${gr}${cab}</thead><tbody>${corpo}</tbody>`;
      $('#t-todos').addEventListener('change', (e) => { pag.forEach((i) => (e.target.checked ? sel.add(i) : sel.delete(i))); desenhar(); });
      $('#t-tabela tbody').querySelectorAll('input[type=checkbox]').forEach((cb) => cb.addEventListener('change', (e) => {
        const i = Number(e.target.closest('tr').dataset.i); if (e.target.checked) sel.add(i); else sel.delete(i); desenhar();
      }));
      $('#t-tabela tbody').querySelectorAll('[data-ver]').forEach((b) => b.addEventListener('click', () => mostrarNoMapa(Number(b.dataset.ver))));
      $('#t-pag-txt').textContent = `Página ${pagina} de ${paginas}`;
      $('#t-prim').disabled = $('#t-ant').disabled = pagina <= 1;
      $('#t-prox').disabled = $('#t-ult').disabled = pagina >= paginas;
      $('#t-contador').textContent = `${fmt.format(sel.size)} selecionados / ${pag.length} na página / ${fmt.format(total)} no total`;
      const nada = sel.size === 0;
      $('#t-ver').disabled = nada; $('#t-exportar').disabled = nada; $('#t-limpar-sel').disabled = nada; $('#t-filtrar-sel').disabled = nada;
      $('#t-exportar-todos').disabled = total === 0;
    }
    function verNoMapa() {
      const ids = [...sel].filter((i) => E.temGeo[i]);
      if (!ids.length) return;
      if (ids.length === 1) return mostrarNoMapa(ids[0]);
      mapa.fitBounds(ids.map((i) => [E.lat[i], E.lon[i]]), { padding: [30, 30], maxZoom: 14 });
      $('#pn-mapa').scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    function exportar(ids, nome) {
      const ev = D.ev, dic = D.dic;
      const cab = ['protocolo', 'data', 'hora', 'dia_semana', 'rodovia', 'km', 'sentido', 'municipio', 'cod_ibge', 'regional', 'uba', 'tipo_sinistro', 'classificacao', 'vitimas_leves', 'vitimas_graves', 'vitimas_fatais', ...dic.veic.map((v) => 'veic_' + v.k), 'latitude', 'longitude', 'origem_coordenada', 'subtrecho_der', 'administracao', 'tipo_pista'];
      const q = (s) => `"${String(s).replace(/"/g, '""')}"`;
      const rows = ids.sort((a, b) => ev.t[a] - ev.t[b]).map((i) => [ev.prot[i], dataTxt(ev.t[i]), horaTxt(ev.t[i]), DIAS[E.dow[i]], dic.rod[ev.rod[i]], ev.km[i] == null ? '' : (ev.km[i] / 10).toFixed(1).replace('.', ','),
        dic.sent[ev.sent[i]], ev.mun[i] >= 0 ? dic.mun[ev.mun[i]] : '', ev.mun[i] >= 0 ? dic.mun_cod[ev.mun[i]] : '', dic.reg[ev.reg[i]], dic.uba[ev.uba[i]], dic.tipo[ev.tipo[i]], dic.cls[ev.cls[i]],
        ev.L[i], ev.G[i], ev.F[i], ...dic.veic.map((v) => ev['v_' + v.k][i]), E.temGeo[i] ? String(E.lat[i].toFixed(5)).replace('.', ',') : '', E.temGeo[i] ? String(E.lon[i].toFixed(5)).replace('.', ',') : '',
        ['SIRGEO', 'Marco km SIRGEO', 'Sem coordenada', 'GPS (planilha DER)'][ev.geo[i]], ev.seg[i] >= 0 ? E.segP[ev.seg[i]].id : '', E.segAdm[i] >= 0 ? E.adm[E.segAdm[i]] : '', E.segPista[i] >= 0 ? E.pista[E.segPista[i]] : ''].map(q).join(';'));
      const blob = new Blob(['﻿' + cab.join(';') + '\n' + rows.join('\n')], { type: 'text/csv;charset=utf-8' });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${nome}_${new Date().toISOString().slice(0, 10)}.csv`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    }
    return { montar, recarregar };
  })();

  function mostrarNoMapa(i) {
    if (!E.temGeo[i]) return;
    if (modoMapa !== 'pontos') document.querySelector('#m-modo button[data-modo="pontos"]').click();
    $('#pn-mapa').scrollIntoView({ behavior: 'smooth', block: 'center' });
    mapa.setView([E.lat[i], E.lon[i]], 14);
    setTimeout(() => L.popup({ maxWidth: 360 }).setLatLng([E.lat[i], E.lon[i]]).setContent(popupEvento(i)).openOn(mapa), 350);
  }

  // ------------------------------------------------------------- inicialização
  async function iniciar() {
    try {
      const [dados, geo] = await Promise.all([
        fetch('dados/painel/painel_dados.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),
        fetch('dados/painel/municipios_sp.geojson').then((r) => (r.ok ? r.json() : null)).catch(() => null),
        fetch('dados/painel/malha_rodoviaria.geojson').then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]).then((x) => { malhaGeo = x[2]; return x; });
      D = dados; munGeo = geo;
    } catch (e) {
      $('#pn-carregando').textContent = 'Não foi possível carregar os dados do painel.';
      return;
    }
    carregarCores();
    derivar();
    const m = D.meta;
    $('#pn-atualizacao').textContent = `Último registro: ${dataTxt(m.ultimo_registro)} ${horaTxt(m.ultimo_registro)} · extração do BI em ${m.extraido_em.slice(0, 10).split('-').reverse().join('/')}`;
    $('#pn-badge').textContent = `DER/SP · SIGOR · ${E.anos[0]}–${E.anos[E.anos.length - 1]} · ${fmt.format(N)} sinistros`;
    $('#n-geo').textContent = `${fmt.format(m.geo.original)} (${fmt1.format(pct(m.geo.original, N))}%)`;
    $('#n-km').textContent = fmt.format(m.geo.km_sirgeo);
    $('#n-gps').textContent = fmt.format(m.geo.gps || 0);
    $('#n-seggps').textContent = fmt.format(m.geo.seg_gps || 0);
    $('#n-semgeo').textContent = fmt.format(m.geo.sem);
    $('#n-vitcad').textContent = fmt.format(m.n_vitimas_cad);
    if (malhaGeo) {
      let lig = 0; for (let i = 0; i < N; i++) if (D.ev.seg[i] >= 0) lig++;
      $('#n-malha').textContent = `${fmt.format(malhaGeo.features.length)} subtrechos (cadastro atualizado até ${malhaGeo.metadata.atualizado_ate.split('-').reverse().join('/')}); ${fmt1.format(pct(lig, N))}% dos sinistros ligados a um subtrecho pela posição (${fmt.format(m.geo.seg_gps || 0)} por coordenada GPS) ou pela rodovia e pelo km`;
    }
    $('#n-vitdesde').textContent = dataTxt(m.vitimas_cad_desde);
    $('#vv-desde').textContent = MESES_LONGOS[new Date(m.vitimas_cad_desde * 60000).getUTCMonth()].toLowerCase() + ' de ' + new Date(m.vitimas_cad_desde * 60000).getUTCFullYear();
    montarControles();
    montarMapa();
    Tabela.montar();
    $('#vv-pct').addEventListener('change', desenharVitimas);
    aplicar();
    $('#pn-carregando').remove();
    prepararPeriodos();
    atualizar();
  }
  document.addEventListener('DOMContentLoaded', iniciar);
})();
