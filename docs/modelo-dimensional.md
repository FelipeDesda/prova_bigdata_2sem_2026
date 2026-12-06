# Modelo dimensional proposto

## Grão e dimensões

O grão de `fato_evento` é **uma linha por evento recebido**, inclusive
visualizações e adições ao carrinho. `event_id` é a chave de negócio
degenerada e precisa ser único na silver. O grão permite contar o funil sem
perder eventos não monetários e somar receita apenas quando o tipo é compra.

`dim_produto` guarda categoria, marca e título; `dim_usuario` guarda a chave
de usuário pseudonimizada e nunca nome/e-mail; `dim_data` guarda atributos
calendáricos para filtros; `dim_tipo_evento` codifica a etapa do funil. Chaves
surrogates inteiras desacoplam fatos de IDs operacionais. A fato preserva
`source_product_id`/`source_user_id` apenas para rastreabilidade controlada.

Medidas aditivas: `price` (valor observado do evento), `event_count` (1) e
`purchase_revenue` (preço da compra, zero nos demais tipos). Não se deve somar
preço de view como receita. Para moeda de produção, armazenaria centavos como
inteiro ou `DECIMAL`, não `DOUBLE`.

O DDL está em [modelo-dimensional.sql](./modelo-dimensional.sql) e define
chaves e restrições básicas. Em um warehouse com dimensões históricas, usaria
SCD tipo 2 para mudanças de categoria/marca com intervalo de vigência.

## Pergunta analítica

“Qual receita mensal por categoria e qual a sua participação no total do mês?”
A consulta do DDL agrega compras por mês e categoria e calcula a participação
com uma janela, útil para acompanhar mix de vendas sem misturar navegação com
receita.
