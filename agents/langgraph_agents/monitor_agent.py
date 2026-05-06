"""
Monitor Agent for AI Invoice Auditor
=====================================
Persona: System Watchdog
Role: Watch for new invoices arriving in the incoming directory

This agent monitors the ./data/incoming/ folder for new invoice files
(PDF, DOCX, PNG, JPG) and triggers the LangGraph workflow when detected.
Uses the Watchdog library for efficient file system event handling.
"""

import time
import sys
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from config.logging_config import get_logger, log_workflow_event
from workflows.invoice_auditor_workflow import run_workflow

logger = get_logger("MonitorAgent")

WATCH_DIRECTORY = "./data/incoming"


class InvoiceHandler(FileSystemEventHandler):
    """Handles file system events for new invoices."""

    def on_created(self, event):
        if event.is_directory:
            return

        file_path = event.src_path
        file_name = os.path.basename(file_path)

        if file_name.lower().endswith((".pdf", ".docx", ".png", ".jpg", ".jpeg")):
            logger.info(f"New invoice detected: {file_name}")
            self.trigger_workflow(file_path)
        else:
            logger.warning(f"Unsupported file format detected: {file_name}")

    def trigger_workflow(self, file_path):
        """
        Passes the file path to the LangGraph workflow.
        Invokes the full invoice auditor pipeline.
        """
        logger.info(f"Initiating extraction workflow for: {file_path}")
        log_workflow_event(
            "monitor_detected",
            os.path.basename(file_path),
            {"source": "folder_watch", "path": file_path},
            logger,
        )

        try:
            result = run_workflow(file_path)

            invoice_id = result.get("invoice_data", {}).get("invoice_no", "UNKNOWN")
            recommendation = result.get("recommendation", "UNKNOWN")

            logger.info(f"Workflow completed for {file_path}")
            logger.info(f"   Invoice: {invoice_id}")
            logger.info(f"   Recommendation: {recommendation}")

            log_workflow_event(
                "monitor_completed",
                invoice_id,
                {
                    "recommendation": recommendation,
                    "issues": result.get("validation_summary", {}).get(
                        "total_issues", 0
                    ),
                },
                logger,
            )

            return result

        except Exception as e:
            logger.error(f"Workflow failed for {file_path}: {str(e)}")
            log_workflow_event(
                "monitor_error", os.path.basename(file_path), {"error": str(e)}, logger
            )
            return None


if __name__ == "__main__":
    if not os.path.exists(WATCH_DIRECTORY):
        os.makedirs(WATCH_DIRECTORY)
        logger.info(f"Created directory: {WATCH_DIRECTORY}")

    event_handler = InvoiceHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_DIRECTORY, recursive=False)

    logger.info(f"Monitoring folder: {WATCH_DIRECTORY}")
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Monitor stopped by user.")
    observer.join()
