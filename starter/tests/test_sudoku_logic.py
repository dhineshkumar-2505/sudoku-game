import sudoku_logic


def test_create_empty_board_returns_9x9_all_zeros():
    board = sudoku_logic.create_empty_board()
    assert len(board) == sudoku_logic.SIZE
    assert all(len(row) == sudoku_logic.SIZE for row in board)
    assert all(cell == sudoku_logic.EMPTY for row in board for cell in row)


def test_generate_puzzle_shapes_and_clue_count():
    clues = 35
    puzzle, solution = sudoku_logic.generate_puzzle(clues)

    assert len(puzzle) == sudoku_logic.SIZE
    assert len(solution) == sudoku_logic.SIZE
    assert all(len(row) == sudoku_logic.SIZE for row in puzzle)
    assert all(len(row) == sudoku_logic.SIZE for row in solution)

    filled_cells = sum(1 for row in puzzle for cell in row if cell != sudoku_logic.EMPTY)
    assert filled_cells == clues


def test_solution_is_valid_complete_sudoku_grid():
    _, solution = sudoku_logic.generate_puzzle(35)
    expected = set(range(1, sudoku_logic.SIZE + 1))

    for row in solution:
        assert set(row) == expected

    for col in range(sudoku_logic.SIZE):
        assert set(solution[row][col] for row in range(sudoku_logic.SIZE)) == expected

    for start_row in range(0, sudoku_logic.SIZE, 3):
        for start_col in range(0, sudoku_logic.SIZE, 3):
            box = [
                solution[r][c]
                for r in range(start_row, start_row + 3)
                for c in range(start_col, start_col + 3)
            ]
            assert set(box) == expected


def test_generated_puzzle_has_exactly_one_solution():
    puzzle, _ = sudoku_logic.generate_puzzle(35)
    puzzle_copy = sudoku_logic.deep_copy(puzzle)
    assert sudoku_logic.count_solutions(puzzle_copy, limit=2) == 1


def test_higher_clues_create_easier_puzzles_with_unique_solution():
    easy_clues = 45
    medium_clues = 35
    hard_clues = 28

    easy_puzzle, _ = sudoku_logic.generate_puzzle(easy_clues)
    medium_puzzle, _ = sudoku_logic.generate_puzzle(medium_clues)
    hard_puzzle, _ = sudoku_logic.generate_puzzle(hard_clues)

    easy_prefilled = sum(1 for row in easy_puzzle for cell in row if cell != sudoku_logic.EMPTY)
    medium_prefilled = sum(1 for row in medium_puzzle for cell in row if cell != sudoku_logic.EMPTY)
    hard_prefilled = sum(1 for row in hard_puzzle for cell in row if cell != sudoku_logic.EMPTY)

    assert easy_prefilled == easy_clues
    assert medium_prefilled == medium_clues
    assert hard_prefilled == hard_clues
    assert easy_prefilled > medium_prefilled > hard_prefilled

    assert sudoku_logic.count_solutions(sudoku_logic.deep_copy(easy_puzzle), limit=2) == 1
    assert sudoku_logic.count_solutions(sudoku_logic.deep_copy(medium_puzzle), limit=2) == 1
    assert sudoku_logic.count_solutions(sudoku_logic.deep_copy(hard_puzzle), limit=2) == 1


def test_violates_sudoku_rules_detects_row_conflict():
    board = sudoku_logic.create_empty_board()
    board[0][0] = 5
    board[0][3] = 5
    assert sudoku_logic.violates_sudoku_rules(board, 0, 3, 5) is True


def test_violates_sudoku_rules_detects_column_conflict():
    board = sudoku_logic.create_empty_board()
    board[0][4] = 7
    board[5][4] = 7
    assert sudoku_logic.violates_sudoku_rules(board, 5, 4, 7) is True


def test_violates_sudoku_rules_detects_box_conflict():
    board = sudoku_logic.create_empty_board()
    board[0][0] = 9
    board[2][2] = 9
    assert sudoku_logic.violates_sudoku_rules(board, 2, 2, 9) is True


def test_violates_sudoku_rules_allows_non_conflicting_move():
    board = sudoku_logic.create_empty_board()
    board[0][0] = 1
    board[1][1] = 2
    board[2][2] = 3
    board[4][4] = 4
    assert sudoku_logic.violates_sudoku_rules(board, 3, 3, 5) is False
