# Visualizacao

## Receita por categoria

![Receita por categoria](img/top-categorias.png)

**Pergunta:** quais categorias concentram a receita observada no top 5?

**Leitura:** o grafico permite comparar diretamente categorias e receita;
os nomes devem ser lidos na ordem fornecida pelo dashboard da amostra.

**Justificativa:** barras horizontais sao adequadas porque nomes textuais podem
ser comparados sem rotacao de eixo e o comprimento representa o valor em uma
escala comum.

## Sentimento e rating

![Relacao sentimento e rating](img/sentimento-rating.png)

**Pergunta:** o sentimento calculado pelo lexicon diferencia reviews positivas,
neutras e negativas?

**Leitura:** na amostra sintética, pos, neu e neg acompanham a faixa de rating
porque o gerador associa rating 4-5, 3 e 1-2 respectivamente. Isso descreve
coerencia esperada do gerador, nao causalidade nem qualidade humana.

**Justificativa:** o diagrama explica o caminho do texto ate o confronto com
rating mais claramente que barras entre classes sem uma amostra de resultados
histograficos agregados.
