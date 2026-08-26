#!/usr/bin/env python3
"""Gera uma instancia Kendoku no formato DIMACS CNF."""

import argparse
import sys

from kendoku import dimacs, encode, make_instance


def main() -> None:
    parser = argparse.ArgumentParser(description="Gerador DIMACS para Kendoku")
    parser.add_argument("tamanho", type=int, help="ordem N do tabuleiro (2 a 9)")
    args = parser.parse_args()

    try:
        instance = make_instance(args.tamanho)
        cnf = encode(instance)
    except ValueError as error:
        parser.error(str(error))

    output = dimacs(instance, cnf)
    clause_lines = [line for line in output.splitlines() if line and line[0] not in "cp"]
    if len(clause_lines) != len(cnf.clauses):
        raise RuntimeError("Falha na verificacao interna da contagem de clausulas.")
    print(output, end="")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
