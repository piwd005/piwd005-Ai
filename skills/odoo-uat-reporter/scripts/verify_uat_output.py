"""Deterministic automated gatekeeper for UAT JSON results and .docx reports."""

import json
import os
import sys
import zipfile
from pathlib import Path
from docx import Document


def verify_uat_output(results_json_path: str, docx_path: str, shot_dir: str | None = None) -> tuple[bool, list[str]]:
    errors: list[str] = []
    res_p = Path(results_json_path)
    doc_p = Path(docx_path)

    if not res_p.is_file():
        return False, [f"Missing UAT results JSON: {res_p}"]

    try:
        data = json.loads(res_p.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, [f"Invalid JSON in {res_p}: {exc}"]

    menus = data.get("menus", [])
    workflows = data.get("workflows", [])
    mobile = data.get("mobile", [])
    dialogs = data.get("dialogs", [])
    toasts = data.get("toasts", [])

    if len(menus) == 0:
        errors.append("0 menu checks executed (menus == 0)")
    if len(workflows) == 0:
        errors.append("0 workflow steps executed (workflows == 0)")
    if len(mobile) == 0:
        errors.append("0 mobile (390x844) checks executed (mobile == 0)")

    # Ensure screenshots referenced by steps actually exist and are non-trivial
    base_shot = Path(shot_dir) if shot_dir else res_p.parent / "uat_shots"
    for bucket in (menus, workflows, mobile):
        for item in bucket:
            shot = item.get("screenshot")
            if shot:
                sp = Path(shot) if os.path.isabs(shot) else base_shot / shot
                if not sp.is_file():
                    errors.append(f"Missing screenshot file for '{item.get('name')}': {sp}")
                elif sp.stat().st_size < 4096:
                    errors.append(f"Screenshot too small/blank (<4KB) for '{item.get('name')}': {sp}")

    # Ensure PASS is not claimed when dialogs/toasts recorded an error for the same step name
    err_blobs = "\n".join(dialogs + toasts)
    for item in workflows + menus:
        if item.get("status") == "PASS" and item.get("name") and f"{item['name']}:" in err_blobs:
            errors.append(f"Step '{item['name']}' marked PASS despite recorded UI dialog/toast error")

    if not doc_p.is_file():
        errors.append(f"Missing .docx report: {doc_p}")
    else:
        if doc_p.stat().st_mtime < res_p.stat().st_mtime:
            errors.append(f"Stale .docx report ({doc_p} is older than {res_p} — forgot to regenerate!)")
        try:
            doc = Document(str(doc_p))
            if len(doc.tables) == 0:
                errors.append(f".docx report has 0 formatted tables: {doc_p}")
            with zipfile.ZipFile(doc_p, "r") as zf:
                media = [n for n in zf.namelist() if n.startswith("word/media/")]
            if len(media) == 0:
                errors.append(f".docx report has 0 embedded pictures (word/media/ empty): {doc_p}")
        except Exception as exc:
            errors.append(f"Corrupt or unreadable .docx ({doc_p}): {exc}")

    return len(errors) == 0, errors


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: verify_uat_output.py <results.json> <report.docx> [shot_dir]")
        sys.exit(2)
    ok, errs = verify_uat_output(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    if ok:
        print("UAT VERIFY: PASS (all automated completeness, freshness, and media checks passed)")
        sys.exit(0)
    print("UAT VERIFY: FAIL")
    for e in errs:
        print(f" - {e}")
    sys.exit(1)
