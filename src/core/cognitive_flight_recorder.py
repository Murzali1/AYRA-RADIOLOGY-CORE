"""
Cognitive Flight Recorder (CFR)

Records complete graph-based reasoning for audit, replay, and learning.
Append-only event log with hash-chain integrity verification.

Pure recorder - does NOT modify Graph Engine or reasoning results.
"""

import json
import sqlite3
import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)

# ===== Configuration =====

CFR_DB_PATH = Path(__file__).parent.parent.parent / "data" / "cognitive_flight_recorder.db"
CFR_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


# ===== Data Models =====


@dataclass
class CaseMetadata:
    """Metadata for a clinical case."""

    case_id: str
    started_at: str
    kernel_mode: str  # 'graph-alpha' or 'classic'
    graph_file: str
    graph_hash: str
    graph_nodes: int
    graph_edges: int
    spectral_radius_original: float
    spectral_radius_normalized: float
    normalization_factor: float
    deep_trace: bool = False
    source: str = "ui"  # 'ui', 'api', 'test'


@dataclass
class CaseEvent:
    """Single event in a case."""

    event_id: str
    case_id: str
    sequence_number: int
    event_type: str
    timestamp: str
    payload: Dict[str, Any]
    previous_event_hash: str
    event_hash: str


# ===== CFR Database =====


