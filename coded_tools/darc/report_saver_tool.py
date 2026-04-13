"""
ReportSaverTool — Saves the final DARC report plus the original prompt under
run_archive/<timestamp>_<location>/ for testing and history.
"""

import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, Union

from neuro_san.interfaces.coded_tool import CodedTool


def _project_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _safe_folder_slug(raw: str, max_len: int = 48) -> str:
    s = raw.strip().replace(" ", "_")
    for c in '<>:"/\\|?*\n\r\t':
        s = s.replace(c, "")
    s = re.sub(r"_+", "_", s).strip("_") or "unknown"
    return s[:max_len]


class ReportSaverTool(CodedTool):
    """
    Writes prompt.txt, report.txt, and meta.json into a per-run folder under run_archive/.
    """

    ARCHIVE_SUBDIR = "run_archive"

    async def async_invoke(
        self,
        args: Dict[str, Any],
        sly_data: Dict[str, Any]
    ) -> Union[Dict[str, Any], str]:
        report_text = (args.get("report_text") or "").strip()
        if not report_text:
            return {"error": "No report_text provided to save"}

        location_raw = (args.get("location") or "Location").strip()
        location_slug = _safe_folder_slug(location_raw.replace(",", ""))
        prompt_text = (args.get("prompt_text") or "").strip()

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        base_dir = _project_root()
        archive_root = os.path.join(base_dir, self.ARCHIVE_SUBDIR)
        run_dir = os.path.join(archive_root, f"{timestamp}_{location_slug}")

        try:
            os.makedirs(run_dir, exist_ok=True)

            report_path = os.path.join(run_dir, "report.txt")
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_text)

            prompt_path = os.path.join(run_dir, "prompt.txt")
            with open(prompt_path, "w", encoding="utf-8") as f:
                f.write(prompt_text if prompt_text else "(no prompt_text passed)\n")

            meta = {
                "saved_at_utc": datetime.now(timezone.utc).isoformat(),
                "location": location_raw,
                "run_folder": run_dir,
                "files": {"prompt": "prompt.txt", "report": "report.txt"},
            }
            meta_path = os.path.join(run_dir, "meta.json")
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)

            return {
                "status": "success",
                "run_folder": run_dir,
                "report_file": report_path,
                "prompt_file": prompt_path,
                "message": f"Saved run to {run_dir}",
            }
        except OSError as e:
            return {"error": f"Failed to write report to disk: {str(e)}"}
