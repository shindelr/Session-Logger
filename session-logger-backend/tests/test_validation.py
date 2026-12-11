from datetime import date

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

    surf = SurfSession.model_validate(form, update={"wave_height": 14.4})

    assert surf.date == date(2026, 12, 10)
    assert surf.rating == 4
    assert surf.wave_height == 14.4


def test_non_numeric_rating_is_rejected() -> None:
    with pytest.raises(ValidationError):
        SurfSessionCreate.model_validate({**FORM, "rating": "banana"})


@pytest.mark.parametrize("rating", [-1, 0, 6, 100])
def test_out_of_range_rating_is_rejected(rating: int) -> None:
    with pytest.raises(ValidationError):
        SurfSessionCreate.model_validate({**FORM, "rating": rating})
