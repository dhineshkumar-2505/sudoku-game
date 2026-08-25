import app
from pathlib import Path


def build_wrong_board():
    return [[0 for _ in range(9)] for _ in range(9)]


def count_prefilled(board):
    return sum(1 for row in board for cell in row if cell != 0)


def deep_copy_board(board):
    return [row[:] for row in board]


def find_editable_cell(puzzle):
    for row in range(9):
        for col in range(9):
            if puzzle[row][col] == 0:
                return row, col
    return None


def find_prefilled_cell(puzzle):
    for row in range(9):
        for col in range(9):
            if puzzle[row][col] != 0:
                return row, col
    return None


def test_index_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Sudoku Game" in response.data
    assert b"Top 10 Scores" in response.data
    assert b"save-score" in response.data
    assert b"player-name" in response.data
    assert b"score-list" in response.data


def test_new_game_returns_9x9_puzzle_and_sets_solution(client):
    response = client.get("/new")
    assert response.status_code == 200

    payload = response.get_json()
    assert "puzzle" in payload
    assert payload["hint_count"] == 0
    puzzle = payload["puzzle"]
    assert len(puzzle) == 9
    assert all(len(row) == 9 for row in puzzle)
    assert all(0 <= cell <= 9 for row in puzzle for cell in row)

    assert app.CURRENT["puzzle"] is not None
    assert app.CURRENT["solution"] is not None
    assert app.CURRENT["hint_count"] == 0
    assert app.CURRENT["started_at"] is not None
    assert app.CURRENT["final_elapsed_seconds"] is None
    assert app.CURRENT["timer_running"] is True


def test_check_solution_without_game_returns_400(client):
    board = build_wrong_board()
    response = client.post("/check", json={"board": board})
    assert response.status_code == 400
    assert response.get_json() == {"error": "No game in progress"}


def test_check_solution_with_correct_board_has_no_incorrect_cells(client):
    client.get("/new")
    solution = app.CURRENT["solution"]

    response = client.post("/check", json={"board": solution})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["incorrect"] == []
    assert payload["solved"] is True
    assert payload["elapsed_seconds"] >= 0


