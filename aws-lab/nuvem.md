# AWS Lab, reproducao e custo

## Estado real

O codigo foi preparado, mas esta sessao nao possui credenciais do Learner Lab.
Nao registre prints simulados. Execute `sts`, apply, Glue, crawler, Athena e
destroy com a conta real e guarde apenas imagens com tokens mascarados.

## Reproducao

Na AWS Academy confirme a identidade, `us-east-1`, LabRole, S3, Glue, Athena e
limites de DPU. Gere primeiro volume pequeno:

```bash
python gerar_dados.py --modo escala --seed 42 --volume 1000 \
  --saida aws-lab/data/escala

docker build -t mercadofacil-bigdata .
docker run --rm -v "$PWD:/app" mercadofacil-bigdata pytest -q
docker run --rm -v "$PWD:/app" --entrypoint spark-submit \
  mercadofacil-bigdata /app/aws-lab/job/etl.py \
  --local-input /app/aws-lab/data/escala \
  --local-output /app/aws-lab/out-local
```

Configure AWS Details em variaveis temporarias e confirme:

```bash
aws sts get-caller-identity
cd aws-lab/infra
cp terraform.tfvars.example terraform.tfvars
# edite lab_role_arn e bucket_name
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
cd ../..
aws s3 cp aws-lab/job/etl.py s3://<bucket>/scripts/etl.py
aws s3 sync aws-lab/data/escala/ s3://<bucket>/raw/
aws s3 ls s3://<bucket>/raw/ --recursive --summarize
aws glue start-job-run --job-name mercadofacil-etl
# aguarde SUCCEEDED com o job e JobRunId retornado
aws glue start-crawler --name mercadofacil-gold
# aguarde READY e consulte no Athena
cd aws-lab/infra
terraform destroy
```

No dataset completo remova `--volume 1000` para usar 5 milhões. Grave os seis
prints exigidos em evidencias/, com numero da conta e timestamp. Destrua ao fim
de cada sessao. Um data source exige que o bucket ja exista e pode ser necessario
cria-lo no console se CreateBucket estiver permitido; nunca use credenciais no
repositorio.

## Restricao ao bucket

O recurso nativo `aws_s3_bucket` pode estar bloqueado pela SCP. A alternativa
legitima usada aqui e um bucket provisionado fora do Terraform e referenciado
por data source. CLI/local-exec executaria a mesma API CreateBucket e nao seria
um contorno da politica. Em conta pessoal autorizada, usaria
`aws_s3_bucket` com `force_destroy=true`.

## Custo e dimensionamento

Estimativa teorica em us-east-1 consultada em 2026-12-02. Premissas:
eventos, produtos, reviews e features com 1 TB cada em raw (4 TB); 30 execucoes
por mes, 5 workers G.1X por 1,5 h; silver 60% de 4 TB, gold 40 GB, retencao
de 30 dias; dez consultas Athena escaneando 100 GB cada. Preços publicos sem
impostos, transferencias ou creditos.

| Componente | Preço e conta | Mensal |
|---|---|---:|
| S3 raw | 4096 GB × $0.023/GB-mes | $94.21 |
| S3 silver | 2458 GB × $0.023/GB-mes | $56.53 |
| S3 gold | 40 GB × $0.023/GB-mes | $0.92 |
| Glue | 5 DPU × 1.5 h × 30 × $0.44/DPU-h | $99.00 |
| Athena | 1 TB × $5/TB | $5.00 |
| Data Catalog | abaixo de 1 milhao de objetos/mes | $0.00 |
| CloudWatch | 1 GB × $0.50/GB | $0.50 |
| requisicoes S3 | estimativa pequena | $0.10 |
| **Total** | | **$256.26** |

Fontes publicas:
[S3](https://aws.amazon.com/s3/pricing/),
[Glue](https://aws.amazon.com/glue/pricing/),
[Athena](https://aws.amazon.com/athena/pricing/),
[CloudWatch](https://aws.amazon.com/cloudwatch/pricing/).

Glue domina 39% e armazenamento 59% neste cenarios. A partir de medicao real,
reduziria DPU em execucoes sem spill, retencao e particoes desnecessarias,
consolidaria arquivos pequenos e usaria Parquet com predicado em event_type.

## Organizacao fisica

Compare `revenue_by_category` Parquet sem particao com uma copia particionada
por event_type; execute a consulta de compras duas vezes no Athena, com o mesmo
limite/resultado e filtros, registrando Data scanned e Execution time.
Nao invente valores nesta sessao. A versao particionada pode evitar arquivos
de outros tipos, mas muitas particoes podem criar arquivos pequenos e piorar
overhead.

## IAM menor privilegio

Uma role de producao equivalente teria:

- `s3:ListBucket` limitado a prefixos raw/silver/gold/quarantine/scripts;
- `s3:GetObject` em raw/scripts e `s3:PutObject` em silver/gold/quarantine;
- acesso Glue Catalog apenas ao database e tabelas deste pipeline;
- `glue:GetJobRun`/`StartJobRun`/`GetJob` e crawler correspondente;
- `logs:CreateLogStream` e `logs:PutLogEvents` apenas no log do job.

Nao seria necessario `iam:*`, criacao de role/policy, acesso a outros buckets
ou controle administrativo. Em producao, `iam:PassRole` seria limitado ao ARN
da role do Glue e ao servico glue.amazonaws.com.

## Evidencias pendentes

1. aws sts get-caller-identity
2. terraform apply concluido
3. s3 ls com volume
4. Glue Job SUCCEEDED
5. consulta Athena sobre gold
6. terraform destroy concluido

Todas devem mostrar Learner Lab, us-east-1, timestamp e mascaramento.
