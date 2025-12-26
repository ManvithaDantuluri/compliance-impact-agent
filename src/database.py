"""
Database handler for MySQL operations.
Manages all CRUD operations for documents, changes, and compliance data.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
import pymysql
from pymysql.cursors import DictCursor
from contextlib import contextmanager

from config.settings import settings

logger = logging.getLogger(__name__)


class DatabaseHandler:
    """Handles all database operations for the compliance system."""

    def __init__(self):
        self.connection_params = {
            "host": settings.MYSQL_HOST,
            "port": settings.MYSQL_PORT,
            "user": settings.MYSQL_USER,
            "password": settings.MYSQL_PASSWORD,
            "database": settings.MYSQL_DATABASE,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
        }
        logger.info("Database handler initialized")

    # --------------------------------------------------
    # CONNECTION
    # --------------------------------------------------
    @contextmanager
    def get_connection(self):
        connection = pymysql.connect(**self.connection_params)
        try:
            yield connection
            connection.commit()
        except Exception as e:
            connection.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            connection.close()

    # --------------------------------------------------
    # DOCUMENTS
    # --------------------------------------------------
    def insert_document(self, doc_data: Dict) -> None:
        doc_data.setdefault("file_type", "text/plain")
        doc_data.setdefault("size_bytes", 0)
        doc_data.setdefault("status", "completed")
        doc_data.setdefault("version", 1)

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO documents
                    (id, name, file_type, gdrive_id, file_path,
                     content_hash, size_bytes, version, status)
                    VALUES (%(id)s, %(name)s, %(file_type)s, %(gdrive_id)s,
                            %(file_path)s, %(content_hash)s,
                            %(size_bytes)s, %(version)s, %(status)s)
                    """,
                    doc_data,
                )

    def update_document(self, doc_id: str, updates: Dict) -> None:
        if not updates:
            return

        keys = ", ".join(f"{k}=%s" for k in updates)
        values = list(updates.values()) + [doc_id]

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"UPDATE documents SET {keys} WHERE id=%s",
                    values,
                )

    def get_document_by_gdrive_id(self, gdrive_id: str) -> Optional[Dict]:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM documents WHERE gdrive_id=%s",
                    (gdrive_id,),
                )
                return cursor.fetchone()

    def list_all_documents(self, limit: int = 50) -> List[Dict]:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT * FROM documents
                    ORDER BY modified_at DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return cursor.fetchall()

    # --------------------------------------------------
    # DOCUMENT VERSIONS
    # --------------------------------------------------
    def insert_document_version(
        self,
        doc_id: str,
        version: int,
        content_hash: str,
        content_text: str,
    ) -> None:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO document_versions
                    (document_id, version, content_hash, content_text)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (doc_id, version, content_hash, content_text),
                )

    def get_document_version_content(
        self, doc_id: str, version: int
    ) -> Optional[str]:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT content_text
                    FROM document_versions
                    WHERE document_id=%s AND version=%s
                    """,
                    (doc_id, version),
                )
                row = cursor.fetchone()
                return row["content_text"] if row else None

    # --------------------------------------------------
    # CHANGE LOGS
    # --------------------------------------------------
    def insert_change_log(
        self,
        doc_id: str,
        change_type: str,
        old_version: Optional[int],
        new_version: int,
        change_summary: str,
        diff_text: Optional[str],
    ) -> int:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO change_logs
                    (document_id, change_type, old_version,
                     new_version, change_summary, diff_text)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        doc_id,
                        change_type,
                        old_version,
                        new_version,
                        change_summary,
                        diff_text,
                    ),
                )
                return cursor.lastrowid

    def get_recent_changes(
        self,
        limit: int = 50,
        days: int = 7,
        change_types: Optional[List[str]] = None,
    ) -> List[Dict]:
        sql = """
        SELECT cl.*, d.name AS document_name
        FROM change_logs cl
        JOIN documents d ON cl.document_id = d.id
        WHERE cl.detected_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
        """
        params = [days]

        if change_types:
            sql += " AND cl.change_type IN %s"
            params.append(tuple(change_types))

        sql += " ORDER BY cl.detected_at DESC LIMIT %s"
        params.append(limit)

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    # --------------------------------------------------
    # COMPLIANCE IMPACT
    # --------------------------------------------------
    def insert_compliance_impact(
        self,
        change_log_id: int,
        doc_id: str,
        impact_data: Dict,
    ) -> int:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO compliance_impacts
                    (change_log_id, document_id, impact_level,
                     affected_policies, affected_departments,
                     compliance_areas, risk_assessment,
                     recommended_actions, stakeholders_to_notify)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        change_log_id,
                        doc_id,
                        impact_data.get("impact_level", "medium"),
                        ",".join(impact_data.get("affected_policies", [])),
                        ",".join(impact_data.get("affected_departments", [])),
                        ",".join(impact_data.get("compliance_areas", [])),
                        impact_data.get("risk_assessment", ""),
                        "\n".join(impact_data.get("recommended_actions", [])),
                        ",".join(
                            impact_data.get("stakeholders_to_notify", [])
                        ),
                    ),
                )
                return cursor.lastrowid

    def get_compliance_impacts(
        self,
        limit: int = 50,
        impact_level: Optional[List[str]] = None,
    ) -> List[Dict]:
        sql = """
        SELECT ci.*, d.name AS document_name
        FROM compliance_impacts ci
        JOIN documents d ON ci.document_id = d.id
        """
        params = []

        if impact_level:
            sql += " WHERE ci.impact_level IN %s"
            params.append(tuple(impact_level))

        sql += " ORDER BY ci.analysis_completed_at DESC LIMIT %s"
        params.append(limit)

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    # --------------------------------------------------
    # STAKEHOLDERS
    # --------------------------------------------------
    def get_stakeholders(self, active_only: bool = True) -> List[Dict]:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                if active_only:
                    cursor.execute(
                        "SELECT * FROM stakeholders WHERE active=TRUE"
                    )
                else:
                    cursor.execute("SELECT * FROM stakeholders")
                return cursor.fetchall()

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------
    def get_dashboard_stats(self) -> Dict:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                stats = {}

                cursor.execute("SELECT COUNT(*) c FROM documents")
                stats["total_documents"] = cursor.fetchone()["c"]

                cursor.execute(
                    """
                    SELECT COUNT(*) c FROM change_logs
                    WHERE detected_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                    """
                )
                stats["recent_changes"] = cursor.fetchone()["c"]

                cursor.execute(
                    """
                    SELECT COUNT(*) c FROM compliance_impacts
                    WHERE impact_level='critical'
                    """
                )
                stats["critical_impacts"] = cursor.fetchone()["c"]

                cursor.execute(
                    """
                    SELECT COUNT(*) c FROM notifications
                    WHERE status='pending'
                    """
                )
                stats["pending_notifications"] = cursor.fetchone()["c"]

                return stats
