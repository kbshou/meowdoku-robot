import json
import tempfile
import unittest
from pathlib import Path

from meowdoku_solver import solve_meowdoku, check_solution
from robot_calibration import load_calibration, cell_to_robot


class SolverTests(unittest.TestCase):
    def test_example(self):
        regions = [[1,1,1,2], [1,3,2,2], [3,3,4,2], [3,4,4,4]]
        answers = solve_meowdoku(regions)
        self.assertTrue(answers)
        self.assertTrue(all(check_solution(regions, ans) for ans in answers))

    def test_board_sizes(self):
        for n in (8, 9, 10):
            # Synthetic row regions; intended to validate rules, not represent a level.
            regions = [[row] * n for row in range(n)]
            with self.subTest(n=n):
                answers = solve_meowdoku(regions)
                self.assertTrue(answers)
                self.assertTrue(all(check_solution(regions, ans) for ans in answers))

    def test_invalid_region_count(self):
        with self.assertRaises(ValueError):
            solve_meowdoku([[1,1],[1,1]])

    def test_reject_adjacency(self):
        regions = [[i]*4 for i in range(4)]
        self.assertFalse(check_solution(regions, [(0,0),(1,1),(2,2),(3,3)]))

    def test_reject_duplicate_column(self):
        regions = [[i]*4 for i in range(4)]
        self.assertFalse(check_solution(regions, [(0,0),(1,2),(2,0),(3,3)]))


class CalibrationTests(unittest.TestCase):
    def test_real_configuration(self):
        cfg = load_calibration()
        for n in (8,9,10):
            for row in range(n):
                for col in range(n):
                    point = cell_to_robot(row,col,n,cfg)
                    self.assertEqual(len(point),3)
                    self.assertLess(point[2], cfg["hover_z"])

    def test_bilinear_interpolation_xyz(self):
        cfg = {"A":[0,0,0],"B":[8,0,8],"C":[0,8,16],"D":[8,8,24]}
        self.assertEqual(cell_to_robot(0,0,4,cfg), (1,1,3))
        self.assertEqual(cell_to_robot(3,3,4,cfg), (7,7,21))

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            cell_to_robot(8,0,8,load_calibration())

    def test_xy_only_is_rejected(self):
        cfg = load_calibration()
        cfg["A"] = cfg["A"][:2]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bad.json"
            path.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_calibration(path)

    def test_unsafe_hover_is_rejected(self):
        cfg = load_calibration()
        cfg["hover_z"] = min(cfg[k][2] for k in "ABCD")-1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bad.json"
            path.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_calibration(path)


if __name__ == "__main__":
    unittest.main()
