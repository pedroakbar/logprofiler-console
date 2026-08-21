"""Parser de console.log / errorlog do AppServer Protheus.

Transforma o log num modelo estruturado: blocos de erro (com callstack,
ambiente, variaveis por frame e dumps de alias), SQL, eventos e threads.

Compativel com Python 3.9 (o /usr/bin/python3 do macOS).
"""

import os
import re
from collections import Counter, OrderedDict

# 2026-08-20T14:26:37.277000-03:00 3120|resto da linha
MARKER_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[+-]\d{2}:\d{2})?)\s+(\d+)\|(.*)$"
)

THREAD_ERROR_RE = re.compile(
    r"^THREAD ERROR\s*\(\[(\d+)\]\s*,\s*(.*?)\s*,\s*([^,()]*)\)\s+"
    r"(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2}:\d{2})"
)

# mensagem on FUNC(FONTE) dd/mm/aaaa hh:mm:ss line : 123
ERR_MSG_RE = re.compile(
    r"^(?P<msg>.*?)\s+on\s+(?P<func>[^()]+)\((?P<source>[^()]+)\)\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2})\s+line\s*:\s*(?P<line>\d+)"
)

CALLED_FROM_RE = re.compile(
    r"^Called from\s+(?P<func>.+?)\((?P<source>[^()]+)\)\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2})\s+line\s*:\s*(?P<line>\d+)"
)
# algumas entradas nao trazem fonte: "Called from ::MSDIALOG:ACTIVATE"
CALLED_FROM_BARE_RE = re.compile(r"^Called from\s+(?P<func>.+?)\s*$")

STACK_RE = re.compile(
    r"^STACK\s+(?P<func>.+?)\((?P<source>[^()]+)\)\s*(?P<date>[\d/]+\s+[\d:]+)?\s*$"
)

TOTVS_KV_RE = re.compile(r"^\[TOTVS\s+(?P<key>[^:\]]+):\s*(?P<value>.*?)\]\s*$")

VAR_RE = re.compile(
    r"^\s*(?P<kind>Field|Public|Private|Static|Local CodeBlock|Param CodeBlock|Local|Param)"
    r"\s+(?P<idx>\d+):\s*(?P<name>[^(]+?)\((?P<type>[^)]*)\)\s*:\s?(?P<value>.*)$"
)

# SM0010; Rdd:TOPCONN; Alias:SM0; Filter :; Recno:1; Total Recs:16; Order:1
ALIAS_RE = re.compile(
    r"^\s{1,3}(?P<table>[^;\s][^;]*?);\s*Rdd:(?P<rdd>[^;]*);\s*Alias:(?P<alias>[^;]*);"
    r"\s*Filter\s*:(?P<filter>[^;]*);\s*Recno:(?P<recno>[^;]*);"
    r"\s*Total Recs:(?P<total>[^;]*);\s*Order:(?P<order>.*?)\s*$"
)
INDEX_RE = re.compile(r"^\s*Index\s*\((?P<n>\d+)\)\s*:(?P<value>.*)$")

GETLASTQUERY_RE = re.compile(r"GetLastQuery\[\d+\]\s*->\s*\w+\s*\(\s*\d+\)\s*\[(?P<sql>.*)\]\s*$")

SQL_START_RE = re.compile(r"^\s*%?\(?\s*(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM|WITH)\b", re.I)
SQL_ANY_RE = re.compile(r"\bSELECT\b.{0,4000}?\bFROM\b", re.I | re.S)

LEVEL_RE = re.compile(r"\[(INFO|WARN|ERROR|DEBUG|FATAL)\s*\]", re.I)
VDRPORT_RE = re.compile(r"^\[VDRPORT\].*\berror=(?P<code>\d+)\s+msg=\[(?P<msg>.*?)\]")

BUILD_RE = re.compile(r"^\[TOTVS build:\s*(?P<build>[^\]]+)\]")
APPSERVER_RE = re.compile(r"^Application Server:\s*(?P<version>\S+)")


