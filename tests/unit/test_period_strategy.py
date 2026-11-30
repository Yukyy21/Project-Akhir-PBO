"""Pengujian strategi periode dan rentang ``[awal, akhir)``."""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from finsmart.domain.exceptions import ValidationError
from finsmart.services.period_strategy import (
    DailyPeriod,
    MonthlyPeriod,
    TotalPeriod,
    YearlyPeriod,
)


def test_harian_memisahkan_tengah_malam() -> None:
    periode = DailyPeriod(date(2024, 3, 1))
    assert periode.get_range() == (datetime(2024, 3, 1), datetime(2024, 3, 2))
    assert periode.contains(datetime(2024, 3, 1))
    assert periode.contains(datetime(2024, 3, 1, 23, 59, 59, 999999))
    assert not periode.contains(datetime(2024, 2, 29, 23, 59, 59, 999999))
    assert not periode.contains(datetime(2024, 3, 2))


def test_bulanan_february_tahun_kabisat() -> None:
    periode = MonthlyPeriod(2024, 2)
    assert periode.get_range() == (datetime(2024, 2, 1), datetime(2024, 3, 1))
    assert periode.day_count == 29
    assert periode.contains(datetime(2024, 2, 29, 23, 59))
    assert not periode.contains(datetime(2024, 3, 1))


def test_bulanan_desaember_menyeberang_tahun() -> None:
    periode = MonthlyPeriod(2023, 12)
    assert periode.get_range() == (datetime(2023, 12, 1), datetime(2024, 1, 1))
    assert periode.contains(datetime(2023, 12, 31, 23, 59, 59))
    assert not periode.contains(datetime(2024, 1, 1))


def test_tahunan_mencakup_hari_kabisat() -> None:
    periode = YearlyPeriod(2024)
    assert periode.get_range() == (datetime(2024, 1, 1), datetime(2025, 1, 1))
    assert periode.day_count == 366
    assert periode.contains(datetime(2024, 2, 29, 12))
    assert not periode.contains(datetime(2023, 12, 31, 23, 59, 59, 999999))
    assert not periode.contains(datetime(2025, 1, 1))


def test_total_mencakup_semua_waktu() -> None:
    periode = TotalPeriod()
    assert periode.contains(datetime(1900, 1, 1))
    assert periode.contains(datetime(2100, 12, 31))
    assert periode.day_count == 0


def test_waktu_sadari_zona_disamakan_dengan_waktu_lokal() -> None:
    periode = DailyPeriod(date(2024, 3, 1))
    assert periode.contains(datetime(2024, 3, 1, 7, tzinfo=timezone.utc))


@pytest.mark.parametrize(
    "args",
    [(2024, 0), (2024, 13), (2024, True), ("2024", 1)],
)
def test_bulan_atau_tahun_tidak_valid_ditolak(args: tuple[object, object]) -> None:
    with pytest.raises(ValidationError):
        MonthlyPeriod(*args)  # type: ignore[arg-type]


@pytest.mark.parametrize("year", [0, 9999, 2024.0, True])
def test_tahun_tahunan_tidak_valid_ditolak(year: object) -> None:
    with pytest.raises(ValidationError):
        YearlyPeriod(year)  # type: ignore[arg-type]
