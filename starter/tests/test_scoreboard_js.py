import json
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest


def run_scoreboard_js(assertions):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for scoreboard JavaScript tests")

    script_path = Path(__file__).resolve().parents[1] / "static" / "main.js"
    runner = f"""
        const assert = require('assert');
        const fs = require('fs');
        const vm = require('vm');

        const code = fs.readFileSync({json.dumps(str(script_path))}, 'utf8');
        const bodyClasses = new Set();
        const themeThumb = {{
          innerText: '',
        }};
        const themeToggle = {{
          attributes: {{}},
          innerText: '',
          setAttribute(name, value) {{
            this.attributes[name] = String(value);
          }},
          querySelector(selector) {{
            return selector === '.theme-toggle-thumb' ? themeThumb : null;
          }},
        }};
        const sandbox = {{
          console: {{ warn() {{}} }},
          window: {{ addEventListener() {{}} }},
          document: {{
            body: {{
              classList: {{
                toggle(name, enabled) {{
                  if (enabled) {{
                    bodyClasses.add(name);
                  }} else {{
                    bodyClasses.delete(name);
                  }}
                }},
                contains(name) {{
                  return bodyClasses.has(name);
                }},
              }},
            }},
            themeToggle,
            themeThumb,
            getElementById(id) {{
              return id === 'theme-toggle' ? themeToggle : null;
            }},
          }},
          setInterval() {{ return 1; }},
          clearInterval() {{}},
          fetch() {{}},
        }};

        vm.createContext(sandbox);
        vm.runInContext(
          code + `
            globalThis.__scoreboard = {{
              SCORE_STORAGE_KEY,
              THEME_STORAGE_KEY,
              getCellToneClass,
              getCellBaseClass,
              normalizeTheme,
              loadTheme,
              saveTheme,
              applyTheme,
              toggleTheme,
              scoreIsValid,
              normalizeScore,
              normalizeScores,
              sortScores,
              loadScores,
              saveScores,
              addScore,
              formatElapsedTime,
            }};
          `,
          sandbox
        );

        const api = sandbox.__scoreboard;
        function assertJsonEqual(actual, expected) {{
          assert.strictEqual(JSON.stringify(actual), JSON.stringify(expected));
        }}

        function createStorage(initialValue) {{
          const values = {{}};
          if (initialValue !== undefined) {{
            values[api.SCORE_STORAGE_KEY] = initialValue;
          }}
          return {{
            getItem(key) {{
              return Object.prototype.hasOwnProperty.call(values, key) ? values[key] : null;
            }},
            setItem(key, value) {{
              values[key] = String(value);
            }},
            storedScores() {{
              const raw = values[api.SCORE_STORAGE_KEY];
              return raw ? JSON.parse(raw) : [];
            }},
          }};
        }}

        {assertions}
    """
    subprocess.run([node, "-e", textwrap.dedent(runner)], check=True)


def test_scoreboard_sorts_fastest_first_with_hint_count_tiebreaker():
    run_scoreboard_js(
        """
        const originalScores = [
          { playerName: 'Tie more hints', elapsedSeconds: 30, difficulty: 'medium', hintCount: 4 },
          { playerName: 'Fast', elapsedSeconds: 12, difficulty: 'easy', hintCount: 3 },
          { playerName: 'Tie few hints', elapsedSeconds: 30, difficulty: 'hard', hintCount: 1 },
        ];

        const sorted = api.sortScores(originalScores);

        assertJsonEqual(
          sorted.map((score) => score.playerName),
          ['Fast', 'Tie few hints', 'Tie more hints']
        );
        assertJsonEqual(
          originalScores.map((score) => score.playerName),
          ['Tie more hints', 'Fast', 'Tie few hints']
        );
        """
    )


def test_scoreboard_limits_saved_scores_to_top_10():
    run_scoreboard_js(
        """
        const storage = createStorage();
        for (let seconds = 12; seconds >= 1; seconds -= 1) {
          const scores = api.addScore({
            playerName: `Player ${seconds}`,
            elapsedSeconds: seconds,
            difficulty: 'medium',
            hintCount: 0,
          }, storage);
          assert.ok(scores);
        }

        const loadedScores = api.loadScores(storage);

        assert.strictEqual(loadedScores.length, 10);
        assertJsonEqual(
          loadedScores.map((score) => score.elapsedSeconds),
          [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        );
        assertJsonEqual(storage.storedScores(), loadedScores);
        """
    )


