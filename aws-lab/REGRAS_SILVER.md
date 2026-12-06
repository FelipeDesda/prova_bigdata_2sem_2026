# Regras da camada silver e quarentena

`silver/events` e `silver/products` armazenam Parquet com tipos declarados no
job. A validação acontece antes de publicar gold. Toda linha rejeitada recebe
uma coluna `motivo` e é gravada em `quarantine/`; múltiplos motivos são
separados por `|`.

| Conjunto | Regra | Motivo de rejeição |
|---|---|---|
| Eventos | `event_id` não nulo | `null_event_id` |
| Eventos | `user_id`, `product_id` e `ts` devem converter para inteiros | `invalid_user_id`, `invalid_product_id`, `invalid_ts` |
| Eventos | `event_type` deve ser `view`, `add_to_cart` ou `purchase` | `null_event_type`, `event_type_out_of_domain` |
| Eventos | preço numérico e maior que zero | `invalid_price_type`, `price_not_positive` |
| Eventos | todas as ocorrências de um `event_id` duplicado são rejeitadas | `duplicate_event_id` |
| Produtos | `product_id` conversível para inteiro; categoria, marca e título não nulos | motivos `invalid_product_id`, `null_category`, `null_brand`, `null_title` |
| Produtos | preço numérico e maior que zero | `invalid_price` |

IDs duplicados são identificados por agrupamento global, não por partição,
para que uma duplicata que atravesse arquivos/partições não sobreviva. A
quarentena mantém os campos originais disponíveis após conversão e `motivo`;
registros que não podem ser convertidos conservam `null` tipado para facilitar
diagnóstico. A política não tenta corrigir silenciosamente eventos.

Gold contém `revenue_by_category` (somente compras válidas, junção com produto
silver por `product_id`) e `event_counts` (contagem dos três tipos válidos).
