# Migração de Firebird para PostgreSQL com retomada

[![Read in English](docs/readme-en.svg)](README.md)

Transfira o diário de lançamentos de um ERP fictício em lotes, interrompa após a primeira confirmação e retome da última posição gravada. O exemplo tem quatro eventos na origem e três lançamentos finais. Um dos eventos altera um saldo existente.

![Relatório da migração com R$ 200,50 na posição 2, R$ 225,00 na posição 4 e zero novos eventos na reexecução](docs/report-pt.png)

*Resumo da saída da CLI. A terceira execução processa zero eventos e preserva os três lançamentos.*

## Executar a migração

Use Docker com o plugin Compose e PowerShell nesta pasta. O [arquivo Compose](compose.yaml) executa [Firebird 5](https://github.com/FirebirdSQL/firebird-docker), PostgreSQL 16 e uma CLI Python em rede interna. Os bancos não requerem instalação na máquina hospedeira.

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

## Acompanhar a posição da carga

| Etapa em volumes novos | Eventos processados | Posição | Lançamentos no destino | Saldo |
|---|---:|---:|---:|---:|
| Parada após um lote | 2 | 2 | 2 | R$ 200,50 |
| Retomada | 2 | 4 | 3 | R$ 225,00 |
| Reexecução | 0 | 4 | 3 | R$ 225,00 |

O [CSV de origem](dados/exemplo/eventos.csv) inclui L-101 de R$ 80,00 e L-102 de R$ 120,50. O segundo lote atualiza L-101 para R$ 85,00 e inclui L-103 de R$ 19,50. Confira os três valores no [resultado esperado](dados/exemplo/esperado.json).

Para observar uma carga incompleta, execute `docker compose run --rm cli python -m migrador conferir` logo após o primeiro lote. O comando lista as diferenças por ID e termina com código **1**. Após a retomada, o mesmo comando deve retornar `"diferencas": []` e código **0**.

## Como funciona a recuperação

1. O carregador grava cada versão e seu evento de diário na mesma transação do Firebird. A [migração](migrador/core.py) lê até a maior sequência observada no início e preserva a precisão monetária com `Decimal`.
2. Uma trava de linha serializa os consumidores do mesmo fluxo. Cada versão mais recente atualiza o saldo no destino. O PostgreSQL confirma os lançamentos e a posição do lote na mesma transação.
3. Os [testes de integração](tests/test_migracao.py) interrompem a transferência antes da confirmação para validar a reversão e verificam a recuperação e a reexecução em esquemas temporários do PostgreSQL.

O laboratório trata inclusões e alterações de um produtor serializado. Pause as escritas na origem durante a conferência. Os dados e as credenciais são fictícios. `docker compose down` preserva os volumes nomeados. Para repetir do início, defina `$env:COMPOSE_PROJECT_NAME = 'migration-demo-02'` antes de executar os comandos novamente.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
