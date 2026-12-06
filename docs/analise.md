# Análise dos resultados e limitações

## Resultados

A amostra seed 42 tem 60 eventos: 40 `view`, 14 `add_to_cart` e 6 `purchase`
(conversão observada de 10% dos eventos). Há 10 produtos, 15 reviews e 39
usuários distintos; os dados são sintéticos. Esses números são verificáveis
diretamente nos arquivos fornecidos. O pipeline grava resultados detalhados
em `pipeline_summary.json`; a validação do container atualiza esta análise com
receita por categoria, ranking, acurácia e contagem de sentimento derivados
dos arquivos, sem extrapolar a amostra para produção.

O padrão de timestamps do gerador é artificial: cada evento avança um minuto,
portanto 5 milhões de eventos não significam uma taxa realista de chegada.
Volume de dados de escala é um teste de processamento, não uma projeção de
usuários/receita.

## Avaliação do modelo

`DecisionTreeClassifier(random_state=42)` é avaliado no split especificado e
com `price`, `price_ratio` e `user_bucket`. A linha de base adequada é um
classificador que sempre prediz a classe majoritária do treino, com acurácia
igual à proporção dessa classe no conjunto de teste. Como `converteu` é
derivado do `event_type` e apenas cerca de 10% dos eventos de amostra são
compras, uma alta acurácia pode simplesmente refletir a classe negativa;
reportaria também precisão/recall/F1 de compras, matriz de confusão e PR-AUC
antes de usar o modelo em decisões.

`event_type_idx` não pode ser feature: é uma codificação direta do tipo do
evento e `converteu` é 1 exatamente para `purchase`. Logo a feature revela o
rótulo (vazamento de alvo), produzindo desempenho artificial e não disponível
antes da decisão de compra.

## Sentimento e rating

O estágio NLP usa um léxico fechado sobre texto sintético. Compare as classes
`pos`/`neu`/`neg` com `rating` por review: o gerador associa avaliações
positivas a 4–5, negativas a 1–2 e neutras a 3, então espera-se forte
associação na amostra por construção. Essa associação não prova que o léxico
generalize para texto real.

Limitações: não trata negação composta, ironia, erros ortográficos,
intensificadores, contexto de domínio nem sarcasmo; a normalização é apenas
minúsculas e divisão por espaços; uma palavra positiva dentro de frase
negativa pode inverter o rótulo. Melhorias: normalização linguística
portuguesa, validação manual de uma amostra anotada, avaliação por classe,
tratamento de negação e modelo contextual português, com revisão de vieses e
privacidade antes de uso.
