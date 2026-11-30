"""Pengujian validasi nominal uang non-finite."""

from decimal import Decimal
from typing import Callable

import pytest

from finsmart.domain.exceptions import InvalidAmountError
from finsmart.domain.money import require_non_negative, require_positive, to_decimal


@pytest.mark.parametrize(
    "value",
    [
        "NaN",
        "sNaN",
        "Infinity",
        "-Infinity",
        float("nan"),
        float("inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
@pytest.mark.parametrize(
    "validator", [to_decimal, require_positive, require_non_negative]
)
def test_nominal_non_finite_ditolak(
    value: object, validator: Callable[[object], Decimal]
) -> None:
    with pytest.raises(InvalidAmountError):
        validator(value)
