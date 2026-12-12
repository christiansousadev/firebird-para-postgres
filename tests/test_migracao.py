import json
import uuid
from decimal import Decimal

import pytest
from psycopg import sql

from migrador.core import ROOT, conferir, destino, executar, origem, preparar


@pytest.fixture
def bancos():
    # O teste compartilha apenas a leitura da origem nominal do laboratório.
    with origem() as fb, destino() as pg:
        schema = sql.Identifier("teste_" + uuid.uuid4().hex)
        pg.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        pg.execute(sql.SQL("SET search_path TO {}").format(schema))
        try:
            preparar(fb, pg)
            yield fb, pg
        finally:
            pg.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


def test_retomada_e_idempotencia(bancos):
    fb, pg = bancos
    assert executar(fb, pg, 2, 1) == dict(
        processados=2, posicao=2, quantidade=2, total="200.50"
    )
    assert conferir(fb, pg)["diferencas"]
    esperado = json.loads((ROOT / "dados/exemplo/esperado.json").read_text())
    resultado = executar(fb, pg, 3)
    for campo in ("posicao", "quantidade", "total"):
        assert resultado[campo] == esperado[campo]
    assert executar(fb, pg, 3)["processados"] == 0
    assert conferir(fb, pg)["diferencas"] == []


def test_rollback_atomico(bancos):
    fb, pg = bancos

    def interromper():
        raise RuntimeError("falha antes do commit")

    with pytest.raises(RuntimeError):
        executar(fb, pg, 3, antes_commit=interromper)
    assert pg.execute("SELECT ultima_seq FROM controle").fetchone()[0] == 0
    assert pg.execute("SELECT count(*) FROM lancamentos").fetchone()[0] == 0
    assert executar(fb, pg, 3)["processados"] == 4
    assert conferir(fb, pg)["total_destino"] == Decimal("225.00")
