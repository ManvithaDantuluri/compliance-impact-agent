# src/change_detector.py

import hashlib
import difflib
from typing import Optional, Dict


class ChangeDetector:
    """
    Detects document changes and produces human-readable summaries.
    """

    def compute_hash(self, content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def detect_change(
        self,
        new_content: str,
        old_content: Optional[str] = None,
    ) -> Dict:
        new_hash = self.compute_hash(new_content)

        if old_content is None:
            return {
                "change_type": "NEW",
                "summary": "New document added",
                "diff": None,
                "new_hash": new_hash,
            }

        old_hash = self.compute_hash(old_content)

        if new_hash == old_hash:
            return {
                "change_type": "UNCHANGED",
                "summary": "No changes detected",
                "diff": None,
                "new_hash": new_hash,
            }

        diff = list(
            difflib.unified_diff(
                old_content.splitlines(),
                new_content.splitlines(),
                lineterm=""
            )
        )

        return {
            "change_type": "UPDATED",
            "summary": f"{len(diff)} lines changed",
            "diff": "\n".join(diff),
            "new_hash": new_hash,
        }
