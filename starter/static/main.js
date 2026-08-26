// Client-side rendering and interaction for the Flask-backed Sudoku
const SIZE = 9;
const SCORE_STORAGE_KEY = 'sudoku_top10_scores';
const THEME_STORAGE_KEY = 'sudoku_theme';
let puzzle = [];
let hintCount = 0;
let elapsedSeconds = 0;
let timerIntervalId = null;
let currentDifficulty = 'medium';
let gameCompleted = false;
let scoreSavedForGame = false;

function getCellToneClass(row, col) {
  const blockRow = Math.floor(row / 3);
  const blockCol = Math.floor(col / 3);
  return (blockRow + blockCol) % 2 === 0 ? 'block-tone-a' : 'block-tone-b';
}

function getCellBaseClass(row, col) {
  return `sudoku-cell ${getCellToneClass(row, col)}`;
}

function createBoardElement() {
  const boardDiv = document.getElementById('sudoku-board');
  boardDiv.innerHTML = '';
  for (let i = 0; i < SIZE; i++) {
    const rowDiv = document.createElement('div');
    rowDiv.className = 'sudoku-row';
    for (let j = 0; j < SIZE; j++) {
      const input = document.createElement('input');
      input.type = 'text';
      input.maxLength = 1;
      input.className = getCellBaseClass(i, j);
      input.dataset.row = i;
      input.dataset.col = j;
      input.addEventListener('input', (e) => {
        const val = e.target.value.replace(/[^1-9]/g, '');
        e.target.value = val;
        validateMove(e.target);
      });
      rowDiv.appendChild(input);
    }
    boardDiv.appendChild(rowDiv);
  }
}

function getCurrentBoardFromInputs() {
  const boardDiv = document.getElementById('sudoku-board');
  const inputs = boardDiv.getElementsByTagName('input');
  if (inputs.length !== SIZE * SIZE) {
    return null;
  }
  const board = [];
  for (let i = 0; i < SIZE; i++) {
    board[i] = [];
    for (let j = 0; j < SIZE; j++) {
      const idx = i * SIZE + j;
      const val = inputs[idx].value;
      board[i][j] = val ? parseInt(val, 10) : 0;
    }
  }
  return board;
}

async function validateMove(input) {
  if (input.disabled) {
    return;
  }

  if (!input.value) {
    input.classList.remove('live-invalid');
    return;
  }

  const row = parseInt(input.dataset.row, 10);
  const col = parseInt(input.dataset.col, 10);
  const value = parseInt(input.value, 10);
  const board = getCurrentBoardFromInputs();

  const res = await fetch('/validate-move', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({board, row, col, value})
  });
  if (!res.ok) {
    return;
  }

  const data = await res.json();
  input.classList.toggle('live-invalid', !data.valid);
}

function renderPuzzle(puz) {
  puzzle = puz;
  createBoardElement();
  const boardDiv = document.getElementById('sudoku-board');
  const inputs = boardDiv.getElementsByTagName('input');
  for (let i = 0; i < SIZE; i++) {
    for (let j = 0; j < SIZE; j++) {
      const idx = i * SIZE + j;
      const val = puzzle[i][j];
      const inp = inputs[idx];
      if (val !== 0) {
        inp.value = val;
        inp.disabled = true;
        inp.className = `${getCellBaseClass(i, j)} prefilled`;
      } else {
        inp.value = '';
        inp.disabled = false;
        inp.className = getCellBaseClass(i, j);
      }
    }
  }
}

function normalizeTheme(theme) {
  return theme === 'dark' ? 'dark' : 'light';
}

function loadTheme(storage = null) {
  try {
    const storedTheme = storage ? storage.getItem(THEME_STORAGE_KEY) : localStorage.getItem(THEME_STORAGE_KEY);
    return normalizeTheme(storedTheme);
  } catch (error) {
    console.warn('Failed to load theme from localStorage.', error);
    return 'light';
  }
}

function saveTheme(theme, storage = null) {
  try {
    const normalizedTheme = normalizeTheme(theme);
    if (storage) {
      storage.setItem(THEME_STORAGE_KEY, normalizedTheme);
    } else {
      localStorage.setItem(THEME_STORAGE_KEY, normalizedTheme);
    }
    return true;
  } catch (error) {
    console.warn('Failed to save theme to localStorage.', error);
    return false;
  }
}

