"""Strategi periode laporan dengan rentang ``[awal, akhir)``.

Tiap strategi memilih transaksi lewat :meth:`PeriodStrategy.contains` tanpa
rantai ``if`` di pengelola laporan, sehingga periode baru bisa ditambahkan
cukup dengan membuat kelas strategi baru.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from calendar import isleap, monthrange
from datetime import date, datetime, time, timedelta

from finsmart.domain.exceptions import ValidationError


def to_naive(value: datetime) -> datetime:
    """Menghilangkan informasi zona waktu supaya perbandingan tetap konsisten."""
    return value.replace(tzinfo=None) if value.tzinfo is not None else value


def to_date(value: date | datetime) -> date:
    """Mengembalikan komponen tanggal dari ``date`` atau ``datetime``."""
    return value.date() if isinstance(value, datetime) else value


class PeriodStrategy(ABC):
    """Kontrak strategi pemilihan periode laporan."""

    def __init__(self, start: datetime, end: datetime) -> None:
        awal = to_naive(start)
        akhir = to_naive(end)
        if akhir < awal:
            raise ValidationError("Akhir periode tidak boleh sebelum awal periode.")
        self._start = awal
        self._end = akhir

    @property
    def start(self) -> datetime:
        """Awal periode (inklusif)."""
        return self._start

    @property
    def end(self) -> datetime:
        """Akhir periode (eksklusif)."""
        return self._end

    @property
    @abstractmethod
    def label(self) -> str:
        """Nama periode untuk ditampilkan pada laporan."""

    @property
    @abstractmethod
    def day_count(self) -> int:
        """Jumlah hari yang dipakai untuk rata-rata harian."""

    @abstractmethod
    def contains(self, timestamp: datetime) -> bool:
        """Menentukan apakah ``timestamp`` berada di dalam periode."""

    def get_range(self) -> tuple[datetime, datetime]:
        """Mengembalikan pasangan ``(awal, akhir)`` dengan ``akhir`` eksklusif."""
        return self._start, self._end


class DailyPeriod(PeriodStrategy):
    """Periode satu hari kalender."""

    def __init__(self, day: date | datetime) -> None:
        hari = to_date(day)
        awal = datetime.combine(hari, time.min)
        super().__init__(awal, awal + timedelta(days=1))

    @property
    def label(self) -> str:
        return f"Harian {self._start.date().isoformat()}"

    @property
    def day_count(self) -> int:
        return 1

    def contains(self, timestamp: datetime) -> bool:
        return self._start <= to_naive(timestamp) < self._end


class MonthlyPeriod(PeriodStrategy):
    """Periode satu bulan kalender, termasuk tahun kabisat."""

    def __init__(self, year: int, month: int) -> None:
        if not isinstance(year, int) or isinstance(year, bool):
            raise ValidationError("Tahun harus berupa bilangan bulat.")
        if not isinstance(month, int) or isinstance(month, bool):
            raise ValidationError("Bulan harus berupa bilangan bulat.")
        if not 1 <= month <= 12:
            raise ValidationError("Bulan harus antara 1 dan 12.")
        if not 1 <= year <= 9999:
            raise ValidationError("Tahun harus antara 1 dan 9999.")
        try:
            awal = datetime(year, month, 1)
            akhir = (
                datetime(year + 1, 1, 1)
                if month == 12
                else datetime(year, month + 1, 1)
            )
        except ValueError as exc:
            raise ValidationError("Tahun atau bulan periode tidak valid.") from exc
        super().__init__(awal, akhir)
        self._year = year
        self._month = month

    @property
    def label(self) -> str:
        return f"Bulanan {self._month:02d}/{self._year}"

    @property
    def day_count(self) -> int:
        return monthrange(self._year, self._month)[1]

    def contains(self, timestamp: datetime) -> bool:
        return self._start <= to_naive(timestamp) < self._end


class YearlyPeriod(PeriodStrategy):
    """Periode satu tahun kalender."""

    def __init__(self, year: int) -> None:
        if not isinstance(year, int) or isinstance(year, bool):
            raise ValidationError("Tahun harus berupa bilangan bulat.")
        if not 1 <= year <= 9998:
            raise ValidationError("Tahun harus antara 1 dan 9998.")
        super().__init__(datetime(year, 1, 1), datetime(year + 1, 1, 1))
        self._year = year

    @property
    def label(self) -> str:
        return f"Tahunan {self._year}"

    @property
    def day_count(self) -> int:
        return 366 if isleap(self._year) else 365

    def contains(self, timestamp: datetime) -> bool:
        return self._start <= to_naive(timestamp) < self._end


class TotalPeriod(PeriodStrategy):
    """Periode seluruh data yang tersedia."""

    def __init__(self) -> None:
        super().__init__(datetime.min, datetime.max)

    @property
    def label(self) -> str:
        return "Total"

    @property
    def day_count(self) -> int:
        return 0

    def contains(self, timestamp: datetime) -> bool:
        return True
