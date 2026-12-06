# Decisoes tecnicas

Os dados citados sao da amostra seed 42: 60 eventos, 10 produtos, 15 reviews,
39 usuarios distintos e events.jsonl com 7.730 bytes.

## Ambiente
- **Problema:** garantir Python 3.10, JDK 17 e bibliotecas pinadas sem rede durante a correcao.
- **Escolha:** `python:3.10-bookworm-slim` com JRE 17 e requirements fixadas.
- **Alternativas:** imagem pronta do Spark, que seria maior e poderia combinar versoes fora do contrato.
- **Por que:** isola o ambiente da maquina e Spark 3.5.1/PySpark exige uma JVM.
- **Limitacoes:** o build inicial baixa pacotes; nao inclui ferramentas AWS.
- **Outro contexto:** uma imagem corporativa assinada seria preferivel em CI.

## wordcount
- **Problema:** contar tokens em titles.txt com split() e ordenar deterministica- mente.
- **Escolha:** leitura distribuivel em etapa map e contagem agregada.
- **Alternativas:** MapReduce Hadoop em um cluster persistente.
- **Por que:** a amostra tem apenas 30 palavras de titulo e esta interface exige resultado local; o counter preserva maiusculas e split().
- **Limitacoes:** no estado atual o hashmap cabe em memoria e nao escala pela rede.
- **Outro contexto:** com HDFS real eu usaria mapper/reducer independentes em blocos.

## stream
- **Problema:** consumir todos os eventos como fluxo acumulado.
- **Escolha:** Spark Structured Streaming sobre arquivo temporario, readStream, foreachBatch e availableNow.
- **Alternativas:** Kafka/Kinesis ou leitura batch com for.
- **Por que:** demonstra o paradigma solicitado sem broker externo e acumula a quantidade ao finalizar cada microbatch.
- **Limitacoes:** o arquivo finito nao prova offsets, recuperacao ou picos reais.
- **Outro contexto:** com chegada continua eu usaria Kafka e checkpoint em armazenamento duravel.

## NoSQL
- **Problema:** contar produtos por categoria.
- **Escolha:** documentos JSON normalizados e mapa de particao por categoria.
- **Alternativas:** SQL relacional.
- **Por que:** o catalogo tem cinco campos por produto e o parser/printer podem ser testados em round-trip.
- **Limitacoes:** o mapa atual nao representa persistencia ou replicacao NoSQL.
- **Outro contexto:** em consulta distribuida usaria DynamoDB por chave e indice secundario.

## RDD
- **Problema:** somar price de purchases por usuario.
- **Escolha:** Spark RDD textFile/map/filter/map/reduceByKey/collect.
- **Alternativas:** DataFrame ou SQL.
- **Por que:** atende explicitamente o requisito de API de mais baixo nivel.
- **Limitacoes:** collect concentra a lista de usuarios no driver; no gerador sao no maximo 50 usuarios.
- **Outro contexto:** para muitos usuarios eu gravaria por chave sem collect.

## SQL
- **Problema:** calcular receita por categoria com join evento-produto.
- **Escolha:** Spark DataFrame, views temporarias e SQL.
- **Alternativas:** API DataFrame ou Python puro.
- **Por que:** expressa filtro, join e agregacao de forma declarativa e compativel com Parquet.
- **Limitacoes:** shuffle pode crescer em escala.
- **Outro contexto:** broadcast join seria valido se dim_produto coubesse em memoria.

## ML
- **Problema:** prever converteu com split reproduzivel.
- **Escolha:** pandas/Parquet, train_test_split especifico e DecisionTreeClassifier especifico.
- **Alternativas:** baseline majoritaria e regressao logistica.
- **Por que:** segue exatamente a configuracao da prova.
- **Limitacoes:** amostra pequena e desbalanceada; precisa baseline e metricas por classe.
- **Outro contexto:** validacao temporal seria melhor para eventos futuros.

## NLP
- **Problema:** contar tokens e classificar pelo lexico.
- **Escolha:** split(), minusculas e conjuntos positivos/negativos.
- **Alternativas:** modelo contextual ou multinomial.
- **Por que:** determinismo e vocabulario fechado do enunciado.
- **Limitacoes:** nao entende negacao composta ou sarcasmo.
- **Outro contexto:** com corpus real eu faria validacao rotulada por humanos.

## DW
- **Problema:** selecionar cinco categorias de maior receita.
- **Escolha:** ordenacao por receita decrescente e categoria, rank sequencial.
- **Alternativas:** RANK SQL compartilhado para empates.
- **Por que:** o contrato exige ranks 1...n e desempate lexicografico.
- **Limitacoes:** oculta categorias fora do top 5.
- **Outro contexto:** uma categoria Outros poderia preservar a participacao total.

