"""Gera o relatorio HTML autocontido a partir do modelo do parser."""

import json
import os

from .assets_css import CSS
from .assets_js import JS

RAW_LIMIT_BYTES = 12 * 1024 * 1024


def _fmt_int(n):
    return "{:,}".format(n).replace(",", ".")


def _fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%.1f %s" % (n, unit)).replace(".0 ", " ")
        n /= 1024.0


def _period(meta):
    a = (meta.get("firstTimestamp") or "")[11:19]
    b = (meta.get("lastTimestamp") or "")[11:19]
    if not a and not b:
        return "—"
    return "%s → %s" % (a or "?", b or "?")


def _embed(data):
    """JSON seguro dentro de <script>."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build(model, include_raw=True):
    meta = model["meta"]
    errors = model["errors"]
    sql = model["sql"]
    events = model["events"]

    keep_raw = include_raw and meta["bytes"] <= RAW_LIMIT_BYTES
    payload = {
        "meta": meta,
        "errors": errors,
        "sql": sql,
        "events": events,
        "groups": model["groups"],
        "lines": model["lines"] if keep_raw else None,
    }

    levels = dict(model["groups"]["byLevel"])
    level_pills = "".join(
        '<button class="pill" onclick="toggleLevel(\'%s\', this)">%s <b>%s</b></button>'
        % (lv, lv.lower(), _fmt_int(c))
        for lv, c in sorted(levels.items(), key=lambda kv: -kv[1])
    )

    chips = [
        ("linhas", _fmt_int(meta["lines"])),
        ("período", _period(meta)),
        ("erros", _fmt_int(len(errors))),
        ("SQL", _fmt_int(len(sql))),
        ("eventos", _fmt_int(len(events))),
        ("tamanho", _fmt_bytes(meta["bytes"])),
    ]
    if meta.get("appserver"):
        chips.append(("AppServer", meta["appserver"]))
    chips_html = "".join(
        '<span class="chip">%s <b>%s</b></span>' % (k, v) for k, v in chips
    )

    raw_note = ("" if keep_raw else
                '<span class="chip">log bruto <b>não embutido</b></span>')

    return TEMPLATE % {
        "title": meta["file"],
        "css": CSS,
        "js": JS,
        "chips": chips_html + raw_note,
        "file": meta["file"],
        "path": meta["path"],
        "n_errors": _fmt_int(len(errors)),
        "n_sql": _fmt_int(len(sql)),
        "n_events": _fmt_int(len(events)),
        "levels": level_pills,
        "data": _embed(payload),
    }


def write(model, out_path, include_raw=True):
    html = build(model, include_raw=include_raw)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return os.path.abspath(out_path)


TEMPLATE = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s — LogProfiler Console</title>
<style>%(css)s</style></head><body>
<header><div class="hwrap">
  <div class="title">
    <h1>LogProfiler Console</h1>
    <span class="file">%(file)s</span>
  </div>
  <div class="chips">%(chips)s</div>
  <div class="searchrow">
    <input id="q" placeholder="buscar em tudo — mensagem, variável, valor, SQL, alias, log bruto..."
           autocomplete="off" spellcheck="false">
    <span class="hint">&#8984;F foca &middot; Esc limpa</span>
  </div>
  <nav>
    <button class="on" onclick="setView('errors', this)">Erros<span class="n" id="n-errors">%(n_errors)s</span></button>
    <button onclick="setView('sql', this)">SQL<span class="n">%(n_sql)s</span></button>
    <button onclick="setView('events', this)">Eventos<span class="n">%(n_events)s</span></button>
    <button onclick="setView('raw', this)">Log bruto</button>
  </nav>
</div></header>

<main>
  <div class="cols" id="view-errors">
    <aside id="groups"></aside>
    <div id="errors-list"></div>
  </div>

  <div class="viewbox" id="view-sql" style="display:none">
    <div id="sql-list"></div>
  </div>

  <div class="viewbox" id="view-events" style="display:none">
    <div class="filterrow">%(levels)s</div>
    <div id="ev-list"></div>
  </div>

  <div class="viewbox" id="view-raw" style="display:none">
    <div id="raw-list"></div>
  </div>
</main>

<script>window.__DATA__ = %(data)s;</script>
<script>%(js)s</script>
</body></html>
"""
