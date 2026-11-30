"""Kontrak perilaku murni memakai :class:`typing.Protocol` (duck typing).

``ABC`` dipakai untuk hierarki yang berbagi implementasi dasar (Account,
Transaction); ``Protocol`` dipakai untuk kontrak perilaku tanpa pewarisan.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class Reportable(Protocol):
    """Kontrak objek yang dapat membangun laporan pada rentang waktu tertentu."""

    def build_report(self, start: datetime, end: datetime) -> str:
        """Mengembalikan laporan ringkas untuk rentang ``[start, end)``."""
        ...


@runtime_checkable
class Exportable(Protocol):
    """Kontrak objek yang dapat mengekspor dirinya ke sebuah berkas."""

    def export(self, destination: str) -> bool:
        """Mengekspor data ke ``destination``; ``True`` bila berhasil."""
        ...
