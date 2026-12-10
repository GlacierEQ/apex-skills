"""Bates Numbering & Exhibit Labeling Engine.

Generates, manages, and verifies sequential Bates numbers and exhibit identifiers
standard across Federal and State litigation.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class BatesRange:
    prefix: str
    start_number: int
    end_number: int
    total_pages: int
    exhibit_id: Optional[str] = None
    description: str = ""

    def format_start(self, padding: int = 6) -> str:
        return f"{self.prefix}-{self.start_number:0{padding}d}"

    def format_end(self, padding: int = 6) -> str:
        return f"{self.prefix}-{self.end_number:0{padding}d}"

    def format_range(self, padding: int = 6) -> str:
        if self.start_number == self.end_number:
            return self.format_start(padding)
        return f"{self.format_start(padding)} - {self.format_end(padding)}"


class BatesEngine:
    """Assigns sequential Bates numbers and prevents collisions across large evidentiary productions."""

    def __init__(self, default_prefix: str = "PLTF", padding: int = 6):
        self.default_prefix = default_prefix
        self.padding = padding
        self.current_counters: Dict[str, int] = {}
        self.assigned_ranges: List[BatesRange] = []
        self._lock = threading.Lock()

    def allocate_range(
        self,
        page_count: int,
        exhibit_id: Optional[str] = None,
        prefix: Optional[str] = None,
        description: str = "",
    ) -> BatesRange:
        """Allocates the next contiguous block of Bates numbers."""
        if page_count < 1:
            raise ValueError("page_count must be at least 1")

        p = prefix or self.default_prefix
        with self._lock:
            cur = self.current_counters.get(p, 1)

            start_num = cur
            end_num = cur + page_count - 1
            self.current_counters[p] = end_num + 1

        brange = BatesRange(
            prefix=p,
            start_number=start_num,
            end_number=end_num,
            total_pages=page_count,
            exhibit_id=exhibit_id,
            description=description,
        )
        self.assigned_ranges.append(brange)
        return brange

    def format_stamp(self, prefix: str, number: int) -> str:
        return f"{prefix}-{number:0{self.padding}d}"

    def format_range(self, brange: BatesRange) -> str:
        """Engine-aware range string honoring this engine's padding."""
        return brange.format_range(self.padding)

    def verify_integrity(self, allow_gaps: bool = False) -> Tuple[bool, List[str]]:
        """Verifies that allocated ranges do not overlap and have no unintended gaps within the same prefix."""
        errors: List[str] = []
        ranges_by_prefix: Dict[str, List[BatesRange]] = {}

        for r in self.assigned_ranges:
            ranges_by_prefix.setdefault(r.prefix, []).append(r)

        for p, rlist in ranges_by_prefix.items():
            sorted_ranges = sorted(rlist, key=lambda x: x.start_number)
            for i in range(len(sorted_ranges) - 1):
                cur = sorted_ranges[i]
                nxt = sorted_ranges[i + 1]

                if cur.end_number >= nxt.start_number:
                    errors.append(
                        f"Bates COLLISION in prefix '{p}': Range {cur.format_range(self.padding)} "
                        f"overlaps with {nxt.format_range(self.padding)}"
                    )
                elif cur.end_number + 1 < nxt.start_number and not allow_gaps:
                    errors.append(
                        f"Bates GAP in prefix '{p}': Unaccounted gap between "
                        f"{cur.format_end(self.padding)} and {nxt.format_start(self.padding)}"
                    )

        return len(errors) == 0, errors
