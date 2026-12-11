from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from models import SurfSession, SurfSessionCreate

FORM: dict[str, object] = {
    "location_id": 1,
    "date": "2026-12-10",
    "time_in": "14:00",
    "time_out": "15:30",
    "rating": 4,
}


def test_valid_form_becomes_table_row() -> None:
    form = SurfSessionCreate.model_validate(FORM)
    window = {
        "started_at": datetime(2026, 12, 10, 22, 0, tzinfo=UTC),
        "ended_at": datetime(2026, 12, 10, 23, 30, tzinfo=UTC),
    }

    surf = SurfSession.model_validate(form, update=window)

    assert surf.started_at == window["started_at"]
    assert surf.rating == 4


def test_non_numeric_rating_is_rejected() -> None:
    with pytest.raises(ValidationError):
        SurfSessionCreate.model_validate({**FORM, "rating": "banana"})


@pytest.mark.parametrize("rating", [-1, 0, 6, 100])
def test_out_of_range_rating_is_rejected(rating: int) -> None:
    with pytest.raises(ValidationError):
        SurfSessionCreate.model_validate({**FORM, "rating": rating})
