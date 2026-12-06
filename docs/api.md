# API local de consulta

## Subir

O serviço lê os resultados na inicialização e não os altera. Gere ou copie para
um diretório os quatro arquivos requeridos e execute:

```bash
./run.sh api --input /caminho/para/saidas [--port 8000]
```

Ele escuta em `0.0.0.0`, atende clientes concorrentes com
`ThreadingHTTPServer` e permanece em primeiro plano até Ctrl+C. Dentro do
container, publique a porta ao iniciar o container. Não há dependência de rede
externa nem credenciais AWS.

## Endpoints

Todas as respostas usam JSON UTF-8. Chaves de objetos são serializadas em
ordem alfabética.

| Método e caminho | Sucesso |
|---|---|
| `GET /health` | `200 {"status":"ok"}` |
| `GET /receita-por-categoria` | Lista ordenada por categoria com `category` e `revenue` texto de duas casas |
| `GET /receita-por-categoria/{categoria}` | Objeto de categoria; `404` se ausente |
| `GET /top-categorias` | Conteúdo do dashboard ordenado por `rank`; `rank` inteiro, dinheiro e percentual como texto de duas casas |
| `GET /resumo` | Objeto de `pipeline_summary.json` |

As fontes são `revenue_by_category.csv`, `dashboard_dataset.csv` e
`pipeline_summary.json` no diretório de entrada. Exemplo:

```console
$ curl -s http://localhost:8000/receita-por-categoria/casa
{"category": "casa", "revenue": "12.50"}
$ curl -s http://localhost:8000/health
{"status": "ok"}
```

Caminho inexistente retorna `404 {"erro":"Caminho não encontrado"}`; categoria
inexistente retorna `404 {"erro":"Categoria não encontrada"}`. Método não
permitido retorna `405 {"erro":"Método não permitido"}`. Se algum dos arquivos
de entrada estiver ausente ou inválido, o processo falha no startup em vez de
servir dados parciais.
