# Sudoku Project Instructions

## Project Goal
Refactor the existing legacy Python Flask Sudoku application into a clean,
maintainable, responsive Sudoku game while preserving existing functionality.

## Technology
- Python
- Flask
- HTML
- CSS
- JavaScript
- Browser localStorage for persistent Top 10 scores

## Code Quality
- Prefer clean, readable, modular, and reusable code.
- Keep responsibilities separated between Flask routes, Sudoku logic,
  frontend JavaScript, HTML templates, and CSS.
- Avoid unnecessary duplication.
- Use meaningful variable and function names.
- Add comments only where they improve understanding.
- Use consistent error handling.
- Do not make unrelated changes.

## Sudoku Requirements
- Generate valid Sudoku puzzles.
- Every generated puzzle must have exactly one unique solution.
- Support Easy, Medium, and Hard difficulty levels.
- Difficulty must change the number of prefilled cells.
- Prefilled cells must remain locked.
- Detect invalid user entries.
- Provide immediate visual feedback for invalid moves.
- Detect successful puzzle completion.

## Game Features
- Hint button fills one correct empty cell and locks it.
- Check button highlights incorrect entries.
- Timer tracks the player's solving time.
- Completed games can be added to a Top 10 scoreboard.
- Top 10 stores player name, time, difficulty, and hints.
- Top 10 data persists using browser localStorage.
- Provide a light/dark mode toggle.

## UI Requirements
- Responsive on desktop and mobile.
- Use alternating visual colors for the 3x3 Sudoku blocks.
- Keep controls and text readable in both light and dark modes.
- Avoid layout shifts when displaying validation feedback.

## Testing
- Do not remove or weaken existing tests.
- Run tests after refactoring or adding major functionality.
- Add tests for important new functionality where appropriate.

## GitHub Copilot Usage
- Explain significant suggestions before applying them when useful.
- Review Copilot-generated code rather than accepting suggestions blindly.
- Reject or modify suggestions that do not fit the project requirements.
- Keep changes focused on the current task.
- Do not rewrite unrelated parts of the application.