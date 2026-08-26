from pathlib import Path


def test_index_contains_theme_toggle_game_layout_and_score_table():
    template_path = Path(__file__).resolve().parents[1] / "templates" / "index.html"
    content = template_path.read_text(encoding="utf-8")

    assert 'id="theme-toggle"' in content
    assert 'aria-label="Switch to dark mode"' in content
    assert 'title="Switch to dark mode"' in content
    assert 'class="theme-toggle-track"' in content
    assert 'class="theme-toggle-thumb"' in content
    assert "☀️" in content
    assert 'class="game-layout"' in content
    assert 'class="controls controls-left"' in content
    assert 'class="board-panel"' in content
    assert 'class="controls controls-right"' in content
    assert "Top 10 Fastest Times" in content
    assert "<table" in content
    assert 'tbody id="score-list"' in content
    for heading in ("Rank", "Name", "Time", "Level", "Hints"):
        assert heading in content


def test_styles_define_dark_mode_responsive_layout_and_block_tones():
    styles_path = Path(__file__).resolve().parents[1] / "static" / "styles.css"
    content = styles_path.read_text(encoding="utf-8")

    assert "body.theme-dark" in content
    assert ".theme-toggle" in content
    assert ".theme-toggle-track" in content
    assert ".theme-toggle-thumb" in content
    assert "body.theme-dark .theme-toggle-thumb" in content
    assert "transform: translateX(28px)" in content
    assert ".theme-toggle:focus-visible" in content
    assert "@media (prefers-reduced-motion: reduce)" in content
    assert ".game-layout" in content
    assert "grid-template-columns" in content
    assert ".controls-left" in content
    assert ".controls-right" in content
    assert ".sudoku-cell.block-tone-a" in content
    assert ".sudoku-cell.block-tone-b" in content
    assert ".score-table" in content
    assert "@media (max-width: 760px)" in content
    assert "@media (max-width: 520px)" in content
    assert "overflow-x: hidden" in content
