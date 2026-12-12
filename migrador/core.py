import csv
import os
from decimal import Decimal
from pathlib import Path

import psycopg
from firebird.driver import connect

ROOT = Path(__file__).resolve().parents[1]


def origem():
    return connect(
        os.environ["FB_DATABASE"], user="SYSDBA", password=os.environ["FB_PASSWORD"]
    )


def destino():
    return psycopg.connect(os.environ["PG_DSN"], autocommit=True)


def preparar(fb, pg):
    pg.execute((ROOT / "sql/destino.sql").read_text())
    cursor = fb.cursor()
    cursor.execute("SELECT COUNT(*) FROM eventos")
    if cursor.fetchone()[0]:
        return
    with (ROOT / "dados/exemplo/eventos.csv").open() as arquivo:
        for row in csv.DictReader(arquivo):
            valor = Decimal(row["valor"])
            cursor.execute(
                "UPDATE OR INSERT INTO lancamentos VALUES (?, ?) MATCHING (id)",
                (row["id"], valor),
            )
            cursor.execute(
                "INSERT INTO eventos VALUES (?, ?, ?, ?)",
                (int(row["seq"]), row["operacao"], row["id"], valor),
            )
    fb.commit()


def executar(fb, pg, lote, parar=None, antes_commit=None):
    if lote < 1 or (parar is not None and parar < 1):
        raise ValueError("O tamanho e o limite de lotes devem ser positivos.")
    cursor = fb.cursor()
    cursor.execute("SELECT COALESCE(MAX(seq), 0) FROM eventos")
    limite = cursor.fetchone()[0]
    processados = lotes = 0
    while parar is None or lotes < parar:
        with pg.transaction():
            posicao = pg.execute(
                "SELECT ultima_seq FROM controle WHERE fluxo='lancamentos' FOR UPDATE"
            ).fetchone()[0]
            cursor.execute(
                "SELECT seq,id,valor FROM eventos WHERE seq>? AND seq<=? ORDER BY seq ROWS ?",
                (posicao, limite, lote),
            )
            eventos = cursor.fetchall()
            if not eventos:
                break
            for sequencia, codigo, valor in eventos:
                pg.execute(
                    """
                    INSERT INTO lancamentos VALUES (%s,%s,%s) ON CONFLICT(id) DO UPDATE
                    SET valor=excluded.valor, versao_origem=excluded.versao_origem
                    WHERE lancamentos.versao_origem < excluded.versao_origem
                """,
                    (codigo, valor, sequencia),
                )
            pg.execute(
                "UPDATE controle SET ultima_seq=%s WHERE fluxo='lancamentos'",
                (eventos[-1][0],),
            )
            if antes_commit:
                antes_commit()
        processados += len(eventos)
        lotes += 1
    posicao = pg.execute(
        "SELECT ultima_seq FROM controle WHERE fluxo='lancamentos'"
    ).fetchone()[0]
    quantidade, total = pg.execute(
        "SELECT count(*),coalesce(sum(valor),0) FROM lancamentos"
    ).fetchone()
    return dict(
        processados=processados,
        posicao=posicao,
        quantidade=quantidade,
        total=f"{total:.2f}",
    )


def conferir(fb, pg):
    cursor = fb.cursor()
    cursor.execute("SELECT id,valor FROM lancamentos")
    fonte = dict(cursor.fetchall())
    alvo = dict(pg.execute("SELECT id,valor FROM lancamentos").fetchall())
    diferencas = [
        {"id": chave, "origem": fonte.get(chave), "destino": alvo.get(chave)}
        for chave in sorted(fonte.keys() | alvo.keys())
        if fonte.get(chave) != alvo.get(chave)
    ]
    return {
        "origem": len(fonte),
        "destino": len(alvo),
        "total_origem": sum(fonte.values(), Decimal("0.00")),
        "total_destino": sum(alvo.values(), Decimal("0.00")),
        "diferencas": diferencas,
    }