def read_lines(path):
    """Le o arquivo tolerando ISO-8859-1, UTF-8 e CRLF."""
    with open(path, "rb") as fh:
        raw = fh.read()
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("latin-1", errors="replace")
    return [ln.rstrip("\r\n").rstrip() for ln in text.split("\n")]


def _norm_signature(message):
    """Assinatura estavel da mensagem, para agrupar erros iguais."""
    sig = re.sub(r"\d+", "N", message or "")
    sig = re.sub(r"\s+", " ", sig).strip()
    return sig[:180]


def _clean_sql(sql):
    sql = re.sub(r"\s+", " ", (sql or "").strip())
    sql = sql.strip("%")
    return sql.strip()


class ErrorBlock(object):
    def __init__(self, line_no, thread_id, thread_name, session, date, time):
        self.line_no = line_no
        self.thread_id = thread_id
        self.thread_name = thread_name
        self.session = session
        self.date = date
        self.time = time
        self.message = ""
        self.func = ""
        self.source = ""
        self.source_line = ""
        self.build = ""
        self.details = []
        self.callstack = []
        self.environment = OrderedDict()
        self.publics = []
        self.frames = []
        self.aliases = []
        self.raw = []

    @property
    def key(self):
        return (self.thread_id, self.date, self.time, _norm_signature(self.message))

    def var_count(self):
        n = len(self.publics)
        for frame in self.frames:
            n += len(frame["vars"])
        return n

    def richness(self):
        return (len(self.aliases), len(self.frames), self.var_count(), len(self.raw))

    def to_dict(self):
        return {
            "line": self.line_no,
            "threadId": self.thread_id,
            "threadName": self.thread_name,
            "session": self.session,
            "date": self.date,
            "time": self.time,
            "message": self.message,
            "signature": _norm_signature(self.message),
            "func": self.func,
            "source": self.source,
            "sourceLine": self.source_line,
            "build": self.build,
            "details": self.details,
            "callstack": self.callstack,
            "environment": list(self.environment.items()),
            "publics": self.publics,
            "frames": self.frames,
            "aliases": self.aliases,
            "raw": "\n".join(self.raw),
            "varCount": self.var_count(),
        }


def parse(path):
    lines = read_lines(path)
    total = len(lines)

    errors = []
    sql_items = []
    events = []
    appserver = ""
    first_ts = None
    last_ts = None

    cur_ts = ""
    cur_thread = ""

    i = 0
    while i < total:
        raw_line = lines[i]
        marker = MARKER_RE.match(raw_line)
        if marker:
            cur_ts = marker.group(1)
            cur_thread = marker.group(2)
            if first_ts is None:
                first_ts = cur_ts
            last_ts = cur_ts
            content = marker.group(3)
        else:
            content = raw_line

        if not appserver:
            m = APPSERVER_RE.match(content.strip())
            if m:
                appserver = m.group("version")

        if content.startswith("THREAD ERROR"):
            block, i = _parse_error_block(lines, i, content, cur_ts)
            if block is not None:
                errors.append(block)
                continue

        _collect_sql_from_line(content, cur_ts, cur_thread, i + 1, sql_items)
        _collect_event(content, cur_ts, cur_thread, i + 1, events)
        i += 1

    errors = _dedupe(errors)
    for block in errors:
        _collect_sql_from_block(block, sql_items)

    sql_items = _dedupe_sql(sql_items)

    return {
        "meta": {
            "file": os.path.basename(path),
            "path": os.path.abspath(path),
            "bytes": os.path.getsize(path),
            "lines": total,
            "appserver": appserver,
            "firstTimestamp": first_ts or "",
            "lastTimestamp": last_ts or "",
        },
        "errors": [b.to_dict() for b in errors],
        "sql": sql_items,
        "events": events,
        "groups": _build_groups(errors, events),
        "lines": lines,
    }


def _parse_error_block(lines, start, header_content, context_ts):
    m = THREAD_ERROR_RE.match(header_content)
    if not m:
        return None, start
    block = ErrorBlock(
        line_no=start + 1,
        thread_id=m.group(1),
        thread_name=m.group(2),
        session=m.group(3),
        date=m.group(4),
        time=m.group(5),
    )
    block.raw.append(header_content)

    i = start + 1
    frame = None
    alias = None
    section = None
    head_done = False

    while i < len(lines):
        line = lines[i]
        # um novo marcador de timestamp ou um novo THREAD ERROR encerram o bloco
        if MARKER_RE.match(line):
            break
        if line.startswith("THREAD ERROR"):
            break

        block.raw.append(line)
        stripped = line.strip()

        if not block.message and stripped and not stripped.startswith("["):
            em = ERR_MSG_RE.match(stripped)
            if em:
                block.message = em.group("msg").strip().lstrip(":").strip()
                block.func = em.group("func").strip()
                block.source = em.group("source").strip()
                block.source_line = em.group("line")
            else:
                block.message = stripped.lstrip(":").strip()
            i += 1
            continue

        bm = BUILD_RE.match(stripped)
        if bm:
            block.build = bm.group("build")
            head_done = True
            i += 1
            continue

        cf = CALLED_FROM_RE.match(stripped)
        if cf:
            head_done = True
            block.callstack.append({
                "func": cf.group("func").strip(),
                "source": cf.group("source").strip(),
                "date": cf.group("date"),
                "line": cf.group("line"),
            })
            i += 1
            continue

        cfb = CALLED_FROM_BARE_RE.match(stripped)
        if cfb:
            head_done = True
            block.callstack.append({
                "func": cfb.group("func").strip(),
                "source": "", "date": "", "line": "",
            })
            i += 1
            continue

        # erros de DBAccess espalham o detalhe (e o SQL que falhou) por varias
        # linhas entre a mensagem e o [TOTVS build:]
        if not head_done and block.message and stripped and not stripped.startswith("["):
            if not (STACK_RE.match(stripped) or VAR_RE.match(line)
                    or ALIAS_RE.match(line) or stripped in ("Publicas", "Publics")):
                block.details.append(stripped)
                i += 1
                continue

        kv = TOTVS_KV_RE.match(stripped)
        if kv:
            block.environment[kv.group("key").strip()] = kv.group("value").strip()
            i += 1
            continue

        if stripped in ("Publicas", "Publics", "Publicas:"):
            section = "publics"
            i += 1
            continue

        sm = STACK_RE.match(stripped)
        if sm:
            frame = {
                "func": sm.group("func").strip(),
                "source": sm.group("source").strip(),
                "date": (sm.group("date") or "").strip(),
                "vars": [],
            }
            block.frames.append(frame)
            section = "frame"
            alias = None
            i += 1
            continue

        am = ALIAS_RE.match(line)
        if am:
            alias = {
                "table": am.group("table").strip(),
                "rdd": am.group("rdd").strip(),
                "alias": am.group("alias").strip(),
                "filter": am.group("filter").strip(),
                "recno": am.group("recno").strip(),
                "total": am.group("total").strip(),
                "order": am.group("order").strip(),
                "indexes": [],
                "fields": [],
            }
            block.aliases.append(alias)
            section = "alias"
            i += 1
            continue

        if alias is not None:
            im = INDEX_RE.match(line)
            if im:
                alias["indexes"].append(im.group("value").strip())
                i += 1
                continue

        vm = VAR_RE.match(line)
        if vm:
            entry = {
                "kind": vm.group("kind"),
                "idx": int(vm.group("idx")),
                "name": vm.group("name").strip(),
                "type": vm.group("type").strip(),
                "value": vm.group("value").strip(),
            }
            if entry["kind"] == "Field" and alias is not None:
                alias["fields"].append(entry)
            elif section == "frame" and frame is not None:
                frame["vars"].append(entry)
            else:
                block.publics.append(entry)
            i += 1
            continue

        i += 1

    return block, i


def _dedupe(errors):
    """O Protheus grava o mesmo erro duas vezes e divide o conteudo entre as
    duas copias: uma traz Publicas e os frames STACK, a outra os dumps de
    alias. Aqui as duas sao fundidas num bloco so."""
    merged = OrderedDict()
    for block in errors:
        key = block.key
        current = merged.get(key)
        if current is None:
            merged[key] = block
            continue
        _merge_into(current, block)
    return list(merged.values())


