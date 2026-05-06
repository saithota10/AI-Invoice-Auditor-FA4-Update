"""
Human Feedback Persistence Manager
===================================
This module handles persisting human feedback (approvals, corrections, rejections)
to JSON files for audit trails and compliance reporting.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import uuid

from config.logging_config import get_logger

DEFAULT_FEEDBACK_DIR = "./outputs/feedback"
DEFAULT_AUDIT_TRAIL_FILE = "audit_trail.json"


class FeedbackManager:
    """
    Manages human feedback persistence for audit trails.

    Stores feedback in structured JSON files including:
    - Approvals
    - Corrections
    - Rejections
    - Notes/Comments
    """

    def __init__(self, feedback_dir: str = DEFAULT_FEEDBACK_DIR):
        """
        Initialize the FeedbackManager.

        Args:
            feedback_dir: Directory to store feedback files
        """
        self.feedback_dir = Path(feedback_dir)
        self.feedback_dir.mkdir(parents=True, exist_ok=True)
        self.logger = get_logger("FeedbackManager")

        self.audit_trail_path = self.feedback_dir / DEFAULT_AUDIT_TRAIL_FILE
        if not self.audit_trail_path.exists():
            self._initialize_audit_trail()

    def _initialize_audit_trail(self):
        """Initialize an empty audit trail file."""
        initial_data = {
            "created_at": datetime.now().isoformat(),
            "version": "1.0",
            "entries": [],
        }
        self._write_json(self.audit_trail_path, initial_data)
        self.logger.info(f"Initialized audit trail at {self.audit_trail_path}")

    def _write_json(self, path: Path, data: dict):
        """Write data to a JSON file."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

    def _read_json(self, path: Path) -> dict:
        """Read data from a JSON file."""
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        return json.loads(content)
            except (json.JSONDecodeError, Exception) as e:
                self.logger.warning(f"Error reading JSON file {path}: {e}")
        return {}

    def _generate_feedback_id(self) -> str:
        """Generate a unique feedback ID."""
        return f"FB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"

    def record_feedback(
        self,
        invoice_id: str,
        feedback_type: str,
        decision: str,
        original_data: Optional[Dict[str, Any]] = None,
        corrected_data: Optional[Dict[str, Any]] = None,
        user_notes: Optional[str] = None,
        reviewer_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Record human feedback for an invoice.

        Args:
            invoice_id: ID of the invoice being reviewed
            feedback_type: Type of feedback ('approval', 'correction', 'rejection', 'escalation')
            decision: Decision made ('approved', 'corrected', 'rejected', 'escalated')
            original_data: Original extracted/validated data
            corrected_data: Corrected data (if applicable)
            user_notes: Free-text notes from reviewer
            reviewer_id: ID of the reviewer
            metadata: Additional metadata

        Returns:
            Feedback ID
        """
        feedback_id = self._generate_feedback_id()

        feedback_entry = {
            "feedback_id": feedback_id,
            "invoice_id": invoice_id,
            "timestamp": datetime.now().isoformat(),
            "feedback_type": feedback_type,
            "decision": decision,
            "original_data": original_data or {},
            "corrected_data": corrected_data or {},
            "user_notes": user_notes,
            "reviewer_id": reviewer_id or "anonymous",
            "metadata": metadata or {},
            "changes_summary": self._summarize_changes(original_data, corrected_data),
        }

        invoice_feedback_file = self.feedback_dir / f"{invoice_id}_feedback.json"
        if invoice_feedback_file.exists():
            existing_data = self._read_json(invoice_feedback_file)
            existing_data.setdefault("feedback_history", []).append(feedback_entry)
            existing_data["last_updated"] = datetime.now().isoformat()
        else:
            existing_data = {
                "invoice_id": invoice_id,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                "feedback_history": [feedback_entry],
            }

        self._write_json(invoice_feedback_file, existing_data)

        self._append_to_audit_trail(feedback_entry)

        self.logger.info(
            f"Recorded {feedback_type} feedback for invoice {invoice_id} | "
            f"Decision: {decision} | Feedback ID: {feedback_id}"
        )

        return feedback_id

    def _summarize_changes(
        self, original: Optional[Dict], corrected: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Summarize the differences between original and corrected data.

        Args:
            original: Original data
            corrected: Corrected data

        Returns:
            Summary of changes
        """
        if not original or not corrected:
            return {"changes_detected": False}

        changes = {"changes_detected": False, "changed_fields": [], "field_changes": {}}

        all_keys = set(original.keys()) | set(corrected.keys())

        for key in all_keys:
            orig_val = original.get(key)
            corr_val = corrected.get(key)

            if orig_val != corr_val:
                changes["changes_detected"] = True
                changes["changed_fields"].append(key)
                changes["field_changes"][key] = {
                    "original": orig_val,
                    "corrected": corr_val,
                }

        return changes

    def _append_to_audit_trail(self, entry: Dict[str, Any]):
        """Append an entry to the audit trail."""
        audit_data = self._read_json(self.audit_trail_path)

        audit_entry = {
            "feedback_id": entry["feedback_id"],
            "invoice_id": entry["invoice_id"],
            "timestamp": entry["timestamp"],
            "feedback_type": entry["feedback_type"],
            "decision": entry["decision"],
            "reviewer_id": entry["reviewer_id"],
            "has_corrections": entry["changes_summary"].get("changes_detected", False),
        }

        audit_data.setdefault("entries", []).append(audit_entry)
        audit_data["last_updated"] = datetime.now().isoformat()
        audit_data["total_entries"] = len(audit_data["entries"])

        self._write_json(self.audit_trail_path, audit_data)

    def record_approval(
        self,
        invoice_id: str,
        validated_data: Dict[str, Any],
        user_notes: Optional[str] = None,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """
        Record an approval decision.

        Args:
            invoice_id: Invoice ID
            validated_data: The validated invoice data
            user_notes: Optional notes
            reviewer_id: Reviewer identifier

        Returns:
            Feedback ID
        """
        return self.record_feedback(
            invoice_id=invoice_id,
            feedback_type="approval",
            decision="approved",
            original_data=validated_data,
            corrected_data=validated_data,
            user_notes=user_notes,
            reviewer_id=reviewer_id,
        )

    def record_correction(
        self,
        invoice_id: str,
        original_data: Dict[str, Any],
        corrected_data: Dict[str, Any],
        user_notes: Optional[str] = None,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """
        Record a correction decision.

        Args:
            invoice_id: Invoice ID
            original_data: Original extracted data
            corrected_data: Human-corrected data
            user_notes: Optional notes explaining correction
            reviewer_id: Reviewer identifier

        Returns:
            Feedback ID
        """
        return self.record_feedback(
            invoice_id=invoice_id,
            feedback_type="correction",
            decision="corrected",
            original_data=original_data,
            corrected_data=corrected_data,
            user_notes=user_notes,
            reviewer_id=reviewer_id,
        )

    def record_rejection(
        self,
        invoice_id: str,
        rejected_data: Dict[str, Any],
        rejection_reason: str,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """
        Record a rejection decision.

        Args:
            invoice_id: Invoice ID
            rejected_data: The rejected invoice data
            rejection_reason: Reason for rejection
            reviewer_id: Reviewer identifier

        Returns:
            Feedback ID
        """
        return self.record_feedback(
            invoice_id=invoice_id,
            feedback_type="rejection",
            decision="rejected",
            original_data=rejected_data,
            user_notes=rejection_reason,
            reviewer_id=reviewer_id,
        )

    def record_escalation(
        self,
        invoice_id: str,
        invoice_data: Dict[str, Any],
        escalation_reason: str,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """
        Record an escalation request.

        Args:
            invoice_id: Invoice ID
            invoice_data: The invoice data being escalated
            escalation_reason: Reason for escalation
            reviewer_id: Reviewer identifier

        Returns:
            Feedback ID
        """
        return self.record_feedback(
            invoice_id=invoice_id,
            feedback_type="escalation",
            decision="escalated",
            original_data=invoice_data,
            user_notes=escalation_reason,
            reviewer_id=reviewer_id,
            metadata={"requires_attention": True},
        )

    def get_invoice_feedback_history(self, invoice_id: str) -> List[Dict[str, Any]]:
        """
        Get all feedback history for an invoice.

        Args:
            invoice_id: Invoice ID

        Returns:
            List of feedback entries
        """
        feedback_file = self.feedback_dir / f"{invoice_id}_feedback.json"
        if feedback_file.exists():
            data = self._read_json(feedback_file)
            return data.get("feedback_history", [])
        return []

    def get_audit_trail(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        feedback_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get audit trail entries with optional filters.

        Args:
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)
            feedback_type: Filter by feedback type

        Returns:
            List of audit trail entries
        """
        audit_data = self._read_json(self.audit_trail_path)
        entries = audit_data.get("entries", [])

        if start_date:
            entries = [e for e in entries if e["timestamp"] >= start_date]
        if end_date:
            entries = [e for e in entries if e["timestamp"] <= end_date]
        if feedback_type:
            entries = [e for e in entries if e["feedback_type"] == feedback_type]

        return entries

    def get_audit_statistics(self) -> Dict[str, Any]:
        """
        Get statistics from the audit trail.

        Returns:
            Dictionary with audit statistics
        """
        audit_data = self._read_json(self.audit_trail_path)
        entries = audit_data.get("entries", [])

        if not entries:
            return {
                "total_reviews": 0,
                "by_type": {},
                "by_decision": {},
                "correction_rate": 0.0,
            }

        by_type = {}
        by_decision = {}
        corrections = 0

        for entry in entries:
            fb_type = entry.get("feedback_type", "unknown")
            decision = entry.get("decision", "unknown")

            by_type[fb_type] = by_type.get(fb_type, 0) + 1
            by_decision[decision] = by_decision.get(decision, 0) + 1

            if entry.get("has_corrections", False):
                corrections += 1

        return {
            "total_reviews": len(entries),
            "by_type": by_type,
            "by_decision": by_decision,
            "correction_rate": corrections / len(entries) if entries else 0.0,
            "last_updated": audit_data.get("last_updated"),
        }


_feedback_manager = None


def get_feedback_manager() -> FeedbackManager:
    """Get the singleton FeedbackManager instance."""
    global _feedback_manager
    if _feedback_manager is None:
        _feedback_manager = FeedbackManager()
    return _feedback_manager