class CognitiveFlightRecorder:
    """Core CFR system - append-only event logger with integrity verification."""

    def __init__(self, db_path: str = str(CFR_DB_PATH)):
        self.db_path = db_path
        self.connection = None
        self._initialize_db()

    def _initialize_db(self):
        """Create database schema if not exists."""
        self.connection = sqlite3.connect(self.db_path)
        cursor = self.connection.cursor()

        # Cases table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cfr_cases (
                case_id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                status TEXT DEFAULT 'active',
                kernel_mode TEXT NOT NULL,
                graph_file TEXT NOT NULL,
                graph_hash TEXT NOT NULL,
                graph_nodes INTEGER,
                graph_edges INTEGER,
                spectral_radius_original REAL,
                spectral_radius_normalized REAL,
                normalization_factor REAL,
                deep_trace BOOLEAN DEFAULT 0,
                source TEXT DEFAULT 'ui',
                total_events INTEGER DEFAULT 0,
                final_event_hash TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Events table (append-only)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cfr_events (
                event_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                sequence_number INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                payload TEXT NOT NULL,
                previous_event_hash TEXT,
                event_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cfr_cases(case_id),
                UNIQUE(case_id, sequence_number)
            )
            """
        )

        # Snapshots table (graph state at key points)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cfr_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                sequence_number INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                graph_state TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cfr_cases(case_id)
            )
            """
        )

        # Feedback table (physician annotations)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cfr_feedback (
                feedback_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                feedback_type TEXT NOT NULL,
                question_id TEXT,
                expected_question_id TEXT,
                comment TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cfr_cases(case_id),
                FOREIGN KEY (event_id) REFERENCES cfr_events(event_id)
            )
            """
        )

        # Create indices
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cfr_events_case ON cfr_events(case_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cfr_events_type ON cfr_events(event_type)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cfr_events_timestamp ON cfr_events(timestamp)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cfr_snapshots_case ON cfr_snapshots(case_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cfr_feedback_case ON cfr_feedback(case_id)"
        )

        self.connection.commit()
        logger.info(f"[CFR] Database initialized: {self.db_path}")

    def _generate_case_id(self) -> str:
        """Generate unique case ID: AYRA-20260710-135422-a7f3"""
        now = datetime.now()
        timestamp = now.strftime("%Y%m%d-%H%M%S")
        short_uuid = str(uuid.uuid4())[:4]
        return f"AYRA-{timestamp}-{short_uuid}"

    def _hash_payload(self, payload: Dict[str, Any]) -> str:
        """Create deterministic SHA-256 hash of payload."""
        json_str = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def _compute_event_hash(
        self, event_type: str, sequence: int, payload: Dict, previous_hash: str
    ) -> str:
        """Compute event hash: SHA-256(type + sequence + payload + previous_hash)"""
        chain_data = f"{event_type}|{sequence}|{self._hash_payload(payload)}|{previous_hash}"
        return hashlib.sha256(chain_data.encode()).hexdigest()

    def initialize_case(self, metadata: CaseMetadata) -> str:
        """Create new case and return case_id."""
        case_id = self._generate_case_id()

        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO cfr_cases (
                case_id, started_at, kernel_mode, graph_file, graph_hash,
                graph_nodes, graph_edges, spectral_radius_original,
                spectral_radius_normalized, normalization_factor,
                deep_trace, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case_id,
                metadata.started_at,
                metadata.kernel_mode,
                metadata.graph_file,
                metadata.graph_hash,
                metadata.graph_nodes,
                metadata.graph_edges,
                metadata.spectral_radius_original,
                metadata.spectral_radius_normalized,
                metadata.normalization_factor,
                metadata.deep_trace,
                metadata.source,
            ),
        )
        self.connection.commit()

        # Log initialization event
        self.log_event(
            case_id,
            "CASE_INITIALIZED",
            {
                "kernel_mode": metadata.kernel_mode,
                "graph_hash": metadata.graph_hash,
                "deep_trace": metadata.deep_trace,
            },
        )

        logger.info(f"[CFR] Case initialized: {case_id}")
        return case_id

    def log_event(
        self,
        case_id: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> str:
        """Log an event for a case (append-only)."""

        cursor = self.connection.cursor()

        # Get last event hash for this case
        cursor.execute(
            """
            SELECT event_hash FROM cfr_events
            WHERE case_id = ?
            ORDER BY sequence_number DESC
            LIMIT 1
            """,
            (case_id,),
        )
        result = cursor.fetchone()
        previous_hash = result[0] if result else "GENESIS"

        # Get next sequence number
        cursor.execute(
            "SELECT COALESCE(MAX(sequence_number), 0) FROM cfr_events WHERE case_id = ?",
            (case_id,),
        )
        sequence = cursor.fetchone()[0] + 1

        # Generate event
        event_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        event_hash = self._compute_event_hash(event_type, sequence, payload, previous_hash)

        # Insert event
        try:
            cursor.execute(
                """
                INSERT INTO cfr_events (
                    event_id, case_id, sequence_number, event_type,
                    timestamp, payload, previous_event_hash, event_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    case_id,
                    sequence,
                    event_type,
                    timestamp,
                    json.dumps(payload, default=str),
                    previous_hash,
                    event_hash,
                ),
            )

            # Update case event count
            cursor.execute(
                "UPDATE cfr_cases SET total_events = ?, final_event_hash = ? WHERE case_id = ?",
                (sequence, event_hash, case_id),
            )

            self.connection.commit()
            logger.debug(f"[CFR] Event logged: {case_id}/{event_type}[{sequence}]")
            return event_id

        except sqlite3.IntegrityError as e:
            logger.error(f"[CFR] Integrity error logging event: {e}")
            raise

    def save_snapshot(
        self,
        case_id: str,
        sequence_number: int,
        event_type: str,
        graph_state: Dict[str, Any],
    ) -> str:
        """Save graph state snapshot."""

        snapshot_id = str(uuid.uuid4())
        cursor = self.connection.cursor()

        cursor.execute(
            """
            INSERT INTO cfr_snapshots (
                snapshot_id, case_id, sequence_number, event_type,
                graph_state, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                case_id,
                sequence_number,
                event_type,
                json.dumps(graph_state, default=str),
                datetime.now().isoformat(),
            ),
        )
        self.connection.commit()
        return snapshot_id

    def add_feedback(
        self,
        case_id: str,
        event_id: str,
        feedback_type: str,
        question_id: str,
        expected_question_id: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> str:
        """Add physician feedback (non-blocking, optional)."""

        feedback_id = str(uuid.uuid4())
        cursor = self.connection.cursor()

        cursor.execute(
            """
            INSERT INTO cfr_feedback (
                feedback_id, case_id, event_id, feedback_type,
                question_id, expected_question_id, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feedback_id,
                case_id,
                event_id,
                feedback_type,
                question_id,
                expected_question_id,
                comment,
            ),
        )
        self.connection.commit()
        return feedback_id

    def complete_case(self, case_id: str) -> None:
        """Mark case as completed."""

        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE cfr_cases SET status = 'completed', ended_at = ? WHERE case_id = ?",
            (datetime.now().isoformat(), case_id),
        )
        self.connection.commit()

        self.log_event(case_id, "CASE_COMPLETED", {"completed_at": datetime.now().isoformat()})

    def reset_case(self, case_id: str) -> None:
        """Mark case as reset (does NOT delete data)."""

        self.log_event(case_id, "CASE_RESET", {"reset_at": datetime.now().isoformat()})
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE cfr_cases SET status = 'reset', ended_at = ? WHERE case_id = ?",
            (datetime.now().isoformat(), case_id),
        )
        self.connection.commit()

    # ===== Read Operations (for Replay) =====

    def get_case(self, case_id: str) -> Optional[Dict]:
        """Get case metadata."""
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT case_id, started_at, ended_at, status, kernel_mode,
                   graph_file, graph_hash, graph_nodes, graph_edges,
                   spectral_radius_original, spectral_radius_normalized,
                   normalization_factor, deep_trace, source, total_events, final_event_hash
            FROM cfr_cases WHERE case_id = ?
            """,
            (case_id,),
        )
        row = cursor.fetchone()
        if not row:
            return None

        return {
            "case_id": row[0],
            "started_at": row[1],
            "ended_at": row[2],
            "status": row[3],
            "kernel_mode": row[4],
            "graph_file": row[5],
            "graph_hash": row[6],
            "graph_nodes": row[7],
            "graph_edges": row[8],
            "spectral_radius_original": row[9],
            "spectral_radius_normalized": row[10],
            "normalization_factor": row[11],
            "deep_trace": row[12],
            "source": row[13],
            "total_events": row[14],
            "final_event_hash": row[15],
        }

    def get_events(self, case_id: str, limit: int = 1000) -> List[Dict]:
        """Get all events for a case."""
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT event_id, case_id, sequence_number, event_type, timestamp,
                   payload, previous_event_hash, event_hash
            FROM cfr_events WHERE case_id = ?
            ORDER BY sequence_number ASC
            LIMIT ?
            """,
            (case_id, limit),
        )

        events = []
        for row in cursor.fetchall():
            events.append(
                {
                    "event_id": row[0],
                    "case_id": row[1],
                    "sequence_number": row[2],
                    "event_type": row[3],
                    "timestamp": row[4],
                    "payload": json.loads(row[5]),
                    "previous_event_hash": row[6],
                    "event_hash": row[7],
                }
            )

        return events

    def get_snapshots(self, case_id: str) -> List[Dict]:
        """Get all snapshots for a case."""
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT snapshot_id, case_id, sequence_number, event_type, graph_state, timestamp
            FROM cfr_snapshots WHERE case_id = ?
            ORDER BY sequence_number ASC
            """,
            (case_id,),
        )

        snapshots = []
        for row in cursor.fetchall():
            snapshots.append(
                {
                    "snapshot_id": row[0],
                    "case_id": row[1],
                    "sequence_number": row[2],
                    "event_type": row[3],
                    "graph_state": json.loads(row[4]),
                    "timestamp": row[5],
                }
            )

        return snapshots

    def get_feedback(self, case_id: str) -> List[Dict]:
        """Get physician feedback for a case."""
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT feedback_id, case_id, event_id, feedback_type,
                   question_id, expected_question_id, comment, created_at
            FROM cfr_feedback WHERE case_id = ?
            ORDER BY created_at ASC
            """,
            (case_id,),
        )

        feedback = []
        for row in cursor.fetchall():
            feedback.append(
                {
                    "feedback_id": row[0],
                    "case_id": row[1],
                    "event_id": row[2],
                    "feedback_type": row[3],
                    "question_id": row[4],
                    "expected_question_id": row[5],
                    "comment": row[6],
                    "created_at": row[7],
                }
            )

        return feedback

    def list_cases(self, limit: int = 100) -> List[Dict]:
        """List all cases."""
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT case_id, started_at, ended_at, status, kernel_mode,
                   total_events, created_at
            FROM cfr_cases
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        )

        cases = []
        for row in cursor.fetchall():
            cases.append(
                {
                    "case_id": row[0],
                    "started_at": row[1],
                    "ended_at": row[2],
                    "status": row[3],
                    "kernel_mode": row[4],
                    "total_events": row[5],
                    "created_at": row[6],
                }
            )

        return cases

    def verify_integrity(self, case_id: str) -> Dict[str, Any]:
        """Verify hash-chain integrity for a case."""

        events = self.get_events(case_id)
        if not events:
            return {"valid": True, "message": "No events to verify"}

        previous_hash = "GENESIS"
        valid = True
        errors = []

        for event in events:
            # Recompute event hash
            expected_hash = self._compute_event_hash(
                event["event_type"], event["sequence_number"], event["payload"], previous_hash
            )

            if expected_hash != event["event_hash"]:
                valid = False
                errors.append(
                    f"Event {event['sequence_number']}: hash mismatch "
                    f"(expected {expected_hash}, got {event['event_hash']})"
                )

            if event["previous_event_hash"] != previous_hash:
                valid = False
                errors.append(
                    f"Event {event['sequence_number']}: previous_hash mismatch "
                    f"(expected {previous_hash}, got {event['previous_event_hash']})"
                )

            previous_hash = event["event_hash"]

        return {
            "valid": valid,
            "total_events": len(events),
            "errors": errors,
        }

    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()


# ===== Global Instance =====

_cfr_instance: Optional[CognitiveFlightRecorder] = None


def get_cfr() -> CognitiveFlightRecorder:
    """Get global CFR instance."""
    global _cfr_instance
    if _cfr_instance is None:
        _cfr_instance = CognitiveFlightRecorder()
    return _cfr_instance
