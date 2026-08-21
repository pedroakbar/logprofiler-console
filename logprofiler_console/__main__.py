"""CLI: analisa um console.log e gera o relatorio HTML."""

import argparse
import os
import sys
import webbrowser

from . import parser as logparser
from . import report


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="logprofiler-console",
        description="Analisa console.log/errorlog do AppServer Protheus e gera "
                    "um relatorio HTML autocontido.")
    ap.add_argument("log", help="caminho do console.log ou errorlog")
    ap.add_argument("-o", "--output", help="arquivo HTML de saida")
    ap.add_argument("--open", action="store_true", help="abre o relatorio no navegador")
    ap.add_argument("--no-raw", action="store_true",
                    help="nao embute o log bruto (relatorio menor)")
    ap.add_argument("--quiet", action="store_true", help="nao imprime o resumo")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.log):
        ap.error("arquivo nao encontrado: %s" % args.log)

    model = logparser.parse(args.log)

    out = args.output
    if not out:
        base = os.path.splitext(os.path.basename(args.log))[0]
        out = os.path.join(os.path.dirname(os.path.abspath(args.log)),
                           base + "-relatorio.html")

    path = report.write(model, out, include_raw=not args.no_raw)

    if not args.quiet:
        meta = model["meta"]
        print("arquivo ...: %s" % meta["file"])
        print("linhas ....: %s" % "{:,}".format(meta["lines"]).replace(",", "."))
        print("erros .....: %d" % len(model["errors"]))
        print("SQL .......: %d" % len(model["sql"]))
        print("eventos ...: %d" % len(model["events"]))
        print("relatorio .: %s" % path)

    if args.open:
        webbrowser.open("file://" + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
