import argparse
import json

from .core import conferir, destino, executar, origem, preparar


def main():
    parser = argparse.ArgumentParser(
        description="Migre lançamentos contábeis de demonstração."
    )
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("preparar")
    carga = comandos.add_parser("executar")
    carga.add_argument("--lote", type=int, default=2)
    carga.add_argument("--parar-apos-lotes", type=int)
    comandos.add_parser("conferir")
    args = parser.parse_args()
    with origem() as fb, destino() as pg:
        if args.comando == "preparar":
            preparar(fb, pg)
            print("Base de demonstração preparada.")
            return 0
        if args.comando == "executar":
            resultado = executar(fb, pg, args.lote, args.parar_apos_lotes)
        else:
            resultado = conferir(fb, pg)
        print(json.dumps(resultado, default=str, ensure_ascii=False, indent=2))
        return int(bool(resultado.get("diferencas")))


if __name__ == "__main__":
    raise SystemExit(main())
