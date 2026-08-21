JS = r"""
const D = window.__DATA__;
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const esc = s => String(s == null ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const nf = n => n.toLocaleString("pt-BR");

let query = "";
let group = null;          // {kind, value}
let view = "errors";

/* ---------------------------------------------------------------- helpers */
function hit(text) {
  if (!query) return true;
  return String(text || "").toLowerCase().includes(query);
}
function mark(text) {
  const s = esc(text);
  if (!query) return s;
  const i = s.toLowerCase().indexOf(query);
  if (i < 0) return s;
  return s.slice(0, i) + "<mark>" + s.slice(i, i + query.length) + "</mark>"
       + s.slice(i + query.length);
}
const SQL_KWS = ["INSERT\\s+INTO", "DELETE\\s+FROM", "GROUP\\s+BY", "ORDER\\s+BY",
  "UNION\\s+ALL", "INNER\\s+JOIN", "LEFT\\s+JOIN", "RIGHT\\s+JOIN", "OUTER\\s+JOIN",
  "CROSS\\s+JOIN", "SELECT", "UPDATE", "VALUES", "HAVING", "EXISTS", "UNION",
  "WHERE", "FROM", "JOIN", "SET", "AND", "OR"].join("|");
const SQL_INLINE = new Set(["AND", "OR", "EXISTS", "SET"]);

// uma passada so: strings e palavras-chave na mesma alternancia, senao um
// "INNER JOIN" ja substituido volta a casar em "JOIN" e quebra duas vezes
function fmtSql(sql) {
  const re = new RegExp("('(?:[^']*)')|\\b(" + SQL_KWS + ")\\b", "gi");
  const out = esc(sql).replace(re, (m, str) => {
    if (str !== undefined) return '<span class="str">' + m + "</span>";
    const kw = m.toUpperCase().replace(/\s+/g, " ");
    return (SQL_INLINE.has(kw) ? "" : "\n") + '<span class="kw">' + kw + "</span>";
  });
  return out.replace(/^\n/, "");
}

/* ---------------------------------------------------------------- erros */
function errorMatches(e) {
  if (group) {
    if (group.kind === "message" && e.signature !== group.value) return false;
    if (group.kind === "source" && (e.source || "(sem fonte)") !== group.value) return false;
    if (group.kind === "thread" && (e.threadName || e.threadId) !== group.value) return false;
  }
  if (!query) return true;
  if (hit(e.message) || hit(e.source) || hit(e.func) || hit(e.threadName)
      || hit(e.threadId) || hit(e.time)) return true;
  if (e.callstack.some(c => hit(c.func) || hit(c.source))) return true;
  if (e.publics.some(v => hit(v.name) || hit(v.value))) return true;
  if (e.frames.some(f => hit(f.func) || f.vars.some(v => hit(v.name) || hit(v.value)))) return true;
  if (e.aliases.some(a => hit(a.alias) || hit(a.table)
      || a.fields.some(v => hit(v.name) || hit(v.value)))) return true;
  return false;
}

function renderErrors() {
  const list = D.errors.filter(errorMatches);
  const root = $("#errors-list");
  if (!list.length) {
    root.innerHTML = '<div class="empty">Nenhum erro corresponde ao filtro.</div>';
    return;
  }
  root.innerHTML = list.map(e => {
    const i = D.errors.indexOf(e);
    return `<div class="card" data-err="${i}">
      <div class="chead" onclick="toggleErr(${i})">
        <span class="tw">&#9654;</span>
        <div class="cmain">
          <div class="cmsg">${mark(e.message)}</div>
          <div class="cmeta">
            <span class="tag e">${esc(e.time)}</span>
            <span class="tag t">thread ${esc(e.threadId)}</span>
            ${e.func ? `<span>${mark(e.func)}(${mark(e.source)}) linha ${esc(e.sourceLine)}</span>` : ""}
          </div>
        </div>
        <div class="cmeta" style="flex:none">
          <span class="tag t">${e.callstack.length} stack</span>
          <span class="tag t">${nf(e.varCount)} vars</span>
          <span class="tag t">${e.aliases.length} alias</span>
        </div>
      </div>
      <div class="cbody" id="body-${i}"></div>
    </div>`;
  }).join("");
  $("#n-errors").textContent = list.length === D.errors.length
    ? nf(D.errors.length) : nf(list.length) + "/" + nf(D.errors.length);
}

function toggleErr(i) {
  const card = $(`[data-err="${i}"]`);
  const body = $("#body-" + i);
  const opening = !card.classList.contains("open");
  card.classList.toggle("open");
  if (opening && !body.dataset.built) {
    body.innerHTML = errBody(i);
    body.dataset.built = "1";
    if (query) filterVars(i, query);
  }
}

function errBody(i) {
  const e = D.errors[i];
  const sqls = D.sql.filter(s => String(s.thread) === String(e.threadId)
    && s.timestamp && s.timestamp.includes(e.time));
  const tabs = [];
  if (e.details && e.details.length) tabs.push(["det", "Detalhe", e.details.length]);
  tabs.push(
    ["stack", "Callstack", e.callstack.length],
    ["vars", "Variáveis", e.varCount],
    ["sql", "SQL", sqls.length],
    ["alias", "Aliases", e.aliases.length],
    ["env", "Ambiente", e.environment.length],
    ["raw", "Bruto", 0]);
  return `<div class="subnav">${tabs.map((t, k) =>
      `<button class="${k === 0 ? "on" : ""}" onclick="subTab(${i},'${t[0]}',this)">
        ${t[1]}${t[2] ? `<span class="n">${nf(t[2])}</span>` : ""}</button>`).join("")}</div>
    ${e.details && e.details.length
      ? `<div class="pane on" id="p-${i}-det"><div class="code"><pre>${
          e.details.map(d => mark(d)).join("\n")}</pre></div></div>` : ""}
    <div class="pane ${e.details && e.details.length ? "" : "on"}" id="p-${i}-stack">${paneStack(e)}</div>
    <div class="pane" id="p-${i}-vars">${paneVars(i, e)}</div>
    <div class="pane" id="p-${i}-sql">${paneSql(sqls)}</div>
    <div class="pane" id="p-${i}-alias">${paneAlias(i, e)}</div>
    <div class="pane" id="p-${i}-env">${paneEnv(e)}</div>
    <div class="pane" id="p-${i}-raw"><div class="code"><pre>${esc(e.raw)}</pre></div></div>`;
}

function subTab(i, name, btn) {
  $$(`#body-${i} .pane`).forEach(p => p.classList.remove("on"));
  $(`#p-${i}-${name}`).classList.add("on");
  $$(`#body-${i} .subnav button`).forEach(b => b.classList.remove("on"));
  btn.classList.add("on");
}

function paneStack(e) {
  if (!e.callstack.length) return '<div class="empty">Sem callstack.</div>';
  const rows = e.callstack.map((c, k) => `<tr>
    <td class="num">${k + 1}</td>
    <td class="mono">${mark(c.func)}</td>
    <td class="mono">${mark(c.source)}</td>
    <td class="num">${esc(c.line)}</td>
    <td class="mono" style="color:var(--fg-faint)">${esc(c.date)}</td></tr>`).join("");
  return `<div class="scroll"><table><thead><tr><th class="num">#</th><th>Função</th>
    <th>Fonte</th><th class="num">Linha</th><th>Compilação</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

function paneVars(i, e) {
  return `<div class="filterrow">
      <input id="vf-${i}" placeholder="filtrar por nome ou valor..."
             oninput="filterVars(${i}, this.value)">
      <button class="pill on" data-scope="all" onclick="scopeVars(${i},'all',this)">tudo</button>
      <button class="pill" data-scope="Public" onclick="scopeVars(${i},'Public',this)">públicas</button>
      <button class="pill" data-scope="Param" onclick="scopeVars(${i},'Param',this)">parâmetros</button>
      <button class="pill" data-scope="Local" onclick="scopeVars(${i},'Local',this)">locais</button>
    </div>
    <div class="scroll"><table><thead><tr><th>Escopo</th><th>Frame</th><th>Nome</th>
      <th>Tipo</th><th>Valor</th></tr></thead><tbody id="vb-${i}">${varRows(e)}</tbody>
    </table></div>`;
}

function varRows(e, filter, scope) {
  const rows = [];
  const push = (v, frame) => {
    if (scope && scope !== "all" && !v.kind.startsWith(scope)) return;
    if (filter && !(v.name.toLowerCase().includes(filter)
        || String(v.value).toLowerCase().includes(filter))) return;
    rows.push(`<tr><td class="mono">${esc(v.kind)}</td>
      <td class="mono" style="color:var(--fg-dim)">${esc(frame)}</td>
      <td class="mono"><b>${esc(v.name)}</b></td>
      <td class="mono">${esc(v.type)}</td>
      <td class="val">${esc(v.value)}</td></tr>`);
  };
  e.publics.forEach(v => push(v, "—"));
  e.frames.forEach(f => f.vars.forEach(v => push(v, f.func)));
  if (!rows.length) return '<tr><td colspan="5" class="empty">Nada encontrado.</td></tr>';
  return rows.join("");
}

function filterVars(i, value) {
  const scope = ($(`#body-${i} .pill.on`) || {}).dataset
    ? $(`#body-${i} .pill.on`).dataset.scope : "all";
  $("#vb-" + i).innerHTML = varRows(D.errors[i], value.toLowerCase().trim(), scope);
}
function scopeVars(i, scope, btn) {
  $$(`#body-${i} .pill`).forEach(b => b.classList.remove("on"));
  btn.classList.add("on");
  const f = $(`#vf-${i}`).value.toLowerCase().trim();
  $("#vb-" + i).innerHTML = varRows(D.errors[i], f, scope);
}

function paneSql(sqls) {
  if (!sqls.length) return '<div class="empty">Nenhum SQL neste erro.</div>';
  return sqls.map(s => sqlCard(s)).join("");
}

function paneAlias(i, e) {
  if (!e.aliases.length) return '<div class="empty">Sem dumps de alias.</div>';
  const rows = e.aliases.map((a, k) => `<tr onclick="toggleAlias(${i},${k})"
      style="cursor:pointer">
    <td class="mono"><b>${mark(a.alias)}</b></td>
    <td class="mono">${mark(a.table)}</td>
    <td class="mono">${esc(a.rdd)}</td>
    <td class="num">${esc(a.recno)}</td>
    <td class="num">${esc(a.total)}</td>
    <td class="num">${a.fields.length}</td></tr>
    <tr id="al-${i}-${k}" style="display:none"><td colspan="6">
      ${a.indexes.length ? '<div style="font-family:var(--mono);font-size:11.5px;color:var(--fg-dim);margin-bottom:6px">'
        + a.indexes.map(x => esc(x)).join("<br>") + "</div>" : ""}
      <table>${a.fields.map(f => `<tr><td class="mono"><b>${esc(f.name)}</b></td>
        <td class="mono">${esc(f.type)}</td>
        <td class="val">${esc(f.value)}</td></tr>`).join("")}</table></td></tr>`).join("");
  return `<div class="scroll"><table><thead><tr><th>Alias</th><th>Tabela</th>
    <th>RDD</th><th class="num">Recno</th><th class="num">Total</th>
    <th class="num">Campos</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}
function toggleAlias(i, k) {
  const r = $(`#al-${i}-${k}`);
  r.style.display = r.style.display === "none" ? "" : "none";
}

function paneEnv(e) {
  if (!e.environment.length) return '<div class="empty">Sem dados de ambiente.</div>';
  return `<div class="scroll"><table><tbody>${e.environment.map(kv =>
    `<tr><td class="mono" style="width:32%"><b>${esc(kv[0])}</b></td>
     <td class="val">${mark(kv[1])}</td></tr>`).join("")}</tbody></table></div>`;
}

/* ---------------------------------------------------------------- SQL */
function sqlCard(s) {
  return `<div class="sqlcard">
    <div class="sqlhead">
      <span class="tag s">${esc(s.origin)}</span>
      ${s.context ? `<span class="tag t">${esc(s.context)}</span>` : ""}
      <span class="tag t">linha ${nf(s.line)}</span>
      ${s.thread ? `<span class="tag t">thread ${esc(s.thread)}</span>` : ""}
      ${s.count > 1 ? `<span class="tag w">${s.count}x</span>` : ""}
      <button class="copy" onclick="copySql(this)">copiar</button>
    </div>
    <div class="code"><pre data-sql="${esc(s.sql)}">${fmtSql(s.sql)}</pre></div></div>`;
}
function copySql(btn) {
  const pre = btn.closest(".sqlcard").querySelector("pre");
  navigator.clipboard.writeText(pre.dataset.sql).then(() => {
    btn.textContent = "copiado";
    setTimeout(() => (btn.textContent = "copiar"), 1200);
  });
}
function renderSql() {
  const list = D.sql.filter(s => hit(s.sql) || hit(s.origin) || hit(s.context));
  $("#sql-list").innerHTML = list.length
    ? list.map(sqlCard).join("")
    : '<div class="empty">Nenhum SQL corresponde ao filtro.</div>';
}

/* ---------------------------------------------------------------- eventos */
let evLevels = new Set();
function renderEvents() {
  const list = D.events.filter(e =>
    (!evLevels.size || evLevels.has(e.level)) && (hit(e.text) || hit(e.thread)));
  const shown = list.slice(0, 2000);
  $("#ev-list").innerHTML = shown.length
    ? `<div class="scroll" style="max-height:none"><table><thead><tr>
        <th class="num">Linha</th><th>Nível</th><th>Hora</th><th>Thread</th>
        <th>Mensagem</th></tr></thead><tbody>${shown.map(e => `<tr>
        <td class="num">${nf(e.line)}</td>
        <td><span class="tag ${e.level === "ERROR" || e.level === "FATAL" ? "e"
          : e.level === "WARN" ? "w" : "i"}">${e.level}</span></td>
        <td class="mono" style="color:var(--fg-dim)">${esc((e.timestamp || "").slice(11, 19))}</td>
        <td class="mono">${esc(e.thread)}</td>
        <td class="val">${mark(e.text)}</td></tr>`).join("")}</tbody></table></div>
        ${list.length > shown.length ? `<div class="more">mostrando ${nf(shown.length)}
         de ${nf(list.length)} — refine a busca</div>` : ""}`
    : '<div class="empty">Nenhum evento corresponde ao filtro.</div>';
}
function toggleLevel(level, btn) {
  evLevels.has(level) ? evLevels.delete(level) : evLevels.add(level);
  btn.classList.toggle("on");
  renderEvents();
}

/* ---------------------------------------------------------------- bruto */
function renderRaw() {
  const root = $("#raw-list");
  if (!D.lines) {
    root.innerHTML = '<div class="empty">Log bruto não embutido (arquivo muito grande).</div>';
    return;
  }
  if (!query) {
    root.innerHTML = '<div class="empty">Digite na busca do topo para procurar nas '
      + nf(D.lines.length) + ' linhas do log.</div>';
    return;
  }
  const out = [];
  let found = 0;
  for (let i = 0; i < D.lines.length && found < 400; i++) {
    if (!D.lines[i].toLowerCase().includes(query)) continue;
    found++;
    for (let k = Math.max(0, i - 1); k <= Math.min(D.lines.length - 1, i + 1); k++) {
      out.push(`<div class="rawline ${k === i ? "" : "ctx"}">
        <span class="ln">${nf(k + 1)}</span>
        <span class="tx">${k === i ? mark(D.lines[k]) : esc(D.lines[k])}</span></div>`);
    }
    out.push('<div style="height:7px"></div>');
  }
  root.innerHTML = out.length
    ? out.join("") + (found >= 400 ? '<div class="more">primeiras 400 ocorrências</div>' : "")
    : '<div class="empty">Nada encontrado no log bruto.</div>';
}

/* ---------------------------------------------------------------- grupos */
function renderGroups() {
  const box = $("#groups");
  const sec = (title, kind, items) => {
    if (!items.length) return "";
    return `<div class="side"><h3>${title}</h3>${items.slice(0, 14).map(([v, c]) =>
      `<button class="gitem ${group && group.kind === kind && group.value === v ? "on" : ""}"
        onclick="setGroup('${kind}', ${JSON.stringify(v).replace(/'/g, "\\'")})"
        title="${esc(v)}"><span>${esc(v)}</span><span class="c">${nf(c)}</span></button>`
      ).join("")}</div>`;
  };
  box.innerHTML =
    (group ? '<div class="side"><button class="gitem on" onclick="setGroup(null)">'
      + '<span>&#10005; limpar agrupamento</span></button></div>' : "")
    + sec("Por mensagem", "message", D.groups.byMessage)
    + sec("Por fonte", "source", D.groups.bySource)
    + sec("Por thread", "thread", D.groups.byThread);
}
function setGroup(kind, value) {
  group = kind ? { kind, value } : null;
  renderGroups();
  renderErrors();
}

/* ---------------------------------------------------------------- app */
function setView(v, btn) {
  view = v;
  $$("main > .cols, main > div.viewbox").forEach(x => (x.style.display = "none"));
  $("#view-" + v).style.display = v === "errors" ? "grid" : "block";
  $$("nav button").forEach(b => b.classList.remove("on"));
  btn.classList.add("on");
  render();
}
function render() {
  if (view === "errors") renderErrors();
  else if (view === "sql") renderSql();
  else if (view === "events") renderEvents();
  else if (view === "raw") renderRaw();
}
$("#q").addEventListener("input", ev => {
  query = ev.target.value.toLowerCase().trim();
  render();
});
document.addEventListener("keydown", ev => {
  if ((ev.metaKey || ev.ctrlKey) && ev.key === "f") { ev.preventDefault(); $("#q").focus(); }
  if (ev.key === "Escape") { $("#q").value = ""; query = ""; render(); }
});
renderGroups();
render();
"""
