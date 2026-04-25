"""pytest fixtures for the flagday test suite."""

import pytest


@pytest.fixture(autouse=True)
def _enable_db(db: None) -> None:
    """Give every test a transactional DB by default.

    Saves having to decorate each test with @pytest.mark.django_db.
    """
    return db
