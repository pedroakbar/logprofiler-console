# LogProfiler Console

Analisador de `console.log` e `errorlog` do AppServer Protheus. Você arrasta o
log sobre o app e ele abre no navegador um relatório HTML com os erros
destrinchados: callstack, variáveis do momento, SQL, dumps de alias e ambiente
— tudo com busca instantânea.

Feito para logs grandes: 70 mil linhas abrem em menos de um segundo.

## Instalar

```bash
git clone https://github.com/pedroakbar/logprofiler-console.git
cd logprofiler-console
./build.sh
```

Instala o `LogProfiler Console.app` em `/Applications`. Não precisa de nada
além do que já vem no macOS — o analisador roda no `/usr/bin/python3`.

## Usar

**Arraste um `console.log` sobre o ícone do app.** O relatório é gerado ao lado
do log (`<nome>-relatorio.html`) e abre sozinho no navegador.

Também funciona por **Abrir com** no Finder, ou abrindo o app direto, que aí
pergunta qual arquivo você quer.

### Pelo terminal

```bash
python3 -m logprofiler_console caminho/do/console.log --open
python3 -m logprofiler_console console.log -o /tmp/rel.html --no-raw
```

## O que o relatório mostra

**Erros** — um cartão por erro, agrupados na lateral por mensagem, fonte e
thread. Erros repetidos que o Protheus grava em duplicata são fundidos num só.
Dentro de cada erro:

| Aba | Conteúdo |
|---|---|
| Detalhe | erros de DBAccess, com a query que falhou |
| Callstack | os `Called from`, com fonte e linha |
| Variáveis | públicas, parâmetros e locais de cada frame, com filtro próprio |
| SQL | as queries daquele erro |
| Aliases | tabelas abertas, com recno, índices e o conteúdo dos campos |
| Ambiente | as chaves `[TOTVS ...]` |
| Bruto | o trecho original do log |

**SQL** — todas as queries do arquivo, formatadas e com botão de copiar. São
extraídas de três lugares: linhas `GetLastQuery`, variáveis que contêm query
(`cQuery`, `cWhere`, ...) e o detalhe do erro do DBAccess.

**Eventos** — as linhas `[INFO]`, `[WARN]`, `[ERROR]` e `[VDRPORT]`, filtráveis
por nível.

**Log bruto** — busca em todas as linhas do arquivo, com contexto.

### Busca

O campo do topo procura em tudo ao mesmo tempo: mensagem, nome e valor de
variável, SQL, alias, campo e log bruto. Ao filtrar por `cQuery`, por exemplo,
ficam só os erros que têm essa variável — e dentro de cada um, só as linhas que
casam.

`⌘F` foca a busca, `Esc` limpa.

## Formatos aceitos

- `console.log` do AppServer (com o prefixo de timestamp e thread)
- `errorlog` avulso
- Erros de DBAccess (mensagem em várias linhas)
- ISO-8859-1, UTF-8, CRLF ou LF — detectado automaticamente

## Privacidade

O relatório é gerado **na sua máquina** e leva junto o conteúdo do log —
inclusive dados de produção como razão social, CNPJ e endereços que aparecem
nos dumps de alias. Trate o HTML com o mesmo cuidado que trataria o log.
Nada é enviado para lugar nenhum.

## Desinstalar

```bash
rm -rf "/Applications/LogProfiler Console.app"
```

## Aviso

Projeto independente, sem vínculo com a TOTVS. Protheus e TOTVS são marcas da
TOTVS S.A.
