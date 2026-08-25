import copy
import random

SIZE = 9
EMPTY = 0

def deep_copy(board):
    return copy.deepcopy(board)

def create_empty_board():
    return [[EMPTY for _ in range(SIZE)] for _ in range(SIZE)]

def is_safe(board, row, col, num):
    # Check row and column
    for x in range(SIZE):
        if board[row][x] == num or board[x][col] == num:
            return False
    # Check 3x3 box
    start_row = row - row % 3
    start_col = col - col % 3
    for i in range(3):
        for j in range(3):
            if board[start_row + i][start_col + j] == num:
                return False
    return True


def violates_sudoku_rules(board, row, col, value):
    if value == EMPTY:
        return False

    for current_col in range(SIZE):
        if current_col != col and board[row][current_col] == value:
            return True

    for current_row in range(SIZE):
        if current_row != row and board[current_row][col] == value:
            return True

    start_row = row - row % 3
    start_col = col - col % 3
    for i in range(3):
        for j in range(3):
            check_row = start_row + i
            check_col = start_col + j
            if (check_row != row or check_col != col) and board[check_row][check_col] == value:
                return True

    return False

def fill_board(board):
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] == EMPTY:
                possible = list(range(1, SIZE + 1))
                random.shuffle(possible)
                for candidate in possible:
                    if is_safe(board, row, col, candidate):
                        board[row][col] = candidate
                        if fill_board(board):
                            return True
                        board[row][col] = EMPTY
                return False
    return True

def find_empty_cell(board):
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] == EMPTY:
                return row, col
    return None


def count_solutions(board, limit=2):
    empty_cell = find_empty_cell(board)
    if empty_cell is None:
        return 1

    row, col = empty_cell
    solution_count = 0
    for candidate in range(1, SIZE + 1):
        if is_safe(board, row, col, candidate):
            board[row][col] = candidate
            solution_count += count_solutions(board, limit - solution_count)
            board[row][col] = EMPTY
            if solution_count >= limit:
                return solution_count
    return solution_count


def remove_cells_uniquely(board, clues):
    removals_needed = SIZE * SIZE - clues
    positions = [(row, col) for row in range(SIZE) for col in range(SIZE)]
    random.shuffle(positions)

    removals = 0
    for row, col in positions:
        if removals >= removals_needed:
            break

        original_value = board[row][col]
        board[row][col] = EMPTY
        if count_solutions(board, limit=2) == 1:
            removals += 1
        else:
            board[row][col] = original_value

    return removals == removals_needed

def generate_puzzle(clues=35):
    while True:
        board = create_empty_board()
        fill_board(board)
        solution = deep_copy(board)
        puzzle = deep_copy(board)
        if remove_cells_uniquely(puzzle, clues):
            return puzzle, solution