def _merge_into(target, other):
    for attr in ("message", "func", "source", "source_line", "build",
                 "thread_name", "session"):
        if not getattr(target, attr) and getattr(other, attr):
            setattr(target, attr, getattr(other, attr))
    for attr in ("details", "callstack", "publics", "frames", "aliases"):
        if len(getattr(other, attr)) > len(getattr(target, attr)):
            setattr(target, attr, getattr(other, attr))
    for key, value in other.environment.items():
        target.environment.setdefault(key, value)
    if len(other.raw) > len(target.raw):
        target.raw = other.raw


def _collect_sql_from_line(content, ts, thread, line_no, out):
    m = GETLASTQUERY_RE.search(content)
    if m:
        out.append({
            "sql": _clean_sql(m.group("sql")),
            "origin": "GetLastQuery",
            "line": line_no,
            "timestamp": ts,
            "thread": thread,
            "context": "",
        })
        return
    stripped = content.strip()
    if SQL_START_RE.match(stripped) and SQL_ANY_RE.search(stripped):
        out.append({
            "sql": _clean_sql(stripped),
            "origin": "linha do log",
            "line": line_no,
            "timestamp": ts,
            "thread": thread,
            "context": "",
        })


def _collect_sql_from_block(block, out):
    """SQL escondido dentro de variaveis (cQuery, cWhere, ...)."""
    def scan(entries, context):
        for entry in entries:
            value = entry.get("value") or ""
            if len(value) < 20:
                continue
            if not SQL_ANY_RE.search(value):
                continue
            out.append({
                "sql": _clean_sql(value),
                "origin": "%s %s" % (entry["kind"], entry["name"]),
                "line": block.line_no,
                "timestamp": "%s %s" % (block.date, block.time),
                "thread": block.thread_id,
                "context": context,
            })

    for detail in block.details:
        if SQL_START_RE.match(detail) and SQL_ANY_RE.search(detail):
            out.append({
                "sql": _clean_sql(detail),
                "origin": "detalhe do erro",
                "line": block.line_no,
                "timestamp": "%s %s" % (block.date, block.time),
                "thread": block.thread_id,
                "context": block.func,
            })

    scan(block.publics, "Publicas")
    for frame in block.frames:
        scan(frame["vars"], frame["func"])
    if block.message and SQL_ANY_RE.search(block.message):
        out.append({
            "sql": _clean_sql(block.message),
            "origin": "mensagem do erro",
            "line": block.line_no,
            "timestamp": "%s %s" % (block.date, block.time),
            "thread": block.thread_id,
            "context": block.func,
        })


def _dedupe_sql(items):
    seen = OrderedDict()
    for item in items:
        key = item["sql"]
        if not key or len(key) < 15:
            continue
        if key in seen:
            seen[key]["count"] += 1
            continue
        item["count"] = 1
        seen[key] = item
    return list(seen.values())


def _collect_event(content, ts, thread, line_no, out):
    stripped = content.strip()
    if not stripped:
        return
    level = None
    lm = LEVEL_RE.search(stripped)
    if lm:
        level = lm.group(1).upper()
    elif VDRPORT_RE.match(stripped):
        level = "ERROR"
    if level is None:
        return
    out.append({
        "level": level,
        "text": stripped[:600],
        "line": line_no,
        "timestamp": ts,
        "thread": thread,
    })


def _build_groups(errors, events):
    by_message = Counter()
    by_source = Counter()
    by_thread = Counter()
    for block in errors:
        by_message[_norm_signature(block.message)] += 1
        by_source[block.source or "(sem fonte)"] += 1
        by_thread[block.thread_name or block.thread_id] += 1
    by_level = Counter(e["level"] for e in events)
    return {
        "byMessage": by_message.most_common(),
        "bySource": by_source.most_common(),
        "byThread": by_thread.most_common(),
        "byLevel": by_level.most_common(),
    }
