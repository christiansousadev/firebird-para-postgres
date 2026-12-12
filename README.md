# Firebird para PostgreSQL

Migre o diário de lançamentos de um ERP fictício e confira cada valor no destino. O exemplo exercita lotes, retomada, precisão monetária e conferência individual de saldos.

## Reproduzir localmente

Instale Docker com o plugin Compose. Execute na pasta do projeto:

```powershell
docker compose up -d --wait origem destino
docker compose build cli
docker compose run --rm cli python -m migrador preparar
docker compose run --rm cli python -m migrador executar --lote 2 --parar-apos-lotes 1
docker compose run --rm cli python -m migrador executar --lote 2
docker compose run --rm cli python -m migrador conferir
docker compose run --rm cli python -m migrador executar --lote 2
docker compose run --rm cli python -m pytest -q
docker compose down
```

| Etapa em uma base nova | Posição | Lançamentos | Soma |
|---|---:|---:|---:|
| Primeiro lote | 2 | 2 | R$ 200,50 |
| Retomada | 4 | 3 | R$ 225,00 |
| Nova execução | 4 | 3 | R$ 225,00 |

A terceira carga imprime zero eventos processados. A conferência lista diferenças por ID e sai com código 1 se houver divergências. Para repetir do zero em volumes separados, execute a sequência com outro nome de projeto Compose (`docker compose -p migracao-exemplo2 ...`).

## Como funciona

O carregador de exemplo grava cada versão e o diário imutável em uma transação do Firebird. A migração lê até a maior sequência observada no início, transforma o valor com Decimal e atualiza o destino e sua posição na mesma transação do PostgreSQL. Um bloqueio de linha serializa os consumidores do mesmo fluxo. Os testes usam um esquema PostgreSQL temporário e a origem sintética do projeto.

Os dados em `dados/exemplo/` e as senhas locais do Compose são fictícios. Os bancos só ficam disponíveis na rede interna. A demonstração considera inclusões e alterações, um produtor serializado e uma origem em repouso durante a conferência. [Imagem oficial do Firebird](https://github.com/FirebirdSQL/firebird-docker)
