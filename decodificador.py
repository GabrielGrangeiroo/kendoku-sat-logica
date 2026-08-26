#!/usr/bin/env python3
"""Reconstrui o tabuleiro Kendoku a partir de um modelo SAT."""

import argparse

from kendoku import decode_grid, make_instance, validate_grid


def read_model(path: str) -> dict[int, bool]:
    assignment = {}
    status = None
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("s "):
                status = line.strip()
            if line.startswith("v "):
                for text in line.split()[1:]:
                    literal = int(text)
                    if literal:
                        assignment[abs(literal)] = literal > 0
    if status and "UNSAT" in status:
        raise ValueError("O solver informou UNSAT; nao existe tabuleiro para exibir.")
    if not assignment:
        raise ValueError("Nenhum modelo foi encontrado no arquivo.")
    return assignment


def format_grid(grid: list[list[int]]) -> str:
    width = len(str(len(grid)))
    return "\n".join(" ".join(f"{value:>{width}}" for value in row) for row in grid)


def main() -> None:
    parser = argparse.ArgumentParser(description="Decodificador de modelo SAT do Kendoku")
    parser.add_argument("tamanho", type=int, help="ordem N usada no gerador")
    parser.add_argument("modelo", help="saida do CaDiCaL, Kissat ou solver_simples.py")
    args = parser.parse_args()

    instance = make_instance(args.tamanho)
    grid = decode_grid(args.tamanho, read_model(args.modelo))
    if not validate_grid(instance, grid):
        raise ValueError("O modelo nao satisfaz as regras da instancia Kendoku.")
    print(format_grid(grid))


if __name__ == "__main__":
    main()
