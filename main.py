
import argparse
import os
import csv
import json
import math
import time
import cv2
import numpy as np

from pathlib import Path
from collections import deque
from datetime import datetime

from meowdoku_solver import (
    solve_meowdoku,
    check_solution
)

from robot_calibration import (
    load_calibration,
    cell_to_robot
)


# ==========================================
# 1. Basic settings
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

CAMERA_ID = 1
COLOR_THRESHOLD = 24.0
CELL_PIXELS = 80
BOARD_RATIO = 0.8


# ==========================================
# 2. Save image with Chinese path support
# ==========================================

def save_image(path, image):

    path = Path(path)

    success, encoded = cv2.imencode(
        path.suffix, image
    )

    if not success:
        raise RuntimeError(
            f"Image save failed: {path}"
        )

    encoded.tofile(str(path))


# ==========================================
# 3. Camera scanning
# ==========================================

def scan_board(N, camera_id=CAMERA_ID):

    camera = cv2.VideoCapture(
        camera_id,
        cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():
            raise RuntimeError(
                "Cannot open USB camera"
            )

        print("\nCamera opened")
        print("SPACE: Scan")
        print("ESC: Cancel")

        while True:

            ret, frame = camera.read()

            if not ret:
                raise RuntimeError(
                    "Cannot read camera"
                )

            height, width = frame.shape[:2]

            size = int(
                min(width, height) * BOARD_RATIO
            )

            size = (size // N) * N

            if size <= 0:
                raise RuntimeError(
                    "Invalid board size"
                )

            cell = size // N

            x1 = (width - size) // 2
            y1 = (height - size) // 2

            x2 = x1 + size
            y2 = y1 + size

            display = frame.copy()

            for i in range(N + 1):

                x = x1 + i * cell
                y = y1 + i * cell

                cv2.line(
                    display,
                    (x, y1),
                    (x, y2),
                    (0, 255, 0),
                    1
                )

                cv2.line(
                    display,
                    (x1, y),
                    (x2, y),
                    (0, 255, 0),
                    1
                )

            cv2.putText(
                display,
                f"{N}x{N} | SPACE: Scan | ESC: Cancel",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            cv2.imshow(
                "Meowdoku Scanner",
                display
            )

            key = cv2.waitKey(1) & 0xFF

            if key == 27:
                return None

            if key == 32:

                board = frame[
                    y1:y2,
                    x1:x2
                ].copy()

                save_image(
                    OUTPUT_DIR / "board.jpg",
                    board
                )

                for row in range(N):

                    for col in range(N):

                        image = board[
                            row * cell:(row + 1) * cell,
                            col * cell:(col + 1) * cell
                        ]

                        save_image(
                            OUTPUT_DIR /
                            f"cell_{row+1}_{col+1}.png",
                            image
                        )

                print("\nBoard scan completed")

                return board

    finally:

        camera.release()
        cv2.destroyAllWindows()


# ==========================================
# 4. Recognize board colors
# ==========================================

def recognize_regions(board, N):

    pixels = N * CELL_PIXELS

    board = cv2.resize(
        board,
        (pixels, pixels)
    )

    lab = cv2.cvtColor(
        board,
        cv2.COLOR_BGR2LAB
    )

    colors = np.zeros(
        (N, N, 3),
        dtype=float
    )

    margin = int(CELL_PIXELS * 0.30)

    for row in range(N):

        for col in range(N):

            x = col * CELL_PIXELS
            y = row * CELL_PIXELS

            center = lab[
                y + margin:
                y + CELL_PIXELS - margin,

                x + margin:
                x + CELL_PIXELS - margin
            ]

            colors[row, col] = np.median(
                center.reshape(-1, 3),
                axis=0
            )

    regions = [
        [0 for _ in range(N)]
        for _ in range(N)
    ]

    region_id = 0

    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    for sr in range(N):

        for sc in range(N):

            if regions[sr][sc] != 0:
                continue

            region_id += 1

            regions[sr][sc] = region_id

            queue = deque([(sr, sc)])

            while queue:

                row, col = queue.popleft()

                for dr, dc in directions:

                    nr = row + dr
                    nc = col + dc

                    if not (
                        0 <= nr < N
                        and 0 <= nc < N
                    ):
                        continue

                    if regions[nr][nc] != 0:
                        continue

                    distance = np.linalg.norm(
                        colors[row, col]
                        - colors[nr, nc]
                    )

                    if distance <= COLOR_THRESHOLD:

                        regions[nr][nc] = region_id

                        queue.append((nr, nc))

    print("\nRecognized regions:")

    for row in regions:

        print(
            " ".join(
                f"{value:2d}"
                for value in row
            )
        )

    print("Region count:", region_id)

    debug = board.copy()

    for row in range(N):

        for col in range(N):

            x = col * CELL_PIXELS
            y = row * CELL_PIXELS

            cv2.rectangle(
                debug,
                (x, y),
                (
                    x + CELL_PIXELS - 1,
                    y + CELL_PIXELS - 1
                ),
                (60, 60, 60),
                1
            )

            text = str(regions[row][col])

            cv2.putText(
                debug,
                text,
                (x + 8, y + 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 0),
                3
            )

            cv2.putText(
                debug,
                text,
                (x + 8, y + 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                1
            )

    save_image(
        OUTPUT_DIR / "recognized_regions.png",
        debug
    )

    cv2.imshow(
        "Recognized Regions",
        debug
    )

    cv2.waitKey(0)
    cv2.destroyAllWindows()

    if region_id != N:

        raise RuntimeError(
            f"Expected {N} regions, "
            f"but detected {region_id}"
        )

    answer = input(
        "Are all regions correct? Type YES: "
    )

    if answer.strip().upper() != "YES":
        raise RuntimeError(
            "Region verification failed"
        )

    return board, regions


# ==========================================
# 5. Read existing cats
# ==========================================

def read_existing_cats(N):

    print("\nExisting cats on the board")
    print("Example: 1,3 4,6")
    print("If none, enter NONE")

    text = input(
        "Existing cats: "
    ).strip()

    if text.upper() == "NONE":
        return set()

    cats = set()

    for item in text.split():

        parts = item.split(",")

        if len(parts) != 2:
            raise ValueError(
                "Use row,col format"
            )

        row = int(parts[0]) - 1
        col = int(parts[1]) - 1

        if not (
            0 <= row < N
            and 0 <= col < N
        ):
            raise ValueError(
                "Existing cat outside board"
            )

        cats.add((row, col))

    if not cats:
        raise ValueError(
            "Enter NONE or existing cats"
        )

    return cats


# ==========================================
# 6. Solve Meowdoku
# ==========================================

def solve_board(regions, existing_cats):

    answers = solve_meowdoku(regions)

    valid_answers = []

    for answer in answers:

        if not check_solution(
            regions, answer
        ):
            continue

        if not existing_cats.issubset(
            set(answer)
        ):
            continue

        valid_answers.append(answer)

    print(
        "\nValid solutions:",
        len(valid_answers)
    )

    if not valid_answers:

        raise RuntimeError(
            "No valid solution"
        )

    if len(valid_answers) != 1:

        raise RuntimeError(
            "Multiple solutions detected. "
            "Check regions and existing cats."
        )

    answer = valid_answers[0]

    print("\nSolution:")

    for row, col in answer:

        print(
            f"Row {row+1}, "
            f"Col {col+1}"
        )

    return answer


# ==========================================
# 7. Draw solution
# ==========================================

def draw_solution(
    board,
    answer,
    existing_cats
):

    result = board.copy()

    for row, col in answer:

        x = (
            col * CELL_PIXELS
            + CELL_PIXELS // 2
        )

        y = (
            row * CELL_PIXELS
            + CELL_PIXELS // 2
        )

        if (row, col) in existing_cats:
            color = (0, 255, 0)
        else:
            color = (0, 0, 255)

        cv2.circle(
            result,
            (x, y),
            20,
            color,
            3
        )

        cv2.circle(
            result,
            (x, y),
            4,
            color,
            -1
        )

    save_image(
        OUTPUT_DIR / "solution.png",
        result
    )

    cv2.imshow(
        "Meowdoku Solution",
        result
    )

    cv2.waitKey(0)
    cv2.destroyAllWindows()

    answer = input(
        "Is the solution correct? Type YES: "
    )

    if answer.strip().upper() != "YES":

        raise RuntimeError(
            "Solution not confirmed"
        )


# ==========================================
# 8. Read robot calibration
# ==========================================

def read_calibration(require_original_setup=False):

    config = load_calibration()

    expected = {"A": [177.7872,32.5565,-14.4574], "B": [178.4626,-28.0433,-14.4587], "C": [116.2714,31.4761,-14.4563], "D": [114.0023,-29.5557,-14.4597], "hover_z": -9.45, "r": 8.9675}
    if require_original_setup and any(config.get(k) != v for k,v in expected.items()):
        raise ValueError("Live execution is locked to the original calibration and route; revalidate the entire physical setup before adapting the controller")
    hover_z = float(config["hover_z"])
    r = float(config["r"])

    if not all(
        math.isfinite(v)
        for v in [hover_z, r]
    ):

        raise ValueError(
            "Invalid hover Z or R"
        )

    print("\n===== Calibration =====")

    for name in ("A", "B", "C", "D"):

        x, y, z = config[name]

        print(
            f"{name}: "
            f"X={x:.4f}, "
            f"Y={y:.4f}, "
            f"Z={z:.4f}"
        )

    print(f"Hover Z = {hover_z:.4f}")
    print(f"R = {r:.4f}")

    if hover_z <= max(
        config[name][2]
        for name in ("A", "B", "C", "D")
    ):

        raise ValueError(
            "Hover Z is below contact height"
        )

    return config


# ==========================================
# 9. Calculate all cell coordinates
# ==========================================

def calculate_coordinates(
    N,
    config,
    answer,
    existing_cats
):

    targets = []

    answer_set = set(answer)

    print("\n===== Answer coordinates =====")

    for row in range(N):

        for col in range(N):

            x, y, z = cell_to_robot(
                row,
                col,
                N,
                config
            )

            is_answer = (
                row, col
            ) in answer_set

            already_cat = (
                row, col
            ) in existing_cats

            target = {
                "row": row + 1,
                "col": col + 1,
                "x": x,
                "y": y,
                "z": z,
                "r": float(config["r"]),
                "hover_z": float(
                    config["hover_z"]
                ),
                "is_answer": is_answer,
                "existing_cat": already_cat,
                "planned_taps": (
                    1
                    if is_answer
                    and not already_cat
                    else 0
                )
            }

            targets.append(target)

            if is_answer:

                print(
                    f"Row {row+1}, "
                    f"Col {col+1}: "
                    f"X={x:.4f}, "
                    f"Y={y:.4f}, "
                    f"Z={z:.4f}, "
                    f"R={config['r']:.4f}, "
                    f"Taps={target['planned_taps']}"
                )

    return targets


# ==========================================
# 10. Save calculation results
# ==========================================

def save_results(
    N,
    regions,
    answer,
    existing_cats,
    config,
    targets
):

    data = {

        "created_at": (
            datetime.now().isoformat()
        ),

        "N": N,

        "regions": regions,

        "cats": [
            [row, col]
            for row, col in answer
        ],

        "existing_cats": [
            [row, col]
            for row, col in sorted(
                existing_cats
            )
        ],

        "calibration": config,

        "targets": [
            target
            for target in targets
            if target["is_answer"]
        ],

        "motion_verified": False
    }

    json_path = (
        OUTPUT_DIR / "solution.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=4
        )

    csv_path = (
        OUTPUT_DIR / "robot_targets.csv"
    )

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "row",
                "col",
                "x",
                "y",
                "z",
                "r",
                "hover_z",
                "is_answer",
                "existing_cat",
                "planned_taps"
            ]
        )

        writer.writeheader()
        writer.writerows(targets)

    print("\nResults saved")
    print(json_path)
    print(csv_path)


# ==========================================
# 11. Read DOBOT position and alarms
# ==========================================

def tap_answers(targets):
    import DobotDllType as dType

    pending = [t for t in targets if t["planned_taps"] == 1]
    if not pending:
        print("No new cats to place")
        return
    api = dType.load()
    if dType.ConnectDobot(api, "", 115200)[0] != 0:
        raise RuntimeError("Connection failed")
    active = False

    def pose():
        raw, length = dType.GetAlarmsState(api)
        if not 0 < length <= len(raw) or any(raw[:length]):
            raise RuntimeError("Alarm or invalid alarm data")
        values = dType.GetPose(api)[:4]
        if len(values) != 4 or not all(math.isfinite(v) for v in values):
            raise RuntimeError("Invalid pose")
        return values

    def move(mode, x, y, z, r, tolerance=0.2):
        pose()
        dType.SetQueuedCmdStopExec(api)
        dType.SetQueuedCmdClear(api)
        index = dType.SetPTPCmd(api, mode, x, y, z, r, isQueued=1)[0]
        dType.SetQueuedCmdStartExec(api)
        deadline = time.monotonic() + 60
        stable = 0
        while time.monotonic() < deadline:
            actual = pose()
            error = math.dist(actual[:3], [x, y, z])
            done = dType.GetQueuedCmdCurrentIndex(api)[0] >= index
            stable = stable + 1 if done and error <= tolerance else 0
            if stable >= 3:
                dType.SetQueuedCmdStopExec(api)
                return
            time.sleep(0.1)
        raise TimeoutError("Movement timeout")

    try:
        start = pose()
        hover = pending[0]["hover_z"]
        r = start[3]
        home = (206.6326, 0.0, 135.0241)
        route = [(206.5990, 0.0, 12.2979), (152.0244, -0.3360, -6.9492), (152.0247, -0.3360, hover)]
        print("Current pose:", start)
        if math.dist(start[:3], home) > 0.5:
            raise RuntimeError("Use Studio to HOME before starting")
        if input("Board unchanged, empty workspace, verified paths and physical stop ready? Type YES: ").strip().upper() != "YES":
            return
        active = True
        dType.SetQueuedCmdStopExec(api)
        dType.SetQueuedCmdClear(api)
        dType.SetPTPJointParams(api, 20,20,20,20,20,20,20,20,isQueued=0)
        dType.SetPTPCoordinateParams(api,20,20,20,20,isQueued=0)
        dType.SetPTPCommonParams(api,5,5,isQueued=0)
        linear = dType.PTPMode.PTPMOVLXYZMode
        def route_move(point):
            print("Next route point:", point)
            if input("Clear path and ready for slow move? Type YES: ").strip().upper() != "YES":
                raise RuntimeError("Route cancelled; no automatic return")
            move(linear, *point, r)

        for point in route:
            route_move(point)
        for i, t in enumerate(pending):
            x,y,z = t["x"],t["y"],t["z"]
            print(f"Cell {i+1}/{len(pending)}: row {t['row']}, col {t['col']}")
            # Keep the tip at the verified hover plane during travel.
            move(linear,x,y,hover,r)
            for _ in range(1):
                move(linear,x,y,z,r,0.1)
                time.sleep(0.1)
                move(linear,x,y,hover,r)
                time.sleep(0.1)
            if i == 0:
                if input("First cell: one correct touch, no pressure or collision? Type YES: ").strip().upper() != "YES":
                    raise RuntimeError("First cell not verified; rescan before retrying")
        print("All planned tap motions completed; check game result")
        for point in [route[-1], route[1], route[0], home]:
            route_move(point)
        print("HOME reached")
    except BaseException:
        if active:
            dType.SetQueuedCmdForceStopExec(api)
        raise
    finally:
        if active:
            dType.SetQueuedCmdStopExec(api)
            dType.SetQueuedCmdClear(api)
        dType.DisconnectDobot(api)


def main():
    parser = argparse.ArgumentParser(description="Meowdoku scan, solve and robot target planner")
    parser.add_argument("--camera", type=int, default=CAMERA_ID,
                        help="Windows USB camera device index (default: 1)")
    parser.add_argument("--execute", action="store_true",
                        help="Enable real arm movement ONLY for the rechecked original setup")
    args = parser.parse_args()

    os.chdir(BASE_DIR)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 45)
    print("MEOWDOKU ROBOT SYSTEM")
    print("=" * 45)

    N = int(
        input(
            "Board size (8/9/10): "
        )
    )

    if N not in (8, 9, 10):

        raise ValueError(
            "Board size must be 8, 9 or 10"
        )

    # Remove previous output files
    for pattern in (
        "board.jpg",
        "recognized_regions.png",
        "solution.png",
        "solution.json",
        "robot_targets.csv",
        "cell_*.png"
    ):

        for path in OUTPUT_DIR.glob(
            pattern
        ):

            path.unlink()

    # Step 1: Scan
    board = scan_board(N, args.camera)

    if board is None:

        print("Scan cancelled")
        return

    # Step 2: Recognize
    board, regions = recognize_regions(
        board,
        N
    )

    # Step 3: Existing cats
    existing_cats = read_existing_cats(N)

    # Step 4: Solve
    answer = solve_board(
        regions,
        existing_cats
    )

    # Step 5: Display solution
    draw_solution(
        board,
        answer,
        existing_cats
    )

    # Step 6: Calibration
    config = read_calibration(require_original_setup=args.execute)

    # Step 7: Coordinate calculation
    targets = calculate_coordinates(
        N,
        config,
        answer,
        existing_cats
    )

    # Step 8: Save results
    save_results(
        N,
        regions,
        answer,
        existing_cats,
        config,
        targets
    )

    if args.execute:
        tap_answers(targets)
    else:
        print("Preview complete. Robot was not connected or moved.")
        print("Live operation requires --execute and the original verified setup.")


if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("\nProgram cancelled")

    except Exception as e:

        print("\nERROR:", e)
        raise SystemExit(1)

    finally:

        cv2.destroyAllWindows()