def test_check_solution_identifies_incorrect_entries_without_flagging_empty_cells(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    board = deep_copy_board(puzzle)

    editable = find_editable_cell(puzzle)
    assert editable is not None
    row, col = editable
    wrong_value = next(candidate for candidate in range(1, 10) if candidate != solution[row][col])
    board[row][col] = wrong_value

    response = client.post("/check", json={"board": board})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["solved"] is False
    assert payload["incorrect"] == [[row, col]]
    assert payload["elapsed_seconds"] >= 0


def test_check_solution_incomplete_board_is_not_solved(client):
    client.get("/new")
    board = deep_copy_board(app.CURRENT["puzzle"])

    response = client.post("/check", json={"board": board})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["incorrect"] == []
    assert payload["solved"] is False
    assert payload["elapsed_seconds"] >= 0


def test_new_game_supports_difficulty_levels_with_ordered_clue_counts(client):
    easy = client.get("/new?difficulty=easy").get_json()["puzzle"]
    medium = client.get("/new?difficulty=medium").get_json()["puzzle"]
    hard = client.get("/new?difficulty=hard").get_json()["puzzle"]

    easy_prefilled = count_prefilled(easy)
    medium_prefilled = count_prefilled(medium)
    hard_prefilled = count_prefilled(hard)

    assert easy_prefilled == app.DIFFICULTY_CLUES["easy"]
    assert medium_prefilled == app.DIFFICULTY_CLUES["medium"]
    assert hard_prefilled == app.DIFFICULTY_CLUES["hard"]
    assert easy_prefilled > medium_prefilled > hard_prefilled


def test_validate_move_without_game_returns_400(client):
    payload = {"board": build_wrong_board(), "row": 0, "col": 0, "value": 1}
    response = client.post("/validate-move", json=payload)
    assert response.status_code == 400
    assert response.get_json() == {"error": "No game in progress"}


def test_validate_move_rejects_locked_cell(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    row, col = find_prefilled_cell(puzzle)
    board = deep_copy_board(puzzle)
    value = solution[row][col]
    board[row][col] = value

    response = client.post(
        "/validate-move",
        json={"board": board, "row": row, "col": col, "value": value},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["locked"] is True
    assert payload["valid"] is False


def test_validate_move_detects_solution_conflict(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    row, col = find_editable_cell(puzzle)
    board = deep_copy_board(puzzle)

    value = next(candidate for candidate in range(1, 10) if candidate != solution[row][col])
    board[row][col] = value
    response = client.post(
        "/validate-move",
        json={"board": board, "row": row, "col": col, "value": value},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["solution_conflict"] is True
    assert payload["valid"] is False


def test_validate_move_detects_rules_conflict(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    row, col = find_editable_cell(puzzle)
    board = deep_copy_board(puzzle)

    conflict_col = next(c for c in range(9) if c != col)
    board[row][conflict_col] = solution[row][col]
    board[row][col] = solution[row][col]

    response = client.post(
        "/validate-move",
        json={"board": board, "row": row, "col": col, "value": solution[row][col]},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["rules_conflict"] is True
    assert payload["valid"] is False


def test_validate_move_accepts_valid_editable_entry(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    row, col = find_editable_cell(puzzle)
    board = deep_copy_board(puzzle)
    value = solution[row][col]
    board[row][col] = value

    response = client.post(
        "/validate-move",
        json={"board": board, "row": row, "col": col, "value": value},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["locked"] is False
    assert payload["solution_conflict"] is False
    assert payload["rules_conflict"] is False
    assert payload["valid"] is True


def test_hint_fills_exactly_one_empty_cell_with_solution_value(client):
    client.get("/new")
    puzzle = app.CURRENT["puzzle"]
    solution = app.CURRENT["solution"]
    board = deep_copy_board(puzzle)

    empty_before = sum(1 for row in board for value in row if value == 0)
    response = client.post("/hint", json={"board": board})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["hint_applied"] is True

    row, col, value = payload["row"], payload["col"], payload["value"]
    assert board[row][col] == 0
    assert value == solution[row][col]
    assert app.CURRENT["puzzle"][row][col] == value

    empty_after = sum(1 for row_values in app.CURRENT["puzzle"] for cell in row_values if cell == 0)
    assert empty_after == empty_before - 1


def test_hint_marks_cell_locked_and_increments_hint_count(client):
    client.get("/new")
    board = deep_copy_board(app.CURRENT["puzzle"])

    hint_response = client.post("/hint", json={"board": board})
    hint_payload = hint_response.get_json()
    assert hint_payload["hint_applied"] is True
    assert hint_payload["hint_count"] == 1
    assert app.CURRENT["hint_count"] == 1

    row, col, value = hint_payload["row"], hint_payload["col"], hint_payload["value"]
    validate_response = client.post(
        "/validate-move",
        json={"board": app.CURRENT["puzzle"], "row": row, "col": col, "value": value},
    )
    assert validate_response.status_code == 200
    validate_payload = validate_response.get_json()
    assert validate_payload["locked"] is True
    assert validate_payload["valid"] is False


def test_new_game_resets_hint_count(client):
    client.get("/new")
    board = deep_copy_board(app.CURRENT["puzzle"])
    hint_response = client.post("/hint", json={"board": board})
    assert hint_response.status_code == 200
    assert hint_response.get_json()["hint_applied"] is True
    assert app.CURRENT["hint_count"] == 1

    new_game_response = client.get("/new")
    payload = new_game_response.get_json()
    assert payload["hint_count"] == 0
    assert app.CURRENT["hint_count"] == 0


def test_hint_does_nothing_when_no_editable_cells_remain(client):
    client.get("/new")
    solution_board = deep_copy_board(app.CURRENT["solution"])
    previous_hint_count = app.CURRENT["hint_count"]
    previous_puzzle = deep_copy_board(app.CURRENT["puzzle"])

    response = client.post("/hint", json={"board": solution_board})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["hint_applied"] is False
    assert payload["hint_count"] == previous_hint_count
    assert app.CURRENT["hint_count"] == previous_hint_count
    assert app.CURRENT["puzzle"] == previous_puzzle


def test_scoreboard_script_has_top10_sorting_and_localstorage_support():
    script_path = Path(__file__).resolve().parents[1] / "static" / "main.js"
    content = script_path.read_text(encoding="utf-8")

    assert "SCORE_STORAGE_KEY" in content
    assert "localStorage.getItem(SCORE_STORAGE_KEY)" in content
    assert "localStorage.setItem(SCORE_STORAGE_KEY" in content
    assert "sortScores" in content
    assert ".slice(0, 10)" in content
    assert "elapsedSeconds" in content
    assert "difficulty: currentDifficulty" in content
    assert "hintCount" in content


def test_new_game_resets_timer_state(client):
    client.get("/new")
    app.CURRENT["final_elapsed_seconds"] = 12
    app.CURRENT["timer_running"] = False
    app.CURRENT["started_at"] = 1000.0

    client.get("/new")
    assert app.CURRENT["timer_running"] is True
    assert app.CURRENT["final_elapsed_seconds"] is None
    assert app.CURRENT["started_at"] is not None
    assert app.CURRENT["started_at"] != 1000.0


def test_check_solution_stops_timer_when_solved_and_keeps_final_elapsed(client, monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr(app.time, "time", lambda: clock["now"])

    client.get("/new")
    solution = app.CURRENT["solution"]

    clock["now"] = 1015.4
    first_response = client.post("/check", json={"board": solution})
    first_payload = first_response.get_json()
    assert first_payload["solved"] is True
    assert first_payload["elapsed_seconds"] == 15
    assert app.CURRENT["timer_running"] is False
    assert app.CURRENT["final_elapsed_seconds"] == 15

    clock["now"] = 1030.0
    second_response = client.post("/check", json={"board": solution})
    second_payload = second_response.get_json()
    assert second_payload["solved"] is True
    assert second_payload["elapsed_seconds"] == 15
