#!/usr/bin/env python3
"""Executa CaDiCaL ou Kissat nas cinco instancias e registra os resultados."""

import argparse
import csv
import os
import re
import subprocess
import time

from kendoku import dimacs, encode, make_instance


def solver_status(output: str) -> str:
    for line in output.splitlines():
        if line.startswith("s "):
            if "UNSATISFIABLE" in line:
                return "UNSAT"
            if "SATISFIABLE" in line:
                return "SAT"
    return "DESCONHECIDO"


def windows_to_wsl(path: str) -> str:
    drive, tail = os.path.splitdrive(os.path.abspath(path))
    if not drive:
        raise ValueError(f"Caminho Windows sem unidade: {path}")
    normalized = tail.replace("\\", "/").lstrip("/")
    return f"/mnt/{drive[0].lower()}/{normalized}"


def solver_reported_time(output: str, kind: str) -> float | None:
    match = re.search(rf"total {kind} time since initialization:\s+([0-9.]+)", output)
    return float(match.group(1)) if match else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Experimentos oficiais com SAT solver")
    parser.add_argument("solver", help="caminho para o executavel cadical ou kissat")
    parser.add_argument("--wsl", action="store_true", help="executa o solver dentro do WSL")
    parser.add_argument("--distribuicao", default="Ubuntu", help="nome da distribuicao WSL")
    args = parser.parse_args()

    os.makedirs("resultados/cnf", exist_ok=True)
    os.makedirs("resultados/modelos", exist_ok=True)
    rows = []

    for size in range(3, 8):
        instance = make_instance(size)
        cnf = encode(instance)
        cnf_path = os.path.abspath(f"resultados/cnf/kendoku_{size}.cnf")
        model_path = f"resultados/modelos/kendoku_{size}_oficial.txt"
        with open(cnf_path, "w", encoding="ascii", newline="\n") as stream:
            stream.write(dimacs(instance, cnf))

        command = [args.solver, cnf_path]
        if args.wsl:
            command = ["wsl.exe", "-d", args.distribuicao, "--", args.solver, windows_to_wsl(cnf_path)]

        start = time.perf_counter()
        process = subprocess.run(command, capture_output=True, text=True, check=False)
        elapsed = time.perf_counter() - start
        output = process.stdout + process.stderr
        status = solver_status(output)
        with open(model_path, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(output)

        if status == "DESCONHECIDO":
            raise RuntimeError(f"O solver nao informou SAT/UNSAT para N={size}. Saida em {model_path}.")
        process_time = solver_reported_time(output, "process")
        real_time = solver_reported_time(output, "real")
        measured = elapsed if real_time is None else real_time
        rows.append([
            size,
            cnf.variable_count,
            len(cnf.clauses),
            status,
            f"{measured:.6f}",
            "" if process_time is None else f"{process_time:.6f}",
            f"{elapsed:.6f}",
        ])
        print(f"N={size}: {status}, solver={measured:.6f} s, CPU={process_time or 0:.6f} s, chamada={elapsed:.6f} s")

    with open("resultados/experimentos_oficiais.csv", "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "N",
            "variaveis",
            "clausulas",
            "resultado",
            "tempo_real_solver_s",
            "tempo_cpu_solver_s",
            "tempo_chamada_s",
        ])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
