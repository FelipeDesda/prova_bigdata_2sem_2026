# Fundamentos de Big Data na MercadoFacil

## Evidências e características

Adoto volume, variedade e velocidade como dimensões úteis para projetar o
pipeline, mas separo medições dos dados gerados de alegações sobre tráfego
real. A amostra seed 42 tem **60 eventos**, 10 produtos, 15 reviews e 39
usuários distintos. O gerador permite até **5.000.000 eventos**; este é um
volume de teste, não uma medição de produção. `events.jsonl` da amostra ocupa
7.730 bytes (128,83 bytes/evento em média); extrapolar esse fator para 5
milhões resulta em cerca de 644 MB decimais, antes de considerar a maior
quantidade de dígitos em IDs de produto na escala.

* **Volume:** o aumento de 60 para 5 milhões representa 83.333 vezes mais
  eventos. O JSONL por si só é centenas de MB estimados; serialização e
  processamento em memória integral deixam de ser uma boa estratégia. Parquet
  e particionamento reduzem leituras desnecessárias.
* **Variedade:** a origem mistura eventos JSONL, catálogo JSON/Parquet, reviews
  JSONL, títulos texto livre e features Parquet. Isso exige parsing e
  validação próprios por fonte, além de uma camada tipada comum. Na amostra
  há três tipos de evento (`view`, `add_to_cart`, `purchase`) e cinco
  categorias fixas no gerador.
* **Velocidade (com ressalva):** timestamps consecutivos do gerador avançam
  60 segundos por evento, isto é, 1 evento por minuto na linha temporal
  sintética; não há timestamps de chegada, rajadas ou SLA de ingestão. Portanto,
  os arquivos demonstram a necessidade didática de consumo incremental, mas
  não provam uma taxa de produção. Para produção eu mediria eventos/segundo,
  atraso p95 e backlog durante picos/campanhas antes de escolher o número de
  partições e workers.

## Estratégia de escalabilidade

Manteria JSON/JSONL imutável na entrada para auditoria e reprocessamento,
validaria e converteria para Parquet tipado em S3 e faria agregações com Spark
distribuído (Glue na nuvem). Um job batch reproduzível atende ao uso analítico
dos arquivos; Structured Streaming é demonstrado localmente para o estágio
`stream`, sem assumir que existe um broker Kafka. No crescimento, particionaria
eventos por data de evento e, se consultas filtrarem consistentemente pelo
funil, avaliaria particionar também por `event_type` sem criar excesso de
partições pequenas.

Essa arquitetura troca baixa latência por simplicidade operacional e custo
previsível: jobs batch não mantêm cluster ocioso e Parquet permite leitura
colunar. Se o atraso medido ficar acima do SLA, evoluiria a ingestão para
Kafka/Kinesis e micro-batches, mantendo o mesmo contrato silver/gold. Limites:
S3 não é um sistema de arquivos POSIX, pequenos arquivos degradam Athena, e
reprocessar lotes sem idempotência pode duplicar resultados; por isso o job
sobrescreve seus prefixos derivados e os IDs são validados antes da gold.

## Privacidade e ética

`user_id` não é nome ou e-mail, mas é identificador persistente e pode ser
ligado ao histórico de navegação, carrinho e compras. Esse histórico pode
revelar interesses e hábitos. Texto de reviews pode ainda conter informação
pessoal inserida espontaneamente. No Brasil, aplicam-se os princípios e bases
legais da **LGPD (Lei 13.709/2018)**; cookies/identificadores online também
merecem avaliação à luz das regras de transparência e consentimento aplicáveis.

Medidas: minimizar campos e finalidade; documentar base legal e retenção;
restringir acesso por função e prefixo S3; criptografar em trânsito e em
repouso com chaves gerenciadas; mascarar IDs em dados de análise e evidências;
não expor reviews textuais à API; registrar acessos; atender direitos dos
titulares e excluir/anonimizar dados quando a finalidade ou retenção terminar.
O desenho não usa dados pessoais reais; a amostra é sintética, mas isso não
dispensa essas salvaguardas ao migrar para produção.

## HDFS: blocos e replicação

Pela média medida de 128,83 bytes por evento, `events.jsonl` de 5.000.000
linhas é estimado em:

```text
128,83 bytes/evento × 5.000.000 eventos = 644.150.000 bytes ≈ 644,15 MB
blocos = ceil(644.150.000 / 134.217.728) = 5 blocos de 128 MiB
espaço bruto replicado = 5 × 128 MiB × fator 3 = 1.920 MiB ≈ 1,875 GiB
```

O número real pode variar pela distribuição de dígitos e conteúdo; o cálculo
declara a média amostral usada e trata 128 MB como 128 MiB (134.217.728 bytes).
O último bloco contém apenas os bytes restantes, não 128 MiB de dados úteis.
O tamanho de bloco reduz o número de metadados para arquivos grandes e
favorece leitura sequencial; blocos maiores podem aumentar leitura excessiva
em consultas pequenas. Replicação 3 mantém três cópias em nós distintos para
tolerar falha de nós/discos, ao custo de triplicar o espaço bruto. Réplicas
não substituem backup contra exclusão lógica.