function applyTheme(theme) {
  const normalizedTheme = normalizeTheme(theme);
  document.body.classList.toggle('theme-dark', normalizedTheme === 'dark');
  const toggle = document.getElementById('theme-toggle');
  if (toggle) {
    const isDark = normalizedTheme === 'dark';
    const label = isDark ? 'Switch to light mode' : 'Switch to dark mode';
    const thumb = toggle.querySelector('.theme-toggle-thumb');
    toggle.setAttribute('aria-pressed', String(isDark));
    toggle.setAttribute('aria-label', label);
    toggle.setAttribute('title', label);
    if (thumb) {
      thumb.innerText = isDark ? '🌙' : '☀️';
    }
  }
}

function toggleTheme() {
  const nextTheme = document.body.classList.contains('theme-dark') ? 'light' : 'dark';
  applyTheme(nextTheme);
  saveTheme(nextTheme);
}

function initTheme() {
  applyTheme(loadTheme());
}

function updateHintCountDisplay() {
  const hintCountElement = document.getElementById('hint-count');
  if (hintCountElement) {
    hintCountElement.innerText = `Hints used: ${hintCount}`;
  }
}

function formatElapsedTime(totalSeconds) {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

function updateTimerDisplay() {
  const timerElement = document.getElementById('timer');
  if (timerElement) {
    timerElement.innerText = `Time: ${formatElapsedTime(elapsedSeconds)}`;
  }
}

function scoreIsValid(score) {
  return (
    score
    && typeof score.playerName === 'string'
    && score.playerName.trim().length > 0
    && typeof score.elapsedSeconds === 'number'
    && Number.isFinite(score.elapsedSeconds)
    && score.elapsedSeconds >= 0
    && typeof score.difficulty === 'string'
    && score.difficulty.trim().length > 0
    && typeof score.hintCount === 'number'
    && Number.isFinite(score.hintCount)
    && score.hintCount >= 0
  );
}

function normalizeScore(score) {
  if (!scoreIsValid(score)) {
    return null;
  }

  return {
    playerName: score.playerName.trim().slice(0, 24),
    elapsedSeconds: Math.floor(score.elapsedSeconds),
    difficulty: score.difficulty.trim(),
    hintCount: Math.floor(score.hintCount),
  };
}

function sortScores(scores) {
  return [...scores].sort((a, b) => {
    if (a.elapsedSeconds !== b.elapsedSeconds) {
      return a.elapsedSeconds - b.elapsedSeconds;
    }
    if (a.hintCount !== b.hintCount) {
      return a.hintCount - b.hintCount;
    }
    return a.playerName.localeCompare(b.playerName);
  });
}

function normalizeScores(scores) {
  return sortScores(scores.map(normalizeScore).filter(Boolean)).slice(0, 10);
}

function getStoredScorePayload(storage) {
  if (storage) {
    return storage.getItem(SCORE_STORAGE_KEY);
  }
  return localStorage.getItem(SCORE_STORAGE_KEY);
}

function setStoredScorePayload(payload, storage) {
  if (storage) {
    storage.setItem(SCORE_STORAGE_KEY, payload);
    return;
  }
  localStorage.setItem(SCORE_STORAGE_KEY, payload);
}

function loadScores(storage = null) {
  try {
    const raw = getStoredScorePayload(storage);
    if (!raw) {
      return [];
    }

    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      console.warn('Invalid scoreboard payload in localStorage; ignoring saved scores.');
      return [];
    }

    return normalizeScores(parsed);
  } catch (error) {
    console.warn('Failed to load scoreboard from localStorage.', error);
    return [];
  }
}

function saveScores(scores, storage = null) {
  try {
    const topScores = normalizeScores(scores);
    setStoredScorePayload(JSON.stringify(topScores), storage);
    return true;
  } catch (error) {
    console.warn('Failed to save scoreboard to localStorage.', error);
    return false;
  }
}

function addScore(score, storage = null) {
  const newScore = normalizeScore(score);
  if (!newScore) {
    return null;
  }

  const topScores = normalizeScores([...loadScores(storage), newScore]);
  if (!saveScores(topScores, storage)) {
    return null;
  }
  return topScores;
}

