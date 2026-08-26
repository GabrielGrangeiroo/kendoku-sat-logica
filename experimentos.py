#!/usr/bin/env python3
"""Gera, resolve e registra as cinco instancias usadas no relatorio."""

import csv
import os
import time

from kendoku import decode_grid, dimacs, encode, make_instance, validate_grid
from solver_simples import solve


def main() -> None:
    os.makedirs("resultados/cnf", exist_ok=True)
    os.makedirs("resultados/modelos", exist_ok=True)
    rows = []

    for size in range(3, 8):
        instance = make_instance(size)
        cnf = encode(instance)
        cnf_path = f"resultados/cnf/kendoku_{size}.cnf"
        model_path = f"resultados/modelos/kendoku_{size}.txt"

        with open(cnf_path, "w", encoding="ascii", newline="\n") as stream:
            stream.write(dimacs(instance, cnf))

        start = time.perf_counter()
        assignment = solve(cnf.variable_count, cnf.clauses)
        elapsed = time.perf_counter() - start
        status = "SAT" if assignment is not None else "UNSAT"

        if assignment is not None:
            grid = decode_grid(size, assignment)
            if not validate_grid(instance, grid):
                raise RuntimeError(f"Solucao invalida para N={size}.")
            with open(model_path, "w", encoding="ascii", newline="\n") as stream:
                stream.write("s SATISFIABLE\n")
                literals = [str(v if assignment[v] else -v) for v in range(1, cnf.variable_count + 1)]
                stream.write("v " + " ".join(literals) + " 0\n")

        rows.append([size, cnf.variable_count, len(cnf.clauses), status, f"{elapsed:.6f}"])
        print(f"N={size}: {cnf.variable_count} variaveis, {len(cnf.clauses)} clausulas, {status}, {elapsed:.6f} s")

    with open("resultados/experimentos.csv", "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["N", "variaveis", "clausulas", "resultado", "tempo_solver_simples_s"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
