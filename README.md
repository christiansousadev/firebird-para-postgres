# Resumable Firebird to PostgreSQL migration

[![Ler em português (PT-BR)](docs/readme-pt-br.svg)](README.pt-BR.md)

Move a fictional ERP journal in batches, stop after the first commit and resume from a durable checkpoint. The example has four source events and three final entries. One event updates an existing balance.

![Migration report showing checkpoint 2 with BRL 200.50, checkpoint 4 with BRL 225.00 and a repeat run with zero new events](docs/report-en.png)

*Summary of the CLI output. The third run processes no events and preserves all three entries.*

## Run the migration

Use Docker with the Compose plugin and PowerShell in this directory. The [Compose file](compose.yaml) runs [Firebird 5](https://github.com/FirebirdSQL/firebird-docker), PostgreSQL 16 and a Python CLI on a private network. No host database installation is needed.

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

## Follow the checkpoint

| Run on fresh volumes | Events processed | Position | Target entries | Balance |
|---|---:|---:|---:|---:|
| Stop after one batch | 2 | 2 | 2 | BRL 200.50 |
| Resume | 2 | 4 | 3 | BRL 225.00 |
| Repeat | 0 | 4 | 3 | BRL 225.00 |

The [source CSV](dados/exemplo/eventos.csv) inserts L-101 for BRL 80.00 and L-102 for BRL 120.50. The second batch replaces L-101 with BRL 85.00 and adds L-103 for BRL 19.50. Check all three values in the [expected result](dados/exemplo/esperado.json).

To observe an incomplete transfer, run `docker compose run --rm cli python -m migrador conferir` immediately after the first batch. It lists differences by ID and exits with code **1**. After resuming, the same command should return `"diferencas": []` and exit with code **0**.

## How recovery works

1. The loader records every source version and its journal event in a single Firebird transaction. The [migration](migrador/core.py) reads through the highest sequence observed at startup and preserves monetary precision with `Decimal`.
2. A row lock serializes consumers of the same stream. A newer version updates the target balance. PostgreSQL commits the entries and their checkpoint together.
3. The [integration tests](tests/test_migracao.py) interrupt the transfer before commit to verify rollback, then check recovery and repeat execution in temporary PostgreSQL schemas.

The lab handles inserts and updates from one serialized producer. Pause source writes during verification. The data and credentials are synthetic. `docker compose down` retains named volumes. For a clean replay, set `$env:COMPOSE_PROJECT_NAME = 'migration-demo-02'` before running the commands again.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
