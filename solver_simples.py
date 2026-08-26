#!/usr/bin/env python3
"""Solver DPLL pequeno, incluido apenas para testes e reproducao local."""

import argparse
import time


def read_dimacs(path: str) -> tuple[int, list[list[int]]]:
    variable_count = 0
    declared_clauses = None
    clauses = []
    current = []

    with open(path, encoding="ascii") as stream:
        for raw_line in stream:
            line = raw_line.strip()
            if not line or line.startswith("c"):
                continue
            if line.startswith("p"):
                _, kind, variables, count = line.split()
                if kind != "cnf":
                    raise ValueError("Somente DIMACS CNF e aceito.")
                variable_count = int(variables)
                declared_clauses = int(count)
                continue
            for literal_text in line.split():
                literal = int(literal_text)
                if literal == 0:
                    clauses.append(current)
                    current = []
                else:
                    current.append(literal)

    if current:
        raise ValueError("A ultima clausula nao termina em zero.")
    if declared_clauses is None or declared_clauses != len(clauses):
        raise ValueError("Cabecalho DIMACS inconsistente.")
    return variable_count, clauses


def simplify(clauses: list[list[int]], literal: int) -> list[list[int]] | None:
    simplified = []
    opposite = -literal
    for clause in clauses:
        if literal in clause:
            continue
        if opposite in clause:
            reduced = [item for item in clause if item != opposite]
            if not reduced:
                return None
            simplified.append(reduced)
        else:
            simplified.append(clause)
    return simplified


def propagate(clauses: list[list[int]], assignment: dict[int, bool]):
    while True:
        unit = next((clause[0] for clause in clauses if len(clause) == 1), None)
        if unit is None:
            return clauses, assignment
        variable, value = abs(unit), unit > 0
        if variable in assignment and assignment[variable] != value:
            return None, None
        assignment[variable] = value
        clauses = simplify(clauses, unit)
        if clauses is None:
            return None, None


def dpll(clauses: list[list[int]], assignment: dict[int, bool] | None = None):
    assignment = {} if assignment is None else assignment
    clauses, assignment = propagate(clauses, assignment)
    if clauses is None:
        return None
    if not clauses:
        return assignment

    shortest = min(clauses, key=len)
    literal = shortest[0]
    for choice in (literal, -literal):
        branch_clauses = simplify(clauses, choice)
        if branch_clauses is None:
            continue
        branch_assignment = assignment.copy()
        branch_assignment[abs(choice)] = choice > 0
        result = dpll(branch_clauses, branch_assignment)
        if result is not None:
            return result
    return None


def solve(variable_count: int, clauses: list[list[int]]):
    result = dpll(clauses)
    if result is None:
        return None
    for variable in range(1, variable_count + 1):
        result.setdefault(variable, False)
    return result


def write_result(variable_count: int, assignment, elapsed: float) -> None:
    print(f"c tempo_solver_simples {elapsed:.6f} s")
    if assignment is None:
        print("s UNSATISFIABLE")
        return
    print("s SATISFIABLE")
    literals = [str(variable if assignment[variable] else -variable) for variable in range(1, variable_count + 1)]
    for start in range(0, len(literals), 20):
        suffix = " 0" if start + 20 >= len(literals) else ""
        print("v " + " ".join(literals[start : start + 20]) + suffix)


def main() -> None:
    parser = argparse.ArgumentParser(description="Solver DPLL didatico")
    parser.add_argument("arquivo", help="arquivo DIMACS CNF")
    args = parser.parse_args()
    variable_count, clauses = read_dimacs(args.arquivo)
    start = time.perf_counter()
    assignment = solve(variable_count, clauses)
    write_result(variable_count, assignment, time.perf_counter() - start)


if __name__ == "__main__":
    main()
