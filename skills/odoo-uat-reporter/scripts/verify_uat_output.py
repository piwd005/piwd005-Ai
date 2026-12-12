"""Deterministic automated gatekeeper for UAT JSON results and .docx reports."""

import json
import os
import re
import sys
import zipfile
from pathlib import Path
from docx import Document

_URL_RE = re.compile(r"(?:https?://\S+|localhost:\d+|127\.0\.0\.1:\d+)", re.I)


def _extract_docx_text(doc: Document) -> str:
    chunks = [p.text for p in doc.paragraphs if p.text]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                if cell.text:
                    chunks.append(cell.text)
    return "\n".join(chunks)


def verify_uat_output(
    results_json_path: str,
    docx_path: str,
    shot_dir: str | None = None,
    no_url_db: bool = False,
    forbidden_terms: list[str] | None = None,
    discover_json: str | None = None,
) -> tuple[bool, list[str]]:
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
    defect_shots = 0
    for bucket in (menus, workflows, mobile):
        for item in bucket:
            shot = item.get("screenshot")
            if shot:
                sp = Path(shot) if os.path.isabs(shot) else base_shot / shot
                if not sp.is_file():
                    errors.append(f"Missing screenshot file for '{item.get('name')}': {sp}")
                elif sp.stat().st_size < 4096:
                    errors.append(f"Screenshot too small/blank (<4KB) for '{item.get('name')}': {sp}")
                elif item.get("status") in ("FAIL", "BLOCKED"):
                    defect_shots += 1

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
            defect_count = sum(
                1 for b in (menus, workflows, mobile) for it in b if it.get("status") in ("FAIL", "BLOCKED")
            )
            if len(media) == 0 and defect_count > 0:
                errors.append(f".docx report has 0 embedded pictures despite {defect_count} FAIL/BLOCKED items: {doc_p}")
            elif defect_shots > 0 and len(media) < defect_shots:
                errors.append(
                    f".docx embeds only {len(media)} picture(s) while {defect_shots} FAIL/BLOCKED item(s) reference screenshots"
                )

            if no_url_db or forbidden_terms:
                doc_text = _extract_docx_text(doc)
                if no_url_db:
                    m = _URL_RE.search(doc_text)
                    if m:
                        errors.append(f"Privacy leak in .docx (--no-url-db): URL found -> '{m.group(0)}'")
                for term in forbidden_terms or []:
                    if term and term in doc_text:
                        errors.append(f"Privacy leak in .docx: forbidden term '{term}' found")
        except Exception as exc:
            errors.append(f"Corrupt or unreadable .docx ({doc_p}): {exc}")

    # Optional coverage check against uat-discover JSON
    if discover_json:
        disc_p = Path(discover_json)
        if not disc_p.is_file():
            errors.append(f"Missing discover JSON: {disc_p}")
        else:
            disc = json.loads(disc_p.read_text(encoding="utf-8"))
            corpus = "\n".join(
                f"{it.get('name', '')} {it.get('detail', '')}"
                for b in (menus, workflows, mobile)
                for it in b
            ).lower()
            for r in disc.get("reports", []):
                rname = (r.get("name") or r.get("report_name") or "").strip()
                if rname and rname.lower() not in corpus and (r.get("report_name") or "").lower() not in corpus:
                    errors.append(f"Uncovered discovered report in UAT results: '{rname}'")
            for w in disc.get("wizards", []):
                wcls = w.get("class", "")
                if wcls and wcls.lower() not in corpus and "wizard" not in corpus:
                    errors.append(f"Uncovered discovered wizard class in UAT results: '{wcls}'")

    return len(errors) == 0, errors


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Verify UAT JSON results and .docx report completeness and privacy.")
    parser.add_argument("results_json", help="Path to uat_results.json")
    parser.add_argument("report_docx", help="Path to generated .docx report")
    parser.add_argument("shot_dir", nargs="?", default=None, help="Optional screenshot directory override")
    parser.add_argument("--no-url-db", action="store_true", help="Fail if any URL (http/localhost/127.0.0.1) leaks into .docx text/tables")
    parser.add_argument("--forbid", action="append", default=[], help="Forbidden string (e.g. database name) that must not appear in .docx")
    parser.add_argument("--discover", default=None, help="Optional uat-discover JSON path to enforce report/wizard coverage")
    args = parser.parse_args()

    ok, errs = verify_uat_output(
        args.results_json,
        args.report_docx,
        args.shot_dir,
        no_url_db=args.no_url_db,
        forbidden_terms=args.forbid,
        discover_json=args.discover,
    )
    if ok:
        print("UAT VERIFY: PASS (all automated completeness, freshness, privacy, and media checks passed)")
        sys.exit(0)
    print("UAT VERIFY: FAIL")
    for e in errs:
        print(f" - {e}")
    sys.exit(1)
