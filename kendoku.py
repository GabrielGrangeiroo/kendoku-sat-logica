"""Estruturas e codificacao SAT usadas pelo projeto Kendoku."""

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Cage:
    cells: tuple[tuple[int, int], ...]
    operation: str
    target: int


@dataclass(frozen=True)
class Instance:
    size: int
    cages: tuple[Cage, ...]


@dataclass
class CNF:
    variable_count: int
    clauses: list[list[int]]


def latin_value(size: int, row: int, column: int) -> int:
    """Valor da solucao ciclica usada para criar instancias sempre satisfativeis."""
    return (row + column) % size + 1


def make_instance(size: int) -> Instance:
    """Cria uma instancia deterministica com gaiolas horizontais de 1 ou 2 celulas."""
    if not 2 <= size <= 9:
        raise ValueError("O tamanho deve estar entre 2 e 9.")

    cages = []
    for row in range(size):
        column = 0
        while column < size:
            if column == size - 1:
                value = latin_value(size, row, column)
                cages.append(Cage(((row, column),), "=", value))
                column += 1
                continue

            cells = ((row, column), (row, column + 1))
            left = latin_value(size, *cells[0])
            right = latin_value(size, *cells[1])
            mode = (row + column // 2) % 4

            if mode == 0:
                operation, target = "+", left + right
            elif mode == 1:
                operation, target = "*", left * right
            elif mode == 2:
                operation, target = "-", abs(left - right)
            elif max(left, right) % min(left, right) == 0:
                operation = "/"
                target = max(left, right) // min(left, right)
            else:
                operation, target = "+", left + right

            cages.append(Cage(cells, operation, target))
            column += 2

    return Instance(size, tuple(cages))


def primary_variable(size: int, row: int, column: int, value: int) -> int:
    """Mapeia x_(i,j,v) para um inteiro DIMACS iniciado em 1."""
    return (row * size + column) * size + value


def operation_holds(operation: str, target: int, values: tuple[int, ...]) -> bool:
    if operation == "=":
        return len(values) == 1 and values[0] == target
    if operation == "+":
        return sum(values) == target
    if operation == "*":
        result = 1
        for value in values:
            result *= value
        return result == target
    if operation == "-":
        return len(values) == 2 and abs(values[0] - values[1]) == target
    if operation == "/":
        if len(values) != 2 or min(values) == 0:
            return False
        high, low = max(values), min(values)
        return high % low == 0 and high // low == target
    raise ValueError(f"Operacao desconhecida: {operation}")


def allowed_tuples(size: int, cage: Cage) -> list[tuple[int, ...]]:
    domain = range(1, size + 1)
    return [
        values
        for values in product(domain, repeat=len(cage.cells))
        if operation_holds(cage.operation, cage.target, values)
    ]


def _exactly_one(clauses: list[list[int]], variables: list[int]) -> None:
    clauses.append(variables)
    for left_index, left in enumerate(variables):
        for right in variables[left_index + 1 :]:
            clauses.append([-left, -right])


def encode(instance: Instance) -> CNF:
    """Codifica uma instancia em CNF com one-hot e seletores de tuplas validas."""
    size = instance.size
    clauses: list[list[int]] = []

    # Cada celula recebe exatamente um valor.
    for row in range(size):
        for column in range(size):
            variables = [primary_variable(size, row, column, value) for value in range(1, size + 1)]
            _exactly_one(clauses, variables)

    # Cada valor aparece exatamente uma vez em cada linha.
    for row in range(size):
        for value in range(1, size + 1):
            variables = [primary_variable(size, row, column, value) for column in range(size)]
            _exactly_one(clauses, variables)

    # Cada valor aparece exatamente uma vez em cada coluna.
    for column in range(size):
        for value in range(1, size + 1):
            variables = [primary_variable(size, row, column, value) for row in range(size)]
            _exactly_one(clauses, variables)

    next_variable = size**3 + 1
    for cage in instance.cages:
        tuples = allowed_tuples(size, cage)
        if not tuples:
            clauses.append([])
            continue

        selectors = list(range(next_variable, next_variable + len(tuples)))
        next_variable += len(tuples)
        clauses.append(selectors)

        for selector, values in zip(selectors, tuples):
            for (row, column), value in zip(cage.cells, values):
                clauses.append([-selector, primary_variable(size, row, column, value)])

    return CNF(next_variable - 1, clauses)


def dimacs(instance: Instance, cnf: CNF) -> str:
    comments = [
        "c Kendoku gerado para o trabalho de Logica",
        f"c tamanho {instance.size}",
        f"c variaveis primarias 1..{instance.size**3}",
    ]
    for index, cage in enumerate(instance.cages, start=1):
        cells = " ".join(f"({row + 1},{column + 1})" for row, column in cage.cells)
        comments.append(f"c gaiola {index}: {cells} {cage.target}{cage.operation}")

    lines = comments + [f"p cnf {cnf.variable_count} {len(cnf.clauses)}"]
    lines.extend(" ".join(map(str, clause)) + " 0" for clause in cnf.clauses)
    return "\n".join(lines) + "\n"


def decode_grid(size: int, assignment: dict[int, bool]) -> list[list[int]]:
    grid = []
    for row in range(size):
        decoded_row = []
        for column in range(size):
            values = [
                value
                for value in range(1, size + 1)
                if assignment.get(primary_variable(size, row, column, value), False)
            ]
            if len(values) != 1:
                raise ValueError(f"Modelo invalido na celula ({row + 1}, {column + 1}).")
            decoded_row.append(values[0])
        grid.append(decoded_row)
    return grid


def validate_grid(instance: Instance, grid: list[list[int]]) -> bool:
    size = instance.size
    expected = set(range(1, size + 1))
    if any(set(row) != expected for row in grid):
        return False
    if any({grid[row][column] for row in range(size)} != expected for column in range(size)):
        return False
    return all(
        operation_holds(cage.operation, cage.target, tuple(grid[row][column] for row, column in cage.cells))
        for cage in instance.cages
    )