def test_scoreboard_saves_required_score_data_to_localstorage():
    run_scoreboard_js(
        """
        const storage = createStorage();
        const scores = api.addScore({
          playerName: '  Ada  ',
          elapsedSeconds: 42.9,
          difficulty: ' hard ',
          hintCount: 3.8,
        }, storage);

        assertJsonEqual(scores, [{
          playerName: 'Ada',
          elapsedSeconds: 42,
          difficulty: 'hard',
          hintCount: 3,
        }]);
        assertJsonEqual(storage.storedScores(), scores);
        """
    )


def test_scoreboard_handles_missing_invalid_and_corrupt_localstorage():
    run_scoreboard_js(
        """
        assertJsonEqual(api.loadScores(createStorage()), []);
        assertJsonEqual(api.loadScores(createStorage('{bad json')), []);
        assertJsonEqual(api.loadScores(createStorage(JSON.stringify({ scores: [] }))), []);

        const mixedStorage = createStorage(JSON.stringify([
          { playerName: 'Valid', elapsedSeconds: 20, difficulty: 'easy', hintCount: 1 },
          { playerName: '', elapsedSeconds: 10, difficulty: 'easy', hintCount: 0 },
          { playerName: 'Invalid time', elapsedSeconds: -1, difficulty: 'hard', hintCount: 0 },
        ]));

        assertJsonEqual(api.loadScores(mixedStorage), [{
          playerName: 'Valid',
          elapsedSeconds: 20,
          difficulty: 'easy',
          hintCount: 1,
        }]);
        """
    )


def test_theme_choice_is_normalized_and_saved_to_localstorage():
    run_scoreboard_js(
        """
        const storage = createStorage();

        assert.strictEqual(api.loadTheme(storage), 'light');
        assert.strictEqual(api.saveTheme('dark', storage), true);
        assert.strictEqual(storage.getItem(api.THEME_STORAGE_KEY), 'dark');
        assert.strictEqual(api.loadTheme(storage), 'dark');

        assert.strictEqual(api.saveTheme('unexpected', storage), true);
        assert.strictEqual(storage.getItem(api.THEME_STORAGE_KEY), 'light');
        assert.strictEqual(api.loadTheme(storage), 'light');
        """
    )


def test_apply_theme_updates_icon_and_accessible_labels():
    run_scoreboard_js(
        """
        api.applyTheme('light');
        assert.strictEqual(sandbox.document.body.classList.contains('theme-dark'), false);
        assert.strictEqual(sandbox.document.themeThumb.innerText, '☀️');
        assert.strictEqual(sandbox.document.themeToggle.attributes['aria-pressed'], 'false');
        assert.strictEqual(sandbox.document.themeToggle.attributes['aria-label'], 'Switch to dark mode');
        assert.strictEqual(sandbox.document.themeToggle.attributes.title, 'Switch to dark mode');

        api.applyTheme('dark');
        assert.strictEqual(sandbox.document.body.classList.contains('theme-dark'), true);
        assert.strictEqual(sandbox.document.themeThumb.innerText, '🌙');
        assert.strictEqual(sandbox.document.themeToggle.attributes['aria-pressed'], 'true');
        assert.strictEqual(sandbox.document.themeToggle.attributes['aria-label'], 'Switch to light mode');
        assert.strictEqual(sandbox.document.themeToggle.attributes.title, 'Switch to light mode');
        """
    )


def test_sudoku_cells_get_alternating_3x3_block_classes():
    run_scoreboard_js(
        """
        assert.strictEqual(api.getCellToneClass(0, 0), 'block-tone-a');
        assert.strictEqual(api.getCellToneClass(0, 3), 'block-tone-b');
        assert.strictEqual(api.getCellToneClass(3, 0), 'block-tone-b');
        assert.strictEqual(api.getCellToneClass(3, 3), 'block-tone-a');
        assert.strictEqual(api.getCellBaseClass(8, 8), 'sudoku-cell block-tone-a');
        """
    )