function renderScoreboard(scores) {
  const scoreBody = document.getElementById('score-list');
  if (!scoreBody) {
    return;
  }

  scoreBody.innerHTML = '';
  if (scores.length === 0) {
    const row = document.createElement('tr');
    const item = document.createElement('td');
    item.className = 'score-empty';
    item.colSpan = 5;
    item.innerText = 'No scores yet.';
    row.appendChild(item);
    scoreBody.appendChild(row);
    return;
  }

  scores.forEach((score, index) => {
    const row = document.createElement('tr');
    const cells = [
      {className: 'score-rank', text: String(index + 1)},
      {className: 'score-name', text: score.playerName},
      {className: 'score-time', text: formatElapsedTime(score.elapsedSeconds)},
      {className: 'score-level', text: score.difficulty},
      {className: 'score-hints', text: String(score.hintCount)},
    ];

    cells.forEach((cellData) => {
      const cell = document.createElement('td');
      cell.className = cellData.className;
      cell.innerText = cellData.text;
      row.appendChild(cell);
    });

    scoreBody.appendChild(row);
  });
}

function showScoreEntry() {
  const scoreEntry = document.getElementById('score-entry');
  const scoreEntryMessage = document.getElementById('score-entry-message');
  const playerNameInput = document.getElementById('player-name');
  if (scoreEntry) {
    scoreEntry.classList.remove('hidden');
  }
  if (scoreEntryMessage) {
    scoreEntryMessage.innerText = '';
  }
  if (playerNameInput) {
    playerNameInput.focus();
  }
}

function hideScoreEntry() {
  const scoreEntry = document.getElementById('score-entry');
  const scoreEntryMessage = document.getElementById('score-entry-message');
  if (scoreEntry) {
    scoreEntry.classList.add('hidden');
  }
  if (scoreEntryMessage) {
    scoreEntryMessage.innerText = '';
  }
}

function saveCurrentScore() {
  const scoreEntryMessage = document.getElementById('score-entry-message');
  if (!gameCompleted) {
    if (scoreEntryMessage) {
      scoreEntryMessage.style.color = 'var(--danger-text)';
      scoreEntryMessage.innerText = 'Complete the puzzle before saving a score.';
    }
    return;
  }

  if (scoreSavedForGame) {
    if (scoreEntryMessage) {
      scoreEntryMessage.style.color = 'var(--info-text)';
      scoreEntryMessage.innerText = 'Score already saved for this game.';
    }
    return;
  }

  const playerNameInput = document.getElementById('player-name');
  const playerName = playerNameInput ? playerNameInput.value.trim() : '';
  if (!playerName) {
    if (scoreEntryMessage) {
      scoreEntryMessage.style.color = 'var(--danger-text)';
      scoreEntryMessage.innerText = 'Please enter your name.';
    }
    return;
  }

  const topScores = addScore({
    playerName,
    elapsedSeconds,
    difficulty: currentDifficulty,
    hintCount,
  });
  if (!topScores) {
    if (scoreEntryMessage) {
      scoreEntryMessage.style.color = 'var(--danger-text)';
      scoreEntryMessage.innerText = 'Could not save score to browser storage.';
    }
    return;
  }

  renderScoreboard(topScores);
  scoreSavedForGame = true;
  hideScoreEntry();
}

function startTimer() {
  if (timerIntervalId) {
    clearInterval(timerIntervalId);
  }
  elapsedSeconds = 0;
  updateTimerDisplay();
  timerIntervalId = setInterval(() => {
    elapsedSeconds += 1;
    updateTimerDisplay();
  }, 1000);
}

function stopTimer(finalElapsedSeconds) {
  if (typeof finalElapsedSeconds === 'number') {
    elapsedSeconds = finalElapsedSeconds;
    updateTimerDisplay();
  }
  if (timerIntervalId) {
    clearInterval(timerIntervalId);
    timerIntervalId = null;
  }
}

