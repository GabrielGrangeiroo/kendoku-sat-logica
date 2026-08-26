import os
import tempfile
import unittest

from kendoku import decode_grid, dimacs, encode, make_instance, validate_grid
from solver_simples import read_dimacs, solve


class KendokuTests(unittest.TestCase):
    def test_cages_cover_board_exactly_once(self):
        for size in range(3, 8):
            cells = [cell for cage in make_instance(size).cages for cell in cage.cells]
            self.assertEqual(len(cells), size * size)
            self.assertEqual(len(set(cells)), size * size)

    def test_dimacs_header_matches_content(self):
        instance = make_instance(4)
        cnf = encode(instance)
        text = dimacs(instance, cnf)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False, encoding="ascii") as stream:
            stream.write(text)
            path = stream.name
        try:
            variables, clauses = read_dimacs(path)
            self.assertEqual(variables, cnf.variable_count)
            self.assertEqual(len(clauses), len(cnf.clauses))
        finally:
            os.unlink(path)

    def test_five_instances_are_sat_and_decode(self):
        for size in range(3, 8):
            instance = make_instance(size)
            cnf = encode(instance)
            assignment = solve(cnf.variable_count, cnf.clauses)
            self.assertIsNotNone(assignment)
            self.assertTrue(validate_grid(instance, decode_grid(size, assignment)))


if __name__ == "__main__":
    unittest.main()
