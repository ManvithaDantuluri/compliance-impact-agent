"""
Main Pathway pipeline for real-time document monitoring and processing.
Watches Google Drive folder for changes and triggers compliance analysis.
"""

import os
import time
import logging
import hashlib
from datetime import datetime
from typing import Dict, List, Optional
import io

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from config.settings import settings
from src.database import DatabaseHandler
from src.rag_engine import RAGEngine
from src.change_detector import ChangeDetector
from src.agent import ComplianceAgent
from src.notification_service import NotificationService
from src.severity import calculate_severity


# ---------------------------------------------------
# Logging
# ---------------------------------------------------
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------
# Google Drive Connector
# ---------------------------------------------------
class GoogleDriveConnector:
    def __init__(self):
        self.credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_CREDENTIALS_PATH,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        self.service = build("drive", "v3", credentials=self.credentials)
        self.folder_id = settings.GOOGLE_DRIVE_FOLDER_ID

    def list_files(self) -> List[Dict]:
        query = f"'{self.folder_id}' in parents and trashed=false"
        result = (
            self.service.files()
            .list(
                q=query,
                fields="files(id,name,mimeType,modifiedTime,size)",
            )
            .execute()
        )
        return result.get("files", [])

    def download_file(self, file_id: str, file_name: str, mime_type: str) -> Optional[str]:
        """
        Handles BOTH:
        - Google Docs → export
        - Binary/text files → download
        """
        os.makedirs(settings.CACHE_PATH, exist_ok=True)
        path = os.path.join(settings.CACHE_PATH, file_name)

        try:
            if mime_type == "application/vnd.google-apps.document":
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType="text/plain",
                )
            else:
                request = self.service.files().get_media(fileId=file_id)

            with io.FileIO(path, "wb") as fh:
                downloader = MediaIoBaseDownload(fh, request)
                done = False
                while not done:
                    _, done = downloader.next_chunk()

            return path
        except Exception as e:
            logger.error(f"Download failed for {file_name}: {e}")
            return None

    def get_file_content(self, path: str) -> Optional[str]:
        try:
            return open(path, encoding="utf-8").read()
        except Exception as e:
            logger.error(f"Read failed: {e}")
            return None


# ---------------------------------------------------
# Compliance Pipeline
# ---------------------------------------------------
class CompliancePipeline:
    def __init__(self):
        self.db = DatabaseHandler()
        self.gdrive = GoogleDriveConnector()
        self.rag = RAGEngine()
        self.detector = ChangeDetector()
        self.agent = ComplianceAgent()
        self.notify = NotificationService()

        logger.info("Compliance Pipeline initialized")

    # -----------------------------------------------
    def process_document(self, file_info: Dict):
        file_id = file_info["id"]
        name = file_info["name"]
        mime = file_info["mimeType"]

        logger.info(f"Processing: {name}")

        path = self.gdrive.download_file(file_id, name, mime)
        if not path:
            return

        content = self.gdrive.get_file_content(path)
        if not content:
            return

        existing = self.db.get_document_by_gdrive_id(file_id)

        # ---------------- NEW DOCUMENT ----------------
        if not existing:
            logger.info("New document detected")
            self._handle_new(file_info, content, path)
            return

        # -------------- EXISTING DOCUMENT -------------
        old_content = self.db.get_document_version_content(
            existing["id"], existing["version"]
        )

        change = self.detector.detect_change(content, old_content)

        if change["change_type"] == "UNCHANGED":
            logger.info("No change detected")
            return

        logger.info("Document UPDATED")
        self._handle_update(existing, old_content, content, change, file_info)

    # -----------------------------------------------
    def _handle_new(self, file_info, content, path):
        doc_id = file_info["id"]
        hash_ = hashlib.sha256(content.encode()).hexdigest()

        self.db.insert_document(
            {
                "id": doc_id,
                "name": file_info["name"],
                "gdrive_id": doc_id,
                "file_path": path,
                "content_hash": hash_,
                "version": 1,
                "status": "completed",
            }
        )

        self.db.insert_document_version(doc_id, 1, hash_, content)

        change_id = self.db.insert_change_log(
            doc_id, "created", None, 1, "Initial upload", None
        )

        impact = self.agent.analyze_new_document(content, file_info["name"])
        self.db.insert_compliance_impact(change_id, doc_id, impact)

    # -----------------------------------------------
    def _handle_update(self, existing, old, new, change, file_info):
        doc_id = existing["id"]
        new_version = existing["version"] + 1
        new_hash = change["new_hash"]

        self.db.update_document(
            doc_id,
            {
                "content_hash": new_hash,
                "version": new_version,
                "modified_at": datetime.now(),
            },
        )

        self.db.insert_document_version(doc_id, new_version, new_hash, new)

        change_id = self.db.insert_change_log(
            doc_id,
            "modified",
            existing["version"],
            new_version,
            "Policy content updated",
            change.get("diff_text"),
        )

        # 🔹 RULE SIGNALS (NOT FINAL)
        severity_signals = calculate_severity(old, new)

        # 🔹 AI ANALYSIS (PRIMARY DECISION MAKER)
        impact = self.agent.analyze_document_change(
            old,
            new,
            change,
            file_info["name"],
            [],
        )

        # 🔹 Augment risk explanation with signals
        impact["risk_assessment"] += (
            "\n\n[Automated Severity Signals]\n"
            f"Critical hits: {severity_signals['signals']['critical_hits']}\n"
            f"High-risk hits: {severity_signals['signals']['high_hits']}\n"
            f"Text change ratio: {severity_signals['signals']['text_change_ratio']:.2f}"
        )

        self.db.insert_compliance_impact(change_id, doc_id, impact)

        if impact["impact_level"] in ["high", "critical"]:
            self.notify.send_notifications(change_id, impact, file_info["name"])

    # -----------------------------------------------
    def run(self):
        logger.info("Pipeline running...")
        while True:
            try:
                for f in self.gdrive.list_files():
                    self.process_document(f)
            except Exception as e:
                logger.error(f"Pipeline loop error: {e}")
            time.sleep(settings.CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    CompliancePipeline().run()
