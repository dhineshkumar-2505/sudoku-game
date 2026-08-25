import pytest

import app


@pytest.fixture
def client():
    app.app.config["TESTING"] = True
    app.CURRENT["puzzle"] = None
    app.CURRENT["solution"] = None
    app.CURRENT["hint_count"] = 0
    app.CURRENT["started_at"] = None
    app.CURRENT["final_elapsed_seconds"] = None
    app.CURRENT["timer_running"] = False
    with app.app.test_client() as test_client:
        yield test_client
