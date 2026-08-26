import unittest

from executar_solver import solver_reported_time, solver_status, windows_to_wsl


class ExecutarSolverTests(unittest.TestCase):
    def test_parses_cadical_status_and_times(self):
        output = "\n".join([
            "s SATISFIABLE",
            "c total process time since initialization:         0.01    seconds",
            "c total real time since initialization:            0.03    seconds",
        ])
        self.assertEqual(solver_status(output), "SAT")
        self.assertEqual(solver_reported_time(output, "process"), 0.01)
        self.assertEqual(solver_reported_time(output, "real"), 0.03)

    def test_converts_windows_path_for_wsl(self):
        self.assertEqual(windows_to_wsl(r"C:\dados\teste.cnf"), "/mnt/c/dados/teste.cnf")


if __name__ == "__main__":
    unittest.main()