async function newGame() {
  const difficultySelect = document.getElementById('difficulty');
  const difficulty = difficultySelect ? difficultySelect.value : 'medium';
  currentDifficulty = difficulty;
  const res = await fetch(`/new?difficulty=${encodeURIComponent(difficulty)}`);
  const data = await res.json();
  renderPuzzle(data.puzzle);
  hintCount = data.hint_count || 0;
  gameCompleted = false;
  scoreSavedForGame = false;
  updateHintCountDisplay();
  startTimer();
  hideScoreEntry();
  const playerNameInput = document.getElementById('player-name');
  if (playerNameInput) {
    playerNameInput.value = '';
  }
  document.getElementById('message').innerText = '';
}

async function requestHint() {
  const board = getCurrentBoardFromInputs();
  const msg = document.getElementById('message');
  if (!board) {
    msg.style.color = 'var(--danger-text)';
    msg.innerText = 'Board is still loading. Please try again.';
    return;
  }

  const boardDiv = document.getElementById('sudoku-board');
  const inputs = boardDiv.getElementsByTagName('input');
  const res = await fetch('/hint', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({board})
  });
  const data = await res.json();

  if (data.error) {
    msg.style.color = 'var(--danger-text)';
    msg.innerText = data.error;
    return;
  }

  hintCount = data.hint_count || hintCount;
  updateHintCountDisplay();

  if (!data.hint_applied) {
    msg.style.color = 'var(--info-text)';
    msg.innerText = data.message;
    return;
  }

  const idx = data.row * SIZE + data.col;
  const hintedInput = inputs[idx];
  hintedInput.value = data.value;
  hintedInput.disabled = true;
  hintedInput.className = `${getCellBaseClass(data.row, data.col)} prefilled hinted`;
  puzzle[data.row][data.col] = data.value;

  msg.style.color = 'var(--info-text)';
  msg.innerText = 'Hint applied.';
}

async function checkSolution() {
  const boardDiv = document.getElementById('sudoku-board');
  const inputs = boardDiv.getElementsByTagName('input');
  const board = getCurrentBoardFromInputs();
  if (!board) {
    const msg = document.getElementById('message');
    msg.style.color = 'var(--danger-text)';
    msg.innerText = 'Board is still loading. Please try again.';
    return;
  }
  const res = await fetch('/check', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({board})
  });
  const data = await res.json();
  const msg = document.getElementById('message');
  if (data.error) {
    msg.style.color = 'var(--danger-text)';
    msg.innerText = data.error;
    return;
  }
  const incorrect = new Set(data.incorrect.map(x => x[0]*SIZE + x[1]));
  for (let idx = 0; idx < inputs.length; idx++) {
    const inp = inputs[idx];
    if (inp.disabled) continue;
    const row = parseInt(inp.dataset.row, 10);
    const col = parseInt(inp.dataset.col, 10);
    inp.className = getCellBaseClass(row, col);
    if (incorrect.has(idx)) {
      inp.classList.add('incorrect');
    }
  }
  if (data.solved) {
    stopTimer(data.elapsed_seconds);
    gameCompleted = true;
    msg.style.color = 'var(--success-text)';
    msg.innerText = 'Congratulations! You solved it!';
    if (!scoreSavedForGame) {
      showScoreEntry();
    }
  } else if (incorrect.size === 0) {
    if (typeof data.elapsed_seconds === 'number') {
      elapsedSeconds = data.elapsed_seconds;
      updateTimerDisplay();
    }
    msg.style.color = 'var(--info-text)';
    msg.innerText = 'Keep going! The puzzle is not complete yet.';
  } else {
    if (typeof data.elapsed_seconds === 'number') {
      elapsedSeconds = data.elapsed_seconds;
      updateTimerDisplay();
    }
    msg.style.color = 'var(--danger-text)';
    msg.innerText = 'Some cells are incorrect.';
  }
}

// Wire buttons
window.addEventListener('load', () => {
  initTheme();
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
  document.getElementById('new-game').addEventListener('click', newGame);
  document.getElementById('hint-button').addEventListener('click', requestHint);
  document.getElementById('check-solution').addEventListener('click', checkSolution);
  document.getElementById('save-score').addEventListener('click', saveCurrentScore);
  document.getElementById('player-name').addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      saveCurrentScore();
    }
  });
  renderScoreboard(loadScores());
  // initialize
  newGame();
});
