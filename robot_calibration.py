"""Four outside board corners -> XYZ center coordinates (millimetres)."""
import json
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "robot_calibration.json"


def _finite_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def load_calibration(path=CONFIG_PATH):
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Calibration must be a JSON object")
    for name in ("A", "B", "C", "D"):
        point = data.get(name)
        if (
            not isinstance(point, list)
            or len(point) != 3
            or not all(_finite_number(value) for value in point)
        ):
            raise ValueError(f"{name} must contain three finite [X,Y,Z] numbers")
    for name in ("hover_z", "r"):
        if not _finite_number(data.get(name)):
            raise ValueError(f"{name} must be a finite number")
    if data["hover_z"] <= max(data[name][2] for name in ("A", "B", "C", "D")):
        raise ValueError("Hover Z must be above all contact heights")
    return data


def cell_to_robot(row, col, N, calibration):
    """Return XYZ for a zero-based (row, col); A/B/C/D are TL/TR/BL/BR."""
    if not isinstance(N, int) or isinstance(N, bool) or N < 2:
        raise ValueError("N must be an integer >= 2")
    if not all(isinstance(i, int) and not isinstance(i, bool) for i in (row, col)):
        raise ValueError("Row and column must be integers")
    if not (0 <= row < N and 0 <= col < N):
        raise ValueError("Cell outside board")
    A, B, C, D = (calibration[name] for name in ("A", "B", "C", "D"))
    u = (col + 0.5) / N
    v = (row + 0.5) / N
    return tuple(
        round((1-u)*(1-v)*A[i] + u*(1-v)*B[i]
              + (1-u)*v*C[i] + u*v*D[i], 4)
        for i in range(3)
    )
