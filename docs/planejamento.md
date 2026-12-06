# Planejamento do projeto

## Problema de negócio

MercadoFacil precisa transformar eventos de navegação, carrinho e compra em
indicadores confiáveis de receita e comportamento do catálogo, mantendo uma
trilha auditável desde a origem até a API analítica.

## Objetivos mensuráveis

1. Processar todos os 60 eventos da amostra sem perda, e validar o fluxo de
   escala de 5 milhões de eventos.
2. Produzir receita por categoria apenas para eventos `purchase`, em CSV com
   duas casas decimais e ordenação determinística.
3. Garantir que eventos inválidos/duplicados não cheguem às tabelas gold e
   sejam rastreáveis na quarentena.
4. Fazer `/health` responder em até 30 segundos, e atender rotas de consulta
   sem escrever nos dados.
5. Reproduzir localmente com o mesmo container e sem credenciais/cloud.

## Dados e fontes

O gerador determinístico do repositório fornece eventos JSONL/Parquet, catálogo
JSON/Parquet, reviews e títulos. A amostra seed 42 contém 60 eventos, 10
produtos e 15 reviews. A escala padrão contém 5 milhões de eventos. São dados
sintéticos e não representam tráfego ou pessoas reais.

## Ferramentas de Big Data

* **Python 3.10** para parsing, contratos determinísticos de arquivos e API.
* **Spark RDD** para somar receita por usuário com transformações distribuídas
  explícitas; **Spark SQL/DataFrames** para join e receita por categoria;
  **Structured Streaming** para consumir o JSONL como fluxo finito.
* **scikit-learn** para a árvore de decisão controlada pelo enunciado.
* **S3 + Glue 4.0** como data lake/catalogação e processamento no Learner Lab;
  **Athena** para consultas serverless sobre Parquet.
* **Terraform 5.31 provider AWS** para reproduzir a infraestrutura permitida.

## Arquitetura

![Arquitetura local e AWS](img/arquitetura.png)

Fonte editável: [arquitetura.dot](img/arquitetura.dot).

Localmente, `gerar_dados.py` produz a origem; `run.sh` executa estágios
independentes ou o pipeline, e as saídas são consumidas pela API HTTP. No
Learner Lab, os mesmos arquivos entram em `raw/`; Glue lê e valida, escreve
Parquet silver e gold, e o crawler registra gold no Data Catalog para consultas
Athena. Quarentena separa rejeições sem corrigir silenciosamente a origem. O
container local inclui Python, Spark e Java e não depende da AWS.

## Riscos

IDs de usuário ligados a eventos podem permitir perfilamento; reviews podem
conter dados pessoais. Aplicar LGPD, mínimo privilégio, criptografia,
mascaramento em evidências e retenção limitada. Tecnicamente, risco de
duplicação entre partições, preço inválido, muitos arquivos pequenos e custos
de Glue/Athena. Um `event_id` duplicado é enviado à quarentena e consultas
devem filtrar `event_type='purchase'` para receita.

## Cronograma e evolução

1. Definição de contratos e ambiente reprodutível.
2. Estágios isolados e testes de ordenação/serialização.
3. Pipeline integrado, API e análise visual.
4. Job silver/gold local e infraestrutura Terraform.
5. Execução Learner Lab, consulta Athena, evidências e revisão.

Para evidenciar evolução no histórico, os commits da entrega devem seguir
essas etapas em alterações pequenas (ambiente/contratos, estágios, integração,
docs, nuvem/testes), sem afirmar uma execução AWS que ainda não foi realizada
neste ambiente.

## Revisão do desenho

O desenho final inclui API local e separa silver/quarentena/gold na nuvem,
detalhes adicionados ao fechar os contratos. O modo streaming local é finito
(consome o arquivo completo) e não substitui um broker de produção. A
infraestrutura é preparada para Learner Lab, mas `apply`, execução do crawler e
evidências devem ser produzidos com a sessão/ARN da conta do aluno.
