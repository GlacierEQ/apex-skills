"""Holographic Estate Mesh & SQLite Database Engine.

Interfaces with SQLite-backed legal knowledge graphs and estate meshes:
- Queries matters, exhibits, actors, dockets, and perjury traps
- Initializes holographic mesh schemas
- Exports unified case dossiers and telemetry
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Union


@dataclass
class MeshMatter:
    matter_id: str
    docket_number: str
    court_jurisdiction: str
    matter_title: str
    adverse_exposure_amount: float
    status: str = "ACTIVE"


class HolographicMeshDatabase:
    """Manages SQLite connections and schema operations for multi-matter legal estates."""

    SCHEMA_SQL = """
    CREATE TABLE IF NOT EXISTS matters (
        matter_id TEXT PRIMARY KEY,
        docket_number TEXT NOT NULL,
        court_jurisdiction TEXT NOT NULL,
        matter_title TEXT NOT NULL,
        adverse_exposure_amount REAL DEFAULT 0.0,
        status TEXT DEFAULT 'ACTIVE',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS actors (
        actor_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        enterprise_affiliation TEXT,
        is_jointly_liable INTEGER DEFAULT 1,
        exposure_share REAL DEFAULT 0.0
    );

    CREATE TABLE IF NOT EXISTS exhibits (
        exhibit_id TEXT PRIMARY KEY,
        matter_id TEXT,
        description TEXT NOT NULL,
        sha256 TEXT NOT NULL,
        byte_size INTEGER DEFAULT 0,
        bates_number TEXT,
        fre_rule TEXT DEFAULT 'FRE 902(13)/(14)',
        FOREIGN KEY (matter_id) REFERENCES matters(matter_id)
    );

    CREATE TABLE IF NOT EXISTS perjury_traps (
        trap_id TEXT PRIMARY KEY,
        matter_id TEXT,
        actor_name TEXT NOT NULL,
        topic TEXT NOT NULL,
        statement_a TEXT NOT NULL,
        statement_b_refuting TEXT NOT NULL,
        exhibit_id TEXT,
        severity TEXT DEFAULT 'HIGH',
        FOREIGN KEY (matter_id) REFERENCES matters(matter_id),
        FOREIGN KEY (exhibit_id) REFERENCES exhibits(exhibit_id)
    );
    """

    def __init__(self, db_path: Union[str, Path] = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()

    def _init_schema(self) -> None:
        with self.conn:
            self.conn.executescript(self.SCHEMA_SQL)

    def close(self) -> None:
        self.conn.close()

    def register_matter(
        self,
        matter_id: str,
        docket_number: str,
        court_jurisdiction: str,
        matter_title: str,
        adverse_exposure_amount: float = 0.0,
        status: str = "ACTIVE",
    ) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO matters (matter_id, docket_number, court_jurisdiction, matter_title, adverse_exposure_amount, status)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(matter_id) DO UPDATE SET
                    docket_number=excluded.docket_number,
                    court_jurisdiction=excluded.court_jurisdiction,
                    matter_title=excluded.matter_title,
                    adverse_exposure_amount=excluded.adverse_exposure_amount,
                    status=excluded.status
                """,
                (matter_id, docket_number, court_jurisdiction, matter_title, adverse_exposure_amount, status),
            )

    def register_actor(
        self,
        actor_id: str,
        name: str,
        role: str,
        enterprise_affiliation: str = "",
        is_jointly_liable: bool = True,
        exposure_share: float = 0.0,
    ) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO actors (actor_id, name, role, enterprise_affiliation, is_jointly_liable, exposure_share)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(actor_id) DO UPDATE SET
                    name=excluded.name, role=excluded.role,
                    enterprise_affiliation=excluded.enterprise_affiliation,
                    is_jointly_liable=excluded.is_jointly_liable,
                    exposure_share=excluded.exposure_share
                """,
                (actor_id, name, role, enterprise_affiliation, 1 if is_jointly_liable else 0, exposure_share),
            )

    def register_exhibit(
        self,
        exhibit_id: str,
        matter_id: str,
        description: str,
        sha256: str,
        byte_size: int = 0,
        bates_number: Optional[str] = None,
        fre_rule: str = "FRE 902(13)/(14)",
    ) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO exhibits (exhibit_id, matter_id, description, sha256, byte_size, bates_number, fre_rule)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(exhibit_id) DO UPDATE SET
                    matter_id=excluded.matter_id, description=excluded.description,
                    sha256=excluded.sha256, byte_size=excluded.byte_size,
                    bates_number=excluded.bates_number, fre_rule=excluded.fre_rule
                """,
                (exhibit_id, matter_id, description, sha256, byte_size, bates_number, fre_rule),
            )

    def register_perjury_trap(
        self,
        trap_id: str,
        matter_id: str,
        actor_name: str,
        topic: str,
        statement_a: str,
        statement_b_refuting: str,
        exhibit_id: Optional[str] = None,
        severity: str = "HIGH",
    ) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO perjury_traps (trap_id, matter_id, actor_name, topic, statement_a, statement_b_refuting, exhibit_id, severity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trap_id) DO UPDATE SET
                    matter_id=excluded.matter_id, actor_name=excluded.actor_name,
                    topic=excluded.topic, statement_a=excluded.statement_a,
                    statement_b_refuting=excluded.statement_b_refuting,
                    exhibit_id=excluded.exhibit_id, severity=excluded.severity
                """,
                (trap_id, matter_id, actor_name, topic, statement_a, statement_b_refuting, exhibit_id, severity),
            )

    def get_matter_summary(self, matter_id: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM matters WHERE matter_id = ?", (matter_id,))
        m = cur.fetchone()
        if not m:
            return None

        cur.execute("SELECT * FROM exhibits WHERE matter_id = ?", (matter_id,))
        exhibits = [dict(row) for row in cur.fetchall()]

        cur.execute("SELECT * FROM perjury_traps WHERE matter_id = ?", (matter_id,))
        traps = [dict(row) for row in cur.fetchall()]

        return {
            "matter_id": m["matter_id"],
            "docket_number": m["docket_number"],
            "court_jurisdiction": m["court_jurisdiction"],
            "matter_title": m["matter_title"],
            "adverse_exposure_amount": m["adverse_exposure_amount"],
            "status": m["status"],
            "exhibit_count": len(exhibits),
            "perjury_traps_count": len(traps),
            "exhibits": exhibits,
            "perjury_traps": traps,
        }

    def get_estate_overview(self) -> Dict[str, Any]:
        """Calculates total exposure, matter count, and exhibit counts across the entire estate."""
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) as count, SUM(adverse_exposure_amount) as total_exposure FROM matters")
        m_row = cur.fetchone()
        cur.execute("SELECT COUNT(*) as count FROM actors")
        a_row = cur.fetchone()
        cur.execute("SELECT COUNT(*) as count FROM exhibits")
        e_row = cur.fetchone()
        cur.execute("SELECT COUNT(*) as count FROM perjury_traps")
        p_row = cur.fetchone()

        return {
            "total_matters": m_row["count"] if m_row else 0,
            "total_adverse_exposure": (m_row["total_exposure"] or 0.0) if m_row else 0.0,
            "total_actors": a_row["count"] if a_row else 0,
            "total_exhibits": e_row["count"] if e_row else 0,
            "total_perjury_traps": p_row["count"] if p_row else 0,
        }
