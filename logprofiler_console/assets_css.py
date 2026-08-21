CSS = r"""
:root{
  --bg:#f6f7f9; --panel:#ffffff; --panel-2:#f0f2f5; --line:#dfe3e8;
  --fg:#1b1f24; --fg-dim:#5c6672; --fg-faint:#8a939e;
  --accent:#0b63ce; --accent-soft:#e4eefb;
  --err:#c02a37; --err-soft:#fbe6e8;
  --warn:#9a6400; --warn-soft:#fdf0d8;
  --ok:#0a7a4a; --ok-soft:#e0f3ea;
  --sql:#6b34b8; --sql-soft:#efe6fb;
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    --bg:#14171a; --panel:#1c2024; --panel-2:#23282d; --line:#31373d;
    --fg:#e6e9ec; --fg-dim:#a4adb7; --fg-faint:#79838e;
    --accent:#5aa2f0; --accent-soft:#17293f;
    --err:#ff8189; --err-soft:#3a1f23;
    --warn:#e8b558; --warn-soft:#382d18;
    --ok:#5cd39b; --ok-soft:#163024;
    --sql:#c09cf5; --sql-soft:#2a2140;
  }
}
:root[data-theme="dark"]{
  --bg:#14171a; --panel:#1c2024; --panel-2:#23282d; --line:#31373d;
  --fg:#e6e9ec; --fg-dim:#a4adb7; --fg-faint:#79838e;
  --accent:#5aa2f0; --accent-soft:#17293f;
  --err:#ff8189; --err-soft:#3a1f23;
  --warn:#e8b558; --warn-soft:#382d18;
  --ok:#5cd39b; --ok-soft:#163024;
  --sql:#c09cf5; --sql-soft:#2a2140;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 var(--sans);
     -webkit-font-smoothing:antialiased}
h1,h2,h3{margin:0;font-weight:600}
button{font:inherit;color:inherit}

/* ---------- topo ---------- */
header{position:sticky;top:0;z-index:20;background:var(--panel);
       border-bottom:1px solid var(--line)}
.hwrap{max-width:1500px;margin:0 auto;padding:14px 22px 0}
.title{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.title h1{font-size:16px;letter-spacing:-.01em}
.title .file{font-family:var(--mono);font-size:12.5px;color:var(--fg-dim);
             word-break:break-all}
.chips{display:flex;gap:7px;flex-wrap:wrap;margin:10px 0 0}
.chip{background:var(--panel-2);border:1px solid var(--line);border-radius:999px;
      padding:3px 10px;font-size:12px;color:var(--fg-dim);white-space:nowrap}
.chip b{color:var(--fg);font-weight:600;font-variant-numeric:tabular-nums}
.searchrow{display:flex;gap:10px;margin:12px 0 0;align-items:center}
#q{flex:1;background:var(--bg);border:1px solid var(--line);border-radius:8px;
   padding:9px 12px;font:13px var(--sans);color:var(--fg);outline:none}
#q:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.hint{font-size:11.5px;color:var(--fg-faint);white-space:nowrap}
nav{display:flex;gap:2px;margin:12px 0 0}
nav button{background:none;border:0;border-bottom:2px solid transparent;
           padding:9px 14px;cursor:pointer;color:var(--fg-dim);font-size:13px;
           font-weight:500;border-radius:6px 6px 0 0}
nav button:hover{background:var(--panel-2);color:var(--fg)}
nav button.on{color:var(--accent);border-bottom-color:var(--accent)}
nav button .n{font-variant-numeric:tabular-nums;opacity:.75;margin-left:5px;
              font-size:11.5px}

/* ---------- layout ---------- */
main{max-width:1500px;margin:0 auto;padding:20px 22px 80px}
.cols{display:grid;grid-template-columns:255px minmax(0,1fr);gap:20px;align-items:start}
@media(max-width:1000px){.cols{grid-template-columns:1fr}}
aside{position:sticky;top:186px}
.side{background:var(--panel);border:1px solid var(--line);border-radius:10px;
      padding:12px;margin-bottom:12px}
.side h3{font-size:11px;text-transform:uppercase;letter-spacing:.06em;
         color:var(--fg-faint);margin-bottom:9px}
.gitem{display:flex;justify-content:space-between;gap:8px;align-items:center;
       width:100%;background:none;border:0;text-align:left;cursor:pointer;
       padding:5px 7px;border-radius:6px;font-size:12.5px;color:var(--fg-dim)}
.gitem:hover{background:var(--panel-2);color:var(--fg)}
.gitem.on{background:var(--accent-soft);color:var(--accent);font-weight:600}
.gitem span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gitem .c{font-variant-numeric:tabular-nums;font-size:11.5px;opacity:.8;flex:none}

/* ---------- cards ---------- */
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;
      margin-bottom:9px;overflow:hidden}
.chead{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;
       cursor:pointer;user-select:none}
.chead:hover{background:var(--panel-2)}
.tw{flex:none;width:11px;color:var(--fg-faint);transition:transform .12s;
    margin-top:2px;font-size:11px}
.card.open .tw{transform:rotate(90deg)}
.cmain{flex:1;min-width:0}
.cmsg{font-weight:600;font-size:13.5px;word-break:break-word}
.cmeta{display:flex;gap:8px;flex-wrap:wrap;margin-top:5px;font-size:12px;
       color:var(--fg-dim);font-family:var(--mono)}
.tag{border-radius:5px;padding:1px 7px;font-size:11px;font-family:var(--mono);
     white-space:nowrap}
.tag.t{background:var(--panel-2);color:var(--fg-dim)}
.tag.e{background:var(--err-soft);color:var(--err)}
.tag.w{background:var(--warn-soft);color:var(--warn)}
.tag.i{background:var(--ok-soft);color:var(--ok)}
.tag.s{background:var(--sql-soft);color:var(--sql)}
.cbody{display:none;border-top:1px solid var(--line);padding:0}
.card.open .cbody{display:block}

/* ---------- secoes internas ---------- */
.subnav{display:flex;gap:2px;padding:9px 12px;border-bottom:1px solid var(--line);
        background:var(--panel-2);flex-wrap:wrap}
.subnav button{background:none;border:1px solid transparent;border-radius:6px;
               padding:4px 10px;cursor:pointer;font-size:12px;color:var(--fg-dim)}
.subnav button:hover{background:var(--panel);color:var(--fg)}
.subnav button.on{background:var(--panel);border-color:var(--line);color:var(--fg);
                  font-weight:600}
.subnav button .n{opacity:.7;font-size:11px;margin-left:4px;
                  font-variant-numeric:tabular-nums}
.pane{padding:12px 14px;display:none}
.pane.on{display:block}
.filterrow{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap;align-items:center}
.filterrow input{flex:1;min-width:180px;background:var(--bg);
                 border:1px solid var(--line);border-radius:7px;padding:6px 10px;
                 font:12.5px var(--mono);color:var(--fg);outline:none}
.filterrow input:focus{border-color:var(--accent)}
.pill{background:var(--panel-2);border:1px solid var(--line);border-radius:999px;
      padding:3px 10px;font-size:11.5px;cursor:pointer;color:var(--fg-dim)}
.pill.on{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);
         font-weight:600}

/* ---------- tabelas ---------- */
table{width:100%;border-collapse:collapse;font-size:12.5px}
th{text-align:left;font-weight:600;font-size:11px;text-transform:uppercase;
   letter-spacing:.05em;color:var(--fg-faint);padding:5px 8px;
   border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--panel)}
td{padding:4px 8px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}
tbody tr:hover{background:var(--panel-2)}
td.mono,th.mono{font-family:var(--mono)}
td.val{font-family:var(--mono);word-break:break-word;max-width:0;width:55%}
td.num{text-align:right;font-variant-numeric:tabular-nums;color:var(--fg-dim)}
.scroll{max-height:460px;overflow:auto;border:1px solid var(--line);border-radius:8px}
.empty{color:var(--fg-faint);font-size:12.5px;padding:14px;text-align:center}

/* ---------- codigo ---------- */
pre{margin:0;font-family:var(--mono);font-size:12px;line-height:1.55;
    white-space:pre-wrap;word-break:break-word}
.code{background:var(--bg);border:1px solid var(--line);border-radius:8px;
      padding:11px 13px;overflow:auto;max-height:420px}
.sqlcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;
         padding:12px 14px;margin-bottom:9px}
.sqlhead{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:9px}
.kw{color:var(--accent);font-weight:600}
.str{color:var(--ok)}
.copy{margin-left:auto;background:var(--panel-2);border:1px solid var(--line);
      border-radius:6px;padding:3px 9px;font-size:11.5px;cursor:pointer;
      color:var(--fg-dim)}
.copy:hover{color:var(--fg);border-color:var(--accent)}

/* ---------- log bruto ---------- */
.rawline{display:flex;gap:12px;padding:2px 8px;font-family:var(--mono);
         font-size:12px;border-bottom:1px solid var(--line)}
.rawline:hover{background:var(--panel-2)}
.rawline .ln{flex:none;width:64px;text-align:right;color:var(--fg-faint);
             font-variant-numeric:tabular-nums;user-select:none}
.rawline .tx{flex:1;white-space:pre-wrap;word-break:break-word;min-width:0}
.rawline.ctx{opacity:.5}
mark{background:var(--warn-soft);color:var(--fg);border-radius:3px;padding:0 2px}
.more{padding:10px;text-align:center;color:var(--fg-faint);font-size:12px}
"""
