"""Ponte entre o applet do macOS e o analisador.

Recebe o caminho do log, gera o relatorio e imprime o caminho do HTML.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from logprofiler_console import parser, report  # noqa: E402


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("uso: analyze.py <console.log>\n")
        return 2
    log = sys.argv[1]
    model = parser.parse(log)
    base = os.path.splitext(os.path.basename(log))[0] + "-relatorio.html"
    try:
        out = report.write(model, os.path.join(os.path.dirname(os.path.abspath(log)), base))
    except (OSError, IOError):
        # log em pasta somente leitura (rede, DMG): cai para Downloads
        out = report.write(model, os.path.expanduser(os.path.join("~/Downloads", base)))
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