## visualizacao
- **Problema:** comunicar receita e sentimento em graficos legiveis.
- **Escolha:** barras horizontais/verticais geradas a partir dos resultados.
- **Alternativas:** pizza ou grafico de area.
- **Por que:** barras comparam mais confiavelmente valores proximos.
- **Limitacoes:** top 5 nao representa a cauda.
- **Outro contexto:** serie temporal seria preferivel se houvesse dimensao historica.

## pipeline integrado
- **Problema:** garantir coerencia entre estagios isolados e a entrega final.
- **Escolha:** chamar as funcoes dos estagios em um diretorio temporario e montar o resumo exigido.
- **Alternativas:** reimplementacao monolitica em Spark.
- **Por que:** reutiliza contratos e evita divergencia.
- **Limitacoes:** inicia sessoes separadas e rele entradas.
- **Outro contexto:** em escala eu compartilharia uma sessao Spark e cachearia dados derivados.

## api
- **Problema:** atender consultas concorrentes sem escrita.
- **Escolha:** ThreadingHTTPServer da biblioteca padrao.
- **Alternativas:** FastAPI/uvicorn.
- **Por que:** atende o perfil HTTP curto, concorrente e nao depende de pacote adicional.
- **Limitacoes:** nao oferece TLS, autenticacao ou produtor de metricas.
- **Outro contexto:** producao exigiria gateway, TLS, auth e um servidor ASGI.

## Nuvem AWS

### Bucket diante da SCP
- **Problema:** provisionar armazenamento sem recurso bloqueado pela SCP.
- **Escolha:** bucket criados previamente no ambiente do Lab; Terraform usa data source.
- **Alternativas consideradas:** aws_s3_bucket, aws_s3_bucketv2 ou CLI/local-exec.
- **Por que:** aws_s3_bucket/cli tentariam CreateBucket e poderiam ser bloqueados; data source nao cria nem remove recursos externos.
- **Limitacoes:** a entrega real depende do nome preexistente e permissao de modificar public access block.
- **Outro contexto:** em conta autorizada eu usaria aws_s3_bucket gerenciado com force_destroy.

### Camadas
- **Problema:** separar dados brutos, validados e analiticos.
- **Escolha:** raw imutavel, silver Parquet tipado, quarantine com motivo e gold com tabelas de negocio.
- **Alternativas:** ETL in-place.
- **Por que:** permite reprocessamento e auditoria sem corrigir silenciosamente.
- **Limitacoes:** cria copias e exige limpeza de prefixos antigos.
- **Outro contexto:** governanca seria reforcada com metadados de contrato e retencao por camada.

### Regras da silver
- **Problema:** impedir dados invalidos ou duplicados em gold.
- **Escolha:** tipos explicitos, dominios, preco positivo e deduplicacao global por event_id.
- **Alternativas:** corrigir nulos ou manter duplicatas.
- **Por que:** os dados gerados tem event_type fechado e um ID primario; silenciar problemas ocultaria qualidade.
- **Limitacoes:** reprovacao global exige shuffle.
- **Outro contexto:** Dead-letter/metrics seriam enviados a um sistema operacional.

### Tabelas gold
- **Problema:** fornecer indicadores uteis.
- **Escolha:** revenue_by_category e event_counts.
- **Alternativas:** uma tabela wide.
- **Por que:** uma responde receita comercial e outra monitora funil; ambas sao derivadas da silver.
- **Limitacoes:** nao inclui produto individual nem serie temporal.
- **Outro contexto:** alem disso eu adicionaria receita diaria e conversao por cohort.

### Workers
- **Problema:** processar 5 milhoes sem atraso excessivo.
- **Escolha:** 5 workers G.1X, configuravel no Terraform.
- **Alternativas:** 2 G.1X ou 2 G.2X.
- **Por que:** distribui leitura e o shuffle de IDs; valida-se custo/tempo no Lab.
- **Limitacoes:** nao existe medicao real nesta sessao.
- **Outro contexto:** mudaria workers por spill, duracao e limite de DPU.

### Organizacao fisica
- **Problema:** reduzir scan no Athena.
- **Escolha:** Parquet silver/gold; comparacao entre tabela sem particao e particionada por event_type.
- **Alternativas:** CSV, JSON ou parquet particionado por data.
- **Por que:** event_type filtra no dominio de compras e a coluna tambem responde o funil.
- **Limitacoes:** excessivas particoes podem gerar arquivos pequenos.
- **Outro contexto:** adotar particao por mes quando consultas temporalmente filtradas dominarem.
