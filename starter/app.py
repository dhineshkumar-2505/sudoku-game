from flask import Flask, render_template, jsonify, request
import random
import time
import sudoku_logic

app = Flask(__name__)

DIFFICULTY_CLUES = {
    'easy': 45,
    'medium': 35,
    'hard': 28
}

# Keep a simple in-memory store for current puzzle and solution
CURRENT = {
    'puzzle': None,
    'solution': None,
    'hint_count': 0,
    'started_at': None,
    'final_elapsed_seconds': None,
    'timer_running': False,
}


def resolve_clues():
    difficulty = request.args.get('difficulty', '').lower()
    if difficulty in DIFFICULTY_CLUES:
        return DIFFICULTY_CLUES[difficulty]
    return int(request.args.get('clues', 35))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/new')
def new_game():
    clues = resolve_clues()
    puzzle, solution = sudoku_logic.generate_puzzle(clues)
    CURRENT['puzzle'] = puzzle
    CURRENT['solution'] = solution
    CURRENT['hint_count'] = 0
    CURRENT['started_at'] = time.time()
    CURRENT['final_elapsed_seconds'] = None
    CURRENT['timer_running'] = True
    return jsonify({'puzzle': puzzle, 'hint_count': CURRENT['hint_count']})


def is_valid_board(board):
    return (
        isinstance(board, list)
        and len(board) == sudoku_logic.SIZE
        and all(isinstance(board_row, list) and len(board_row) == sudoku_logic.SIZE for board_row in board)
    )


def current_elapsed_seconds():
    if CURRENT.get('started_at') is None:
        return 0
    if not CURRENT.get('timer_running') and CURRENT.get('final_elapsed_seconds') is not None:
        return CURRENT['final_elapsed_seconds']
    elapsed = time.time() - CURRENT['started_at']
    return int(max(0, elapsed))

@app.route('/check', methods=['POST'])
def check_solution():
    data = request.json
    board = data.get('board')
    solution = CURRENT.get('solution')
    puzzle = CURRENT.get('puzzle')
    if solution is None:
        return jsonify({'error': 'No game in progress'}), 400

    incorrect = []
    solved = True
    for i in range(sudoku_logic.SIZE):
        for j in range(sudoku_logic.SIZE):
            is_editable = puzzle[i][j] == sudoku_logic.EMPTY
            if not is_editable:
                continue

            if board[i][j] == sudoku_logic.EMPTY:
                solved = False
                continue

            if board[i][j] != solution[i][j]:
                incorrect.append([i, j])
                solved = False

    if solved and CURRENT.get('timer_running'):
        CURRENT['final_elapsed_seconds'] = current_elapsed_seconds()
        CURRENT['timer_running'] = False

    return jsonify({
        'incorrect': incorrect,
        'solved': solved,
        'elapsed_seconds': current_elapsed_seconds(),
    })


@app.route('/validate-move', methods=['POST'])
def validate_move():
    if CURRENT.get('solution') is None or CURRENT.get('puzzle') is None:
        return jsonify({'error': 'No game in progress'}), 400

    data = request.get_json(silent=True) or {}
    board = data.get('board')
    row = data.get('row')
    col = data.get('col')
    value = data.get('value')

    if (
        not is_valid_board(board)
        or not isinstance(row, int)
        or not isinstance(col, int)
        or not isinstance(value, int)
        or row < 0
        or row >= sudoku_logic.SIZE
        or col < 0
        or col >= sudoku_logic.SIZE
        or value < 1
        or value > sudoku_logic.SIZE
    ):
        return jsonify({'error': 'Invalid move payload'}), 400

    locked = CURRENT['puzzle'][row][col] != sudoku_logic.EMPTY
    solution_conflict = value != CURRENT['solution'][row][col]
    rules_conflict = sudoku_logic.violates_sudoku_rules(board, row, col, value)
    valid = (not locked) and (not solution_conflict) and (not rules_conflict)

    return jsonify({
        'valid': valid,
        'locked': locked,
        'solution_conflict': solution_conflict,
        'rules_conflict': rules_conflict
    })


@app.route('/hint', methods=['POST'])
def give_hint():
    if CURRENT.get('solution') is None or CURRENT.get('puzzle') is None:
        return jsonify({'error': 'No game in progress'}), 400

    data = request.get_json(silent=True) or {}
    board = data.get('board')
    if not is_valid_board(board):
        return jsonify({'error': 'Invalid board payload'}), 400

    candidates = []
    for row in range(sudoku_logic.SIZE):
        for col in range(sudoku_logic.SIZE):
            is_editable = CURRENT['puzzle'][row][col] == sudoku_logic.EMPTY
            is_currently_empty = board[row][col] == sudoku_logic.EMPTY
            if is_editable and is_currently_empty:
                candidates.append((row, col))

    if not candidates:
        return jsonify({
            'hint_applied': False,
            'hint_count': CURRENT['hint_count'],
            'message': 'No empty editable cells available'
        })

    row, col = random.choice(candidates)
    value = CURRENT['solution'][row][col]
    CURRENT['puzzle'][row][col] = value
    CURRENT['hint_count'] += 1

    return jsonify({
        'hint_applied': True,
        'row': row,
        'col': col,
        'value': value,
        'hint_count': CURRENT['hint_count']
    })

if __name__ == '__main__':
    app.run(debug=True)