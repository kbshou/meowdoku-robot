"""No camera/SDK/robot required. Synthetic 4x4 example, not an in-game level."""
from meowdoku_solver import solve_meowdoku, check_solution
from robot_calibration import load_calibration, cell_to_robot


def main():
    regions = [
        [1, 1, 1, 2],
        [1, 3, 2, 2],
        [3, 3, 4, 2],
        [3, 4, 4, 4],
    ]
    answers = solve_meowdoku(regions)
    print(f"Example solutions: {len(answers)}")
    calibration = load_calibration()
    for answer in answers:
        assert check_solution(regions, answer)
        print("One-based positions:", [(r+1, c+1) for r, c in answer])
        for row, col in answer:
            print(row+1, col+1, cell_to_robot(row, col, 4, calibration))
    print("Offline demo complete; no robot commands were sent.")


if __name__ == "__main__":
    main()
