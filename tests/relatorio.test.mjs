// Roda o JavaScript do relatório num DOM mínimo e confere se os números do texto,
// dos gráficos e do README batem entre si. Sem dependências:
//   node --test tests/relatorio.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const RAIZ = new URL("../", import.meta.url);
const HTML = readFileSync(new URL("app/index.html", RAIZ), "utf8");
const README = readFileSync(new URL("README.md", RAIZ), "utf8");

const ENTIDADES = { "&lt;": "<", "&gt;": ">", "&amp;": "&", "&quot;": '"', "&#39;": "'" };
const decodificar = (s) => s.replace(/&(lt|gt|amp|quot|#39);/g, (m) => ENTIDADES[m]);

// Texto corrido do <main>: tags de trecho somem e tags de bloco viram espaço.
function textoPlano(html) {
  const corpo = html.slice(html.indexOf("<main>"), html.indexOf("</main>"));
  return decodificar(corpo.replace(/<\/?(strong|small|code|a|em|span|i)\b[^>]*>/g, "").replace(/<[^>]+>/g, " "))
    .replace(/\s+/g, " ");
}

// ---------- DOM mínimo: só o que o script da página usa ----------
class Elemento {
  constructor(tag) {
    Object.assign(this, { tag, filhos: [], atributos: {}, style: {}, dataset: {}, eventos: {}, html: [] });
    Object.assign(this, { textContent: "", innerHTML: "", className: "", hidden: false, clientWidth: 720 });
    this.classList = { add() {}, remove() {} };
  }
  setAttribute(k, v) { this.atributos[k] = String(v); }
  appendChild(filho) { this.filhos.push(filho); return filho; }
  append(...filhos) { this.filhos.push(...filhos); }
  replaceChildren(...filhos) { this.filhos = filhos; }
  addEventListener(tipo, fn) { (this.eventos[tipo] ??= []).push(fn); }
  getBoundingClientRect() { return { x: 0, y: 0, width: 100, height: 20 }; }
  insertAdjacentHTML(_, html) { this.html.push(html); }
}

function rodarPagina() {
  const scripts = [...HTML.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
  const principal = scripts.find((s) => s.includes("const D = {"));
  assert.ok(principal, "script principal do relatório não encontrado");
  const porId = new Map();
  const botoes = ["espn", "outras"].map((fonte) => Object.assign(new Elemento("button"), { dataset: { fonte } }));
  const codigos = [...HTML.matchAll(/<pre><code data-lang="([^"]+)">([\s\S]*?)<\/code><\/pre>/g)]
    .map(([, lang, corpo]) => Object.assign(new Elemento("code"), { dataset: { lang }, textContent: decodificar(corpo) }));
  const document = {
    getElementById: (id) => porId.get(id) ?? porId.set(id, new Elemento("div")).get(id),
    createElement: (tag) => new Elemento(tag),
    createElementNS: (_, tag) => new Elemento(tag),
    querySelectorAll: (sel) => ({ "[data-fonte]": botoes, "pre code[data-lang]": codigos })[sel] ?? [],
    querySelector: () => botoes[0],
  };
  const contexto = vm.createContext({ document, innerWidth: 1024, innerHeight: 768, addEventListener() {} });
  vm.runInContext(`${principal}\n;globalThis.D = D;`, contexto);
  return { D: JSON.parse(JSON.stringify(contexto.D)), porId, codigos };
}

const pagina = rodarPagina();
const D = pagina.D;
const soma = (xs) => xs.reduce((a, b) => a + b, 0);
const fmt = (v, d = 0) => v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (parte, total, d = 1) => fmt((100 * parte) / total, d);
// a mesma conta da consulta SQL do passo 05: altura fora da grade de polegadas inteiras
const foraDaGrade = (pares) =>
  soma(pares.filter(([a]) => Math.abs(a - Math.round(Math.round(a / 0.0254) * 0.0254 * 100) / 100) > 0.001).map((p) => p[1]));

const fontes = Object.fromEntries(D.fontes.map(([nome, n]) => [nome, n]));
const comEspn = soma(D.espn.map((d) => d[1]));
const outras = soma(D.outras.map((d) => d[1]));
const semAltura = fontes["Sem altura"];
const jogadores = comEspn + outras + semAltura;
const linhas = soma(D.cobertura.map((c) => c[1]));
const v1 = soma(D.cobertura.map((c) => c[2]));
const v2 = soma(D.cobertura.map((c) => c[3]));
const ano = Object.fromEntries(D.cobertura.map((c) => [c[0], c]));
const falta = (c) => (100 * (c[1] - c[2])) / c[1];

test("os agregados do relatório fecham entre si", () => {
  assert.deepEqual(D.cobertura.map((c) => c[0]), [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]);
  assert.equal(soma(D.fontes.filter(([nome]) => nome !== "Sem altura").map((f) => f[1])), outras);
  assert.equal(soma(D.posicao.map((p) => p[1][0])), comEspn);
  assert.equal(soma(D.posicao.map((p) => p[2][0])), outras);
  for (const [a, n, c1, c2] of D.cobertura) assert.ok(c1 <= c2 && c2 <= n, `cobertura de ${a}`);
  // a média por posição (cada jogador uma vez) tem de bater com o histograma de alturas
  const media = (pares) => soma(pares.map(([a, n]) => a * n)) / soma(pares.map((p) => p[1]));
  assert.ok(Math.abs(media(D.espn) - media(D.posicao.map((p) => [p[1][1], p[1][0]]))) < 0.001);
  assert.ok(Math.abs(media(D.outras) - media(D.posicao.map((p) => [p[2][1], p[2][0]]))) < 0.001);
  assert.equal(foraDaGrade(D.espn), 0);
});

test("os números escritos no texto batem com os agregados", () => {
  const texto = textoPlano(HTML);
  const outrosAnos = D.cobertura.filter((c) => c[0] < 2024).map((c) => (100 * c[3]) / c[1]);
  const faltaAte2023 = D.cobertura.filter((c) => c[0] <= 2023).map(falta);
  const difs = D.posicao.map((p) => 100 * (p[2][1] - p[1][1]));
  const esperados = [
    `Elencos ${D.cobertura.length * 20}`,
    `Jogadores ${fmt(jogadores)}`,
    `Linhas de elenco ${fmt(linhas)}`,
    `Cobertura de altura ${pct(v2, linhas)}%`,
    `era ${pct(v1, linhas)}% só com a ESPN`,
    `${fmt(linhas)} linhas, uma por jogador em cada elenco`,
    `${pct(v2, linhas)}% das linhas com altura`,
    `${fmt(jogadores)} linhas`,
    `${outras + semAltura} dos ${fmt(jogadores)} jogadores (${pct(outras + semAltura, jogadores, 0)}%)`,
    `${outras + semAltura} jogadores sem altura`,
    `entre ${fmt(Math.min(...faltaAte2023))}% e ${fmt(Math.max(...faltaAte2023))}% das linhas de elenco`,
    `subia para ${fmt(falta(ano[2024]))}% em 2024 e ${fmt(falta(ano[2025]))}% em 2025`,
    `apenas ${D.espn.length} valores diferentes`,
    `entre ${fmt(D.espn[0][0], 2)} m e ${fmt(D.espn.at(-1)[0], 2)} m`,
    `${foraDaGrade(D.outras)} das ${outras} alturas de outras fontes`,
    `Os outros ${fmt(comEspn)} têm a altura da ESPN`,
    `resolveu poucos casos (${fontes.Wikidata})`,
    `${outras} jogadores ganharam altura`,
    `subiu de ${pct(v1, linhas)}% para ${pct(v2, linhas)}%`,
    `em 2025, de ${pct(ano[2025][2], ano[2025][1])}% para ${pct(ano[2025][3], ano[2025][1])}%`,
    `de ${fmt(Math.min(...difs), 1)} a ${fmt(Math.max(...difs), 1)} cm acima`,
    `Os ${semAltura} que ficaram sem altura`,
    `${semAltura} jogadores continuaram sem altura`,
    `nacionalidades e ${fmt(comEspn)} alturas`,
    `Transfermarkt ${fontes.Transfermarkt} alturas`,
    `Wikipedia (en e pt) ${fontes["Wikipedia (en)"] + fontes["Wikipedia (pt)"]} alturas`,
    `Wikidata ${fontes.Wikidata} alturas`,
    `Conferência manual ${fontes["Conferência manual"]} alturas`,
    `(${pct(ano[2024][3], ano[2024][1])}% e ${pct(ano[2025][3], ano[2025][1])}%, contra ${fmt(Math.min(...outrosAnos))}% a ${fmt(Math.max(...outrosAnos))}% nos outros anos)`,
  ];
  for (const e of esperados) assert.ok(texto.includes(e), `o texto não traz "${e}"`);
});

test("a tabela de fonte_elenco soma as linhas de elenco", () => {
  const fonte = Object.fromEntries(
    [...HTML.matchAll(/<td><code>(\w+)<\/code><\/td><td>([\d.]+)<\/td>/g)].map(([, nome, n]) => [nome, Number(n.replace(/\./g, ""))]),
  );
  assert.equal(soma(Object.values(fonte)), linhas);
  assert.ok(textoPlano(HTML).includes(`São ${fonte.escalacoes_partidas + fonte.elenco_copa_do_brasil} linhas`));
});

test("a tabela de cobertura montada pela página fecha com os números da capa", () => {
  const capa = {
    linhas: HTML.match(/Linhas de elenco<\/p><p class="tile-valor">([\d.]+)</)[1],
    v2: HTML.match(/Cobertura de altura<\/p><p class="tile-valor">([\d,]+)<small>%/)[1],
    v1: HTML.match(/era ([\d,]+)% só com a ESPN/)[1],
  };
  const tabela = pagina.porId.get("tabela-cobertura").filhos[0];
  const corpo = tabela.filhos[0].html;
  assert.equal(corpo.length, D.cobertura.length + 1);
  assert.ok(corpo.at(-1).includes(`<td>${capa.linhas}</td><td>${capa.v1}%</td><td>${capa.v2}%</td>`), corpo.at(-1));
  assert.ok(pagina.porId.get("legenda-alturas").textContent.includes(`(${fmt(comEspn)})`));
});

test("o README repete os mesmos números", () => {
  const esperados = [
    `${D.cobertura.length * 20} páginas de elenco (20 clubes em ${D.cobertura.length} temporadas)`,
    `só existem ${D.espn.length} valores diferentes`,
    `${fmt(v1)} de ${fmt(linhas)} linhas de elenco com altura na ESPN (${pct(v1, linhas)}%) e ${fmt(v2)} após os complementos (${pct(v2, linhas)}%)`,
    `nacionalidades e ${fmt(comEspn)} alturas`,
    `| Transfermarkt | ${fontes.Transfermarkt} alturas |`,
    `| Wikipedia (en e pt) | ${fontes["Wikipedia (en)"] + fontes["Wikipedia (pt)"]} alturas |`,
    `| Wikidata | ${fontes.Wikidata} alturas |`,
  ];
  for (const e of esperados) assert.ok(README.includes(e), `o README não traz "${e}"`);
});

test("o destaque de código não perde nem troca caracteres", () => {
  assert.deepEqual(pagina.codigos.map((c) => c.dataset.lang), ["url", "sql", "python", "sql", "sparql"]);
  for (const c of pagina.codigos) {
    assert.equal(decodificar(c.innerHTML.replace(/<\/?span[^>]*>/g, "")), c.textContent, c.dataset.lang);
  }
  const sql = pagina.codigos[1].innerHTML;
  assert.ok(sql.startsWith('<span class="tk-palavra">SELECT</span>'));
  assert.ok(pagina.codigos[2].innerHTML.startsWith('<span class="tk-comentario"># trechos de scripts/preparar_app.py</span>'));
});

test("a página publicada não carrega a base completa nem scripts de fora", () => {
  // a base completa (app/dados.js, gerada com --app) nunca entra no relatório público
  assert.ok(!HTML.includes("dados.js"));
  assert.ok(!/window\.FUTEBOL/.test(HTML));
  assert.deepEqual([...HTML.matchAll(/<script\b[^>]*\bsrc=/g)], []);
  assert.equal([...HTML.matchAll(/<script>/g)].length, 3);
});
