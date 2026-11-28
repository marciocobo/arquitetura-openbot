# Convenções de PostgreSQL

Valem para todo projeto com backend (design D7). Exceções só por ADR aprovado.

## Versão e ambiente

- Versão: a última estável suportada pelo provedor escolhido no projeto, registrada no ADR do backend. O CI usa a mesma versão como *service container*.
- Banco descartável no CI, criado a cada execução, com todas as migrações aplicadas do zero e só dados fictícios.
- Agentes nunca acessam bancos de produção ou de homologação.

## Nomes

| Item | Regra | Exemplo |
|---|---|---|
| Tabelas | `snake_case`, plural | `entregas`, `itens_pedido` |
| Colunas | `snake_case`, singular | `entregador_id`, `criada_em` |
| Chave primária | `id uuid` com `DEFAULT gen_random_uuid()` | `id` |
| Chave estrangeira | `<tabela no singular>_id` | `pedido_id` |
| Índices | `idx_<tabela>_<colunas>` | `idx_entregas_entregador_id_criada_em` |
| Únicos | `uq_<tabela>_<colunas>` | `uq_usuarios_email` |
| Checks | `ck_<tabela>_<regra>` | `ck_entregas_status` |
| Esquema | `public`, salvo ADR | — |

## Colunas padrão

Toda tabela tem:

```sql
id         uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
created_at timestamptz NOT NULL DEFAULT now(),
updated_at timestamptz NOT NULL DEFAULT now()
```

`updated_at` é atualizado pela aplicação ou por *trigger* comum do projeto. Datas sempre em `timestamptz` (UTC); nunca `timestamp` sem fuso.

## Tipos

- Texto: `text` com `CHECK` de tamanho quando houver limite de negócio; evite `varchar(n)` sem motivo.
- Dinheiro: `numeric(12,2)` ou inteiro em centavos; nunca `float`.
- Estados: `text` com `CHECK (status IN (...))`; `enum` do PostgreSQL só com ADR, porque mudar enum é migração difícil.
- JSON: `jsonb`, só para dados sem consulta estruturada.

## Migrações

- Uma migração por mudança, versionada, imutável depois do merge na `main`.
- **Aditivas por padrão:** criar tabela; adicionar coluna anulável ou com `DEFAULT`; criar índice (`CREATE INDEX CONCURRENTLY` quando a ferramenta permitir); adicionar constraint como `NOT VALID` e validar em seguida.
- **Destrutivas** (remover ou renomear coluna ou tabela, mudar tipo, apagar dados) exigem ADR aprovado e o padrão expandir → migrar → contrair, em PRs separados.
- Toda migração aplica do zero num banco vazio no CI junto com as anteriores.

## Dados de teste

- Seeds só com dados fictícios (nomes, e-mails `@exemplo.com`, endereços inventados).
- Nunca copiar dados de produção, nem anonimizados, para o repositório.
