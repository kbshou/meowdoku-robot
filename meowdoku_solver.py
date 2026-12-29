# meowdoku_solver.py
# 只處理 Meowdoku 遊戲規則，不包含攝影機、機械手臂與距離控制。

from typing import Any


def solve_meowdoku(regions: list[list[Any]]) -> list[list[tuple[int, int]]]:
    """
    regions：顏色區域矩陣，相同數字或文字代表同一顏色區域。

    回傳：
    所有合法答案。
    每個答案包含多個 (列, 行) 座標，座標從 0 開始。

    遊戲規則：
    1. 每一列恰好一隻貓。
    2. 每一行恰好一隻貓。
    3. 每個顏色區域恰好一隻貓。
    4. 兩隻貓不能上下、左右或斜角相鄰。
    """

    board_size = len(regions)

    if board_size == 0:
        raise ValueError("棋盤不能是空的")

    if any(len(row) != board_size for row in regions):
        raise ValueError("棋盤必須是正方形")

    region_names = {
        regions[row][col]
        for row in range(board_size)
        for col in range(board_size)
    }

    if len(region_names) != board_size:
        raise ValueError(
            f"{board_size}×{board_size} 棋盤必須有 "
            f"{board_size} 個顏色區域，目前有 {len(region_names)} 個"
        )

    solutions: list[list[tuple[int, int]]] = []
    current_cats: list[tuple[int, int]] = []

    used_columns: set[int] = set()
    used_regions: set[Any] = set()

    def backtrack(row: int) -> None:
        # 每一列都已經放置一隻貓，找到一組答案
        if row == board_size:
            solutions.append(current_cats.copy())
            return

        for col in range(board_size):
            region = regions[row][col]

            # 規則：每一行只能有一隻貓
            if col in used_columns:
                continue

            # 規則：每個顏色區域只能有一隻貓
            if region in used_regions:
                continue

            # 因為每列只會放一隻貓，
            # 只需檢查上一列的貓是否與目前位置相鄰
            if current_cats:
                previous_row, previous_col = current_cats[-1]

                # 上下相鄰或斜角相鄰
                if row - previous_row == 1 and abs(col - previous_col) <= 1:
                    continue

            # 暫時放置貓咪
            current_cats.append((row, col))
            used_columns.add(col)
            used_regions.add(region)

            # 處理下一列
            backtrack(row + 1)

            # 移除貓咪，測試其他位置
            current_cats.pop()
            used_columns.remove(col)
            used_regions.remove(region)

    backtrack(0)
    return solutions


def check_solution(
    regions: list[list[Any]],
    cats: list[tuple[int, int]]
) -> bool:
    """檢查指定的貓咪位置是否符合全部遊戲規則。"""

    board_size = len(regions)

    # 必須放置 N 隻貓
    if len(cats) != board_size:
        return False

    # 座標不得超出棋盤
    for row, col in cats:
        if not (0 <= row < board_size and 0 <= col < board_size):
            return False

    rows = [row for row, col in cats]
    columns = [col for row, col in cats]
    cat_regions = [regions[row][col] for row, col in cats]

    # 每列恰好一隻貓
    if len(set(rows)) != board_size:
        return False

    # 每行恰好一隻貓
    if len(set(columns)) != board_size:
        return False

    # 每個顏色區域恰好一隻貓
    if len(set(cat_regions)) != board_size:
        return False

    # 任意兩隻貓不能上下、左右或斜角相鄰
    for first in range(len(cats)):
        row1, col1 = cats[first]

        for second in range(first + 1, len(cats)):
            row2, col2 = cats[second]

            row_distance = abs(row1 - row2)
            col_distance = abs(col1 - col2)

            if row_distance <= 1 and col_distance <= 1:
                return False

    return True


def print_solution(
    regions: list[list[Any]],
    cats: list[tuple[int, int]]
) -> None:
    """以棋盤形式顯示答案。"""

    board_size = len(regions)
    cat_positions = set(cats)

    for row in range(board_size):
        for col in range(board_size):
            if (row, col) in cat_positions:
                print("🐱", end=" ")
            else:
                print("·", end=" ")
        print()


if __name__ == "__main__":
    # 範例棋盤：
    # 相同數字代表相同顏色區域。
    # 棋盤大小可以自行更改，不限定9×9。

    regions = [
        [1, 1, 1, 2],
        [1, 3, 2, 2],
        [3, 3, 4, 2],
        [3, 4, 4, 4],
    ]

    answers = solve_meowdoku(regions)

    print(f"共找到 {len(answers)} 組合法答案")

    for number, answer in enumerate(answers, start=1):
        print(f"\n第 {number} 組答案：")

        # 顯示人類習慣的座標，從1開始
        print([
            (row + 1, col + 1)
            for row, col in answer
        ])

        print_solution(regions, answer)

        print(
            "規則檢查：",
            check_solution(regions, answer)
        )