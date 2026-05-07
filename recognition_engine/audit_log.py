"""Audit logging for all guardrail and scoring decisions."""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from .models import GuardrailEvent, ThemeExtraction, RecommendationOutput


class AuditLogger:
    """Append-only audit trail for tracking all system decisions."""

    def __init__(self, log_dir: str = "logs"):
        """Initialize audit logger.

        Args:
            log_dir: Directory to store audit logs
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

    def _get_log_file(self) -> Path:
        """Get today's audit log file path."""
        today = datetime.now().strftime("%Y%m%d")
        return self.log_dir / f"audit_{today}.jsonl"

    def _append_event(self, event: Dict[str, Any]) -> None:
        """Append event to audit log (JSONL format).

        Args:
            event: Event dictionary to log
        """
        log_file = self._get_log_file()
        with open(log_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def log_guardrail_decision(self, event: GuardrailEvent) -> None:
        """Log a guardrail decision.

        Args:
            event: GuardrailEvent to log
        """
        self._append_event(
            {
                "event_type": "guardrail_decision",
                "timestamp": event.timestamp.isoformat(),
                "recognition_id": event.recognition_id,
                "flag_type": event.flag_type,
                "severity": event.severity.value,
                "action_taken": event.action_taken,
                "redaction_applied": event.redaction_applied,
            }
        )

    def log_theme_extraction(
        self,
        recognition_id: str,
        themes: List[ThemeExtraction],
        model_version: str = "claude-3-5-sonnet",
    ) -> None:
        """Log theme extraction result.

        Args:
            recognition_id: ID of recognition
            themes: Extracted themes
            model_version: Model used for extraction
        """
        self._append_event(
            {
                "event_type": "theme_extraction",
                "timestamp": datetime.now().isoformat(),
                "recognition_id": recognition_id,
                "theme_count": len(themes),
                "themes": [t.to_dict() for t in themes],
                "model_version": model_version,
            }
        )

    def log_scoring_decision(
        self,
        recipient_id: str,
        person_confidence: float,
        reason_confidence: float,
        overall_confidence: float,
        evidence: Dict[str, Any],
    ) -> None:
        """Log scoring decision.

        Args:
            recipient_id: Employee ID
            person_confidence: Person confidence score
            reason_confidence: Reason confidence score
            overall_confidence: Overall confidence score
            evidence: Evidence dictionary
        """
        self._append_event(
            {
                "event_type": "scoring_decision",
                "timestamp": datetime.now().isoformat(),
                "recipient_id": recipient_id,
                "person_confidence": person_confidence,
                "reason_confidence": reason_confidence,
                "overall_confidence": overall_confidence,
                "evidence": evidence,
            }
        )

    def log_recommendation_generated(self, recommendation: RecommendationOutput) -> None:
        """Log recommendation generation.

        Args:
            recommendation: RecommendationOutput generated
        """
        self._append_event(
            {
                "event_type": "recommendation_generated",
                "timestamp": recommendation.timestamp.isoformat(),
                "person_id": recommendation.person_id,
                "person_name": recommendation.person_name,
                "confidence_level": recommendation.confidence_level,
                "safe_to_show": recommendation.safe_to_show,
                "reason": recommendation.reason,
            }
        )

    def get_audit_trail(
        self, recipient_id: str, days: int = 90
    ) -> List[Dict[str, Any]]:
        """Retrieve audit trail for a recipient.

        Args:
            recipient_id: Employee ID
            days: Look back N days

        Returns:
            List of audit events for this recipient
        """
        cutoff = datetime.now().timestamp() - (days * 86400)
        events = []

        # Read all audit logs
        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            try:
                with open(log_file, "r") as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            event_time = datetime.fromisoformat(event["timestamp"])
                            if event_time.timestamp() >= cutoff:
                                # Filter for this recipient
                                if event.get("recipient_id") == recipient_id or event.get("person_id") == recipient_id:
                                    events.append(event)
            except Exception as e:
                print(f"Warning: Failed to read {log_file}: {e}")

        return sorted(events, key=lambda x: x["timestamp"])

    def get_guardrail_events_for_recognition(self, recognition_id: str) -> List[Dict[str, Any]]:
        """Get all guardrail events for a specific recognition.

        Args:
            recognition_id: Recognition ID

        Returns:
            List of guardrail events
        """
        events = []

        # Read all audit logs
        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            try:
                with open(log_file, "r") as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            if event.get("event_type") == "guardrail_decision" and event.get("recognition_id") == recognition_id:
                                events.append(event)
            except Exception as e:
                print(f"Warning: Failed to read {log_file}: {e}")

        return events

    def get_recommendations_for_person(
        self, person_id: str, days: int = 90
    ) -> List[Dict[str, Any]]:
        """Get all recommendations generated for a person.

        Args:
            person_id: Employee ID
            days: Look back N days

        Returns:
            List of recommendation events
        """
        cutoff = datetime.now().timestamp() - (days * 86400)
        events = []

        # Read all audit logs
        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            try:
                with open(log_file, "r") as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            if (event.get("event_type") == "recommendation_generated" and
                                event.get("person_id") == person_id):
                                event_time = datetime.fromisoformat(event["timestamp"])
                                if event_time.timestamp() >= cutoff:
                                    events.append(event)
            except Exception as e:
                print(f"Warning: Failed to read {log_file}: {e}")

        return sorted(events, key=lambda x: x["timestamp"], reverse=True)
