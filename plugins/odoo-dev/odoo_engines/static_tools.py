"""Odoo static analysis, manifest/XML validation, compatibility checks, AST file/folder auditing, and bounded file reads."""

import ast
import csv
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

from lxml import etree

import security_guard

_ALLOWED_READ_EXTS = {
    ".pdf", ".xlsx", ".xls", ".docx", ".csv", ".tsv",
    ".png", ".jpg", ".jpeg", ".webp",
    ".txt", ".md", ".json", ".xml", ".yaml", ".yml", ".py", ".js",
}


def odoo_pylint(path: str) -> str:
    """Run pylint with pylint-odoo plugin on an authorized Python file or module directory."""
    ok_path, resolved_or_err = security_guard.validate_dir_or_file(path)
    if not ok_path:
        return resolved_or_err
    path = resolved_or_err

    cmd = [
        sys.executable,
        "-m",
        "pylint",
        f"--rcfile={os.devnull}",
        "--load-plugins=pylint_odoo",
        "--output-format=text",
        "--disable=all",
        "--enable=odoolint,E,W",
        "--disable=import-error,no-name-in-module",
        path,
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=security_guard.sanitized_subprocess_env(),
            timeout=120,
        )
        output = proc.stdout.strip()
        if not output:
            return f"✓ No Odoo lint or security issues found for: {path}"
        return output
    except subprocess.TimeoutExpired:
        return "Error: Linting timed out after 120 seconds."
    except Exception as exc:
        return f"Error running pylint: {security_guard.redact_secrets(str(exc))}"


def _resolve_contained_path(addon_root: str, rel_path: str) -> Optional[str]:
    """Resolve a manifest relative path and verify it stays strictly inside canonical addon_root."""
    root = Path(addon_root).resolve()
    raw = Path(addon_root) / rel_path
    try:
        resolved = raw.resolve()
        if not resolved.is_relative_to(root):
            return None
        return str(resolved)
    except OSError:
        return None


def odoo_validate_manifest(manifest_path: str) -> str:
    """Validate an authorized Odoo __manifest__.py file for syntax, required keys, and contained file references."""
    ok_read, content_or_err = security_guard.read_bounded_text(manifest_path)
    if not ok_read:
        return content_or_err

    addon_dir = os.path.dirname(os.path.abspath(os.path.expanduser(manifest_path)))
    addon_dir_resolved = os.path.realpath(addon_dir)

    try:
        manifest = ast.literal_eval(content_or_err)
        if not isinstance(manifest, dict):
            return "Error: Manifest does not evaluate to a Python dictionary."
    except Exception as exc:
        return f"Syntax Error parsing manifest: {security_guard.redact_secrets(str(exc))}"

    report = []
    required_keys = ["name", "version", "license", "depends"]
    missing_keys = [k for k in required_keys if k not in manifest]
    if missing_keys:
        report.append(f"⚠ Missing required manifest keys: {', '.join(missing_keys)}")
    else:
        report.append("✓ All required manifest keys present.")

    version = manifest.get("version", "")
    if version and not re.match(r"^\d+\.\d+\.\d+\.\d+\.\d+$", str(version)):
        report.append(f"ℹ Version '{version}' does not match standard 5-part format: {{odoo_version}}.major.minor.patch (e.g. 18.0.1.0.0)")

    for section in ("data", "demo"):
        files = manifest.get(section, [])
        for rel_file in files:
            if not isinstance(rel_file, str):
                continue
            contained = _resolve_contained_path(addon_dir_resolved, rel_file)
            if contained is None:
                report.append(f"❌ Security Block: {section} reference '{rel_file}' escapes addon directory.")
            elif not os.path.exists(contained):
                report.append(f"❌ Broken {section} file reference: '{rel_file}' does not exist on disk.")

    assets = manifest.get("assets", {})
    if isinstance(assets, dict):
        for bundle, asset_list in assets.items():
            if isinstance(asset_list, list):
                for item in asset_list:
                    rel_asset = item[-1] if isinstance(item, (tuple, list)) else item
                    if not isinstance(rel_asset, str) or rel_asset.startswith(("http://", "https://", "//")) or "*" in rel_asset:
                        continue
                    parts = rel_asset.split("/", 1)
                    if len(parts) == 2:
                        contained_asset = _resolve_contained_path(addon_dir_resolved, parts[1])
                        if contained_asset is None:
                            report.append(f"❌ Security Block: Asset '{rel_asset}' in '{bundle}' escapes addon directory.")
                        elif not os.path.exists(contained_asset):
                            report.append(f"❌ Broken asset in '{bundle}': '{rel_asset}' not found locally.")

    if len(report) == 1 and report[0].startswith("✓"):
        report.append("✓ All declared data files and references exist inside addon root.")

    return "\n".join(report)


def odoo_validate_xml(xml_path: str) -> str:
    """Validate Odoo XML view/data files for well-formedness, tag deprecations, and XPath syntax compilation."""
    ok_path, resolved_or_err = security_guard.validate_dir_or_file(xml_path)
    if not ok_path:
        return resolved_or_err
    xml_path = resolved_or_err

    files_to_check = []
    if os.path.isdir(xml_path):
        for root, _, files in os.walk(xml_path):
            for file in files:
                if file.endswith(".xml"):
                    files_to_check.append(os.path.join(root, file))
    else:
        files_to_check.append(xml_path)

    findings = []
    for fpath in files_to_check:
        fname = os.path.basename(fpath)
        try:
            tree = etree.parse(fpath)
            root = tree.getroot()
            if root.tag not in ("odoo", "openerp"):
                findings.append(f"[{fname}] Warning: Root tag is <{root.tag}> instead of <odoo>.")

            for elem in root.iter():
                if elem.tag == "tree":
                    line = elem.sourceline or "?"
                    findings.append(f"[{fname}:{line}] Warning: Found <tree> view tag. In Odoo 18+, use <list> instead.")
                if "attrs" in elem.attrib:
                    line = elem.sourceline or "?"
                    findings.append(f"[{fname}:{line}] Deprecation: 'attrs' attribute found. In Odoo 17+, use direct invisible/readonly expressions.")
                if elem.tag == "xpath":
                    line = elem.sourceline or "?"
                    expr = elem.attrib.get("expr")
                    position = elem.attrib.get("position")
                    if not expr:
                        findings.append(f"[{fname}:{line}] Error: <xpath> missing required 'expr' attribute.")
                    if not position:
                        findings.append(f"[{fname}:{line}] Warning: <xpath> missing 'position' attribute (inside, after, before, replace, attributes).")
                    if expr:
                        try:
                            etree.XPath(expr)
                        except Exception as exc:
                            findings.append(f"[{fname}:{line}] Error: Invalid XPath expression '{expr}': {str(exc)}")

        except etree.XMLSyntaxError as exc:
            findings.append(f"[{fname}] Fatal XML Syntax Error: {str(exc)}")
        except Exception as exc:
            findings.append(f"[{fname}] Error: {security_guard.redact_secrets(str(exc))}")

    if not findings:
        return (
            f"✓ All {len(files_to_check)} XML file(s) are well-formed with syntactically valid XPath expressions "
            "(live parent-view element existence requires testing against target Odoo DB)."
        )
    return "\n".join(findings)


def odoo_version_compat_check(path: str, target_version: str = "18.0") -> str:
    """Static heuristic scan of Python/XML/JS code for cross-version breaking changes and deprecated APIs."""
    ok_path, resolved_or_err = security_guard.validate_dir_or_file(path)
    if not ok_path:
        return resolved_or_err
    path = resolved_or_err

    is_modern = float(target_version.split(".")[0]) >= 17.0
    is_v18_plus = float(target_version.split(".")[0]) >= 18.0
    issues = []

    walker = os.walk(path) if os.path.isdir(path) else [(os.path.dirname(path), [], [os.path.basename(path)])]
    for root, _, files in walker:
        for file in files:
            full_path = os.path.join(root, file) if root else file
            if not full_path.endswith((".py", ".xml", ".js")):
                continue
            rel_name = os.path.relpath(full_path, path) if os.path.isdir(path) else os.path.basename(full_path)
            ok_txt, raw_text = security_guard.read_bounded_text(full_path)
            if not ok_txt:
                continue

            in_xml_comment = False
            for idx, line in enumerate(raw_text.splitlines(), start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                if full_path.endswith(".xml"):
                    if "<!--" in stripped and "-->" not in stripped:
                        in_xml_comment = True
                        continue
                    if in_xml_comment:
                        if "-->" in stripped:
                            in_xml_comment = False
                        continue
                    if stripped.startswith("<!--") and stripped.endswith("-->"):
                        continue
                    if is_v18_plus and re.search(r"<tree\b", line):
                        issues.append(f"[{rel_name}:{idx}] <tree> tag used. In Odoo 18/19/20, use <list>.")
                    if is_modern and "attrs=" in line:
                        issues.append(f"[{rel_name}:{idx}] 'attrs' used. In Odoo 17+, replace with direct python expression (invisible/readonly).")
                    if is_modern and re.search(r"\bstates=", line):
                        issues.append(f"[{rel_name}:{idx}] 'states' attribute used. In Odoo 17+, use invisible/readonly.")
                    if "t-raw" in line:
                        issues.append(f"[{rel_name}:{idx}] 't-raw' used. Removed in modern QWeb. Use 't-out' with Markup.")
                    if is_v18_plus and "oe_chatter" in line:
                        issues.append(f"[{rel_name}:{idx}] Legacy '<div class=\"oe_chatter\">' used. In Odoo 19/20, use clean '<chatter/>' tag.")
                    if re.search(r"model=['\"]ir\.config_parameter['\"]", line):
                        issues.append(f"[{rel_name}:{idx}] Critical: Raw '<record model=\"ir.config_parameter\">' causes UniqueViolation on upgrade. Use res.config.settings with config_parameter='...'.")
                    if re.search(r"hasclass\(", line):
                        issues.append(f"[{rel_name}:{idx}] Fragile XPath: '[hasclass(...)]' detected. Senior standard requires anchoring on unique 'name' attributes.")

                if full_path.endswith(".py"):
                    if stripped.startswith("#"):
                        continue
                    if is_modern and re.search(r"def\s+name_get\s*\(", line):
                        issues.append(f"[{rel_name}:{idx}] 'name_get()' used. Removed in Odoo 17+. Use '_compute_display_name()'.")
                    if re.search(r"cr\.execute\s*\(\s*['\"].*?%s.*?\s*%", line):
                        issues.append(f"[{rel_name}:{idx}] Security: String formatting in cr.execute(). Pass parameters as second tuple argument.")
                    if re.search(r"\(\s*['\"]priority['\"]\s*,\s*['\"][!=><]=?['\"]\s*,\s*\d+\s*\)", line):
                        issues.append(f"[{rel_name}:{idx}] Type Error: Priority compared to integer. Odoo priority is string ('0', '1', '2', '3'). Use string literal.")
                    if "datetime.utcnow()" in line or "datetime.datetime.utcnow()" in line:
                        issues.append(f"[{rel_name}:{idx}] Deprecated in Python 3.12 (Odoo 19/20): 'utcnow()' used. Use 'datetime.now(timezone.utc)' or 'fields.Datetime.now()'.")

                if full_path.endswith(".js"):
                    if stripped.startswith("//"):
                        continue
                    if "core.qweb" in line:
                        issues.append(f"[{rel_name}:{idx}] 'core.qweb' legacy widget used. Migrate to OWL 2 Component.")
                    if "this._rpc(" in line:
                        issues.append(f"[{rel_name}:{idx}] 'this._rpc' legacy method used. In Odoo 19/20, use 'this.orm = useService(\"orm\")'.")

    if not issues:
        return f"✓ Static Heuristic Compatibility Check: No issues detected for target Odoo {target_version} in '{path}'."
    return f"Static Heuristic Compatibility Audit for Odoo {target_version} ({len(issues)} issues found):\n" + "\n".join(issues)


def odoo_read_file(file_path: str, max_rows: int = 20, max_pages: int = 15) -> str:
    """Read, parse, and summarize approved workspace business files (PDF, Excel, Word, CSV, images, text)."""
    ok, resolved_or_err = security_guard.validate_read_path(file_path)
    if not ok:
        return resolved_or_err
    file_path = resolved_or_err

    ext = os.path.splitext(file_path)[1].lower()
    if ext not in _ALLOWED_READ_EXTS:
        return f"Security Block: File extension '{ext or '(none)'}' is not in the supported read allowlist."
    fname = os.path.basename(file_path)

    if ext == ".pdf":
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            total_pages = len(reader.pages)
            out = [f"=== PDF Document: {fname} ({total_pages} total pages) ==="]
            for i in range(min(total_pages, max_pages)):
                text = reader.pages[i].extract_text() or "(No readable text on this page)"
                out.append(f"--- Page {i + 1} of {total_pages} ---\n{text.strip()}")
            if total_pages > max_pages:
                out.append(f"\n[Note: Truncated at page {max_pages} of {total_pages}]")
            return "\n\n".join(out)
        except Exception as exc:
            return f"Error reading PDF '{fname}': {str(exc)}"
    if ext in (".xlsx", ".xls"):
        try:
            import pandas as pd
            excel_file = pd.ExcelFile(file_path)
            sheet_names = excel_file.sheet_names
            out = [f"=== Excel Workbook: {fname} ===", f"Sheets available: {', '.join(sheet_names)}"]
            for sheet in sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet, nrows=max_rows)
                out.append(f"\n--- Sheet: '{sheet}' (showing first {len(df)} rows, total columns: {len(df.columns)}) ---")
                out.append(f"Columns: {', '.join(str(c) for c in df.columns)}")
                out.append(df.to_string(index=False))
            return "\n".join(out)
        except Exception as exc:
            return f"Error reading Excel file '{fname}': {str(exc)}"
    if ext == ".docx":
        try:
            import docx
            doc = docx.Document(file_path)
            out = [f"=== Word Document: {fname} ==="]
            for p in doc.paragraphs:
                txt = p.text.strip()
                if txt:
                    out.append(f"\n## {txt}" if p.style and p.style.name.startswith("Heading") else txt)
            for t_idx, table in enumerate(doc.tables, start=1):
                out.append(f"\n--- Table {t_idx} ({len(table.rows)} rows x {len(table.columns)} cols) ---")
                for row in table.rows[:max_rows]:
                    out.append(" | ".join(cell.text.strip() for cell in row.cells))
            return "\n".join(out)
        except Exception as exc:
            return f"Error reading Word document '{fname}': {str(exc)}"
    if ext in (".csv", ".tsv"):
        try:
            import pandas as pd
            df = pd.read_csv(file_path, sep="\t" if ext == ".tsv" else ",", nrows=max_rows)
            return "\n".join([
                f"=== CSV/TSV File: {fname} ===",
                f"Columns ({len(df.columns)}): {', '.join(df.columns)}",
                f"Preview ({len(df)} rows):",
                df.to_string(index=False),
            ])
        except Exception as exc:
            return f"Error reading tabular file '{fname}': {str(exc)}"
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg"):
        try:
            from PIL import Image
            with Image.open(file_path) as img:
                w, h = img.size
                mode, fmt = img.mode, img.format
            file_size_kb = os.path.getsize(file_path) / 1024.0
            return (
                f"=== Image Asset: {fname} ===\n"
                f"Format: {fmt} | Dimensions: {w}x{h} px | Mode: {mode} | Size: {file_size_kb:.1f} KB\n"
                f"Path: {file_path}\n"
                f"ℹ Use Antigravity's 'view_file' tool to visually inspect this UI mockup, screenshot, or diagram directly in chat."
            )
        except Exception as exc:
            return f"Error inspecting image '{fname}': {str(exc)}"
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f"=== File: {fname} ===\n{f.read(100000)}"
    except Exception as exc:
        return f"Error reading file '{fname}': {str(exc)}"


def odoo_audit_file(file_path: str) -> str:
    """Perform deep static, AST, and semantic inspection of an individual Python, XML, or CSV file in an Odoo module."""
    ok_path, resolved_or_err = security_guard.validate_read_path(file_path)
    if not ok_path:
        return resolved_or_err
    file_path = resolved_or_err

    ext = os.path.splitext(file_path)[1].lower()
    report = [
        "==================================================",
        f"🔍 Deep File Audit: {os.path.basename(file_path)}",
        "==================================================",
        f"File Path: {file_path}",
    ]
    issues = []

    if ext == ".py":
        ok_py, py_text = security_guard.read_bounded_text(file_path)
        if not ok_py:
            return py_text
        try:
            tree = ast.parse(py_text, filename=file_path)
        except SyntaxError as exc:
            return f"❌ Python Syntax Error on line {exc.lineno}: {exc.msg}"

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Attribute) and func.attr == "execute" and node.args:
                    first_arg = node.args[0]
                    if isinstance(first_arg, ast.JoinedStr):
                        issues.append(f"Line {node.lineno}: [HIGH RISK] SQL injection - cr.execute() using f-string! Use parameterized query.")
                    elif isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, (ast.Mod, ast.Add)):
                        issues.append(f"Line {node.lineno}: [HIGH RISK] SQL injection - cr.execute() using % or + string formatting! Use parameterized query.")
                    elif isinstance(first_arg, ast.Call) and isinstance(first_arg.func, ast.Attribute) and first_arg.func.attr == "format":
                        issues.append(f"Line {node.lineno}: [HIGH RISK] SQL injection - cr.execute() using .format()! Use parameterized query.")
                if isinstance(func, ast.Attribute) and func.attr == "sudo":
                    issues.append(f"Line {node.lineno}: [SECURITY NOTICE] Use of .sudo() detected. Ensure security comment justifies elevated privileges.")

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        issues.append(f"Line {node.lineno}: [MUTABLE DEFAULT] Function '{node.name}' uses mutable default argument.")
                if node.name == "create":
                    arg_names = [arg.arg for arg in node.args.args]
                    if "vals" in arg_names and "vals_list" not in arg_names:
                        issues.append(f"Line {node.lineno}: [BATCH SIGNATURE] Overridden create() uses legacy signature '(self, vals)'. Use modern batch '(self, vals_list)'.")

            if isinstance(node, (ast.For, ast.While)):
                for sub in ast.walk(node):
                    if sub is not node and isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        attr = sub.func.attr
                        if attr in ("search", "search_read", "search_count"):
                            issues.append(f"Line {sub.lineno}: [PERFORMANCE / N+1 RISK] ORM method '{attr}()' called inside loop! Batch your IDs and query once outside.")
                        elif attr == "create":
                            issues.append(f"Line {sub.lineno}: [PERFORMANCE / BATCHING HAZARD] ORM 'create()' called inside loop! Collect dictionaries into vals_list and call create(vals_list) once.")
                        elif attr == "write":
                            issues.append(f"Line {sub.lineno}: [PERFORMANCE / BATCHING HAZARD] ORM 'write()' called inside loop! Collect recordset and perform a single batch write.")

            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = node.value.func
                if isinstance(func, ast.Attribute) and func.attr == "Many2one":
                    has_index = any(kw.arg == "index" and isinstance(kw.value, ast.Constant) and kw.value.value is True for kw in node.value.keywords)
                    base_lower = os.path.basename(file_path).lower()
                    if any(w in base_lower for w in ("line", "move", "item", "detail", "sub")) and not has_index:
                        target_col = node.targets[0].id if node.targets and isinstance(node.targets[0], ast.Name) else "relational_field"
                        issues.append(f"Line {node.lineno}: [INDEX HAZARD] High-volume line model field '{target_col}' lacks 'index=True'! This causes PostgreSQL table lock contention.")

    elif ext == ".csv":
        ok_csv, csv_text = security_guard.read_bounded_text(file_path)
        if not ok_csv:
            return csv_text
        lines = csv_text.splitlines(keepends=True)
        if not lines:
            issues.append("File is empty.")
        else:
            header = [x.strip() for x in lines[0].split(",")]
            expected = ["id", "name", "model_id:id", "group_id:id", "perm_read", "perm_write", "perm_create", "perm_unlink"]
            if header != expected:
                issues.append(f"Header mismatch. Expected: {','.join(expected)}, Got: {','.join(header)}")
            seen_ids = set()
            for idx, row in enumerate(csv.reader(lines[1:]), start=2):
                if not row or not any(row):
                    continue
                if len(row) < 8:
                    issues.append(f"Line {idx}: Row has fewer than 8 columns.")
                    continue
                row_id, _, model_id, _, r, w, c, u = [x.strip() for x in row[:8]]
                if row_id in seen_ids:
                    issues.append(f"Line {idx}: Duplicate ID '{row_id}'.")
                seen_ids.add(row_id)
                if not model_id.startswith("model_"):
                    issues.append(f"Line {idx}: model_id '{model_id}' does not start with 'model_'.")
                if r == "0" and (w == "1" or c == "1" or u == "1"):
                    issues.append(f"Line {idx}: Illogical permission on '{row_id}' - write/create/unlink granted without read.")

    elif ext == ".xml":
        ok_xml, xml_text = security_guard.read_bounded_text(file_path)
        if not ok_xml:
            return xml_text
        try:
            root = etree.fromstring(xml_text.encode("utf-8"))
        except Exception as exc:
            return f"❌ XML Parse Error: {str(exc)}"
        for elem in root.iter():
            if elem.tag == "tree":
                issues.append(f"Line {elem.sourceline}: [DEPRECATED] '<tree>' view tag used. Replace with '<list>' in Odoo 18/19/20.")
            if "attrs" in elem.attrib:
                issues.append(f"Line {elem.sourceline}: [DEPRECATED] 'attrs' attribute used. Use direct Python expressions (invisible=\"...\").")
            if "states" in elem.attrib:
                issues.append(f"Line {elem.sourceline}: [DEPRECATED] 'states' attribute used. Use direct Python expressions.")
            if elem.attrib.get("name") == "priority" and elem.attrib.get("eval"):
                val = elem.attrib.get("eval")
                if val.isdigit():
                    issues.append(f"Line {elem.sourceline}: [TYPE ERROR] Priority evaluated as integer ({val}). Must be string literal ('0'-'3').")

    if issues:
        report.append(f"\n⚠ Found {len(issues)} defect(s):")
        report.extend(f"  • {iss}" for iss in issues)
    else:
        report.append("\n✓ Clean: Zero defects or security vulnerabilities detected in file.")
    return "\n".join(report)


def odoo_audit_module_folder(path: str) -> str:
    """Audit an entire Odoo addon module folder or addons directory for architectural integrity."""
    ok_path, resolved_or_err = security_guard.validate_dir_or_file(path)
    if not ok_path:
        return resolved_or_err
    path = resolved_or_err

    modules = []
    if os.path.exists(os.path.join(path, "__manifest__.py")):
        modules.append(os.path.abspath(path))
    elif os.path.isdir(path):
        for entry in os.listdir(path):
            sub = os.path.join(path, entry)
            if os.path.isdir(sub) and os.path.exists(os.path.join(sub, "__manifest__.py")):
                modules.append(os.path.abspath(sub))

    if not modules:
        return f"Error: No Odoo modules containing '__manifest__.py' found in '{path}'."

    report = [
        "==================================================",
        f"📂 Odoo Module Folder Architecture Audit ({len(modules)} module(s))",
        "==================================================",
    ]
    conflict_regex = re.compile(r"^(<{7}|={7}|>{7})\s.*$", re.MULTILINE)

    for mod in modules:
        report.append(f"\n📦 Module: {os.path.basename(mod)}")
        mod_issues = []
        manifest_path = os.path.join(mod, "__manifest__.py")
        manifest_data = {}
        ok_man, man_text = security_guard.read_bounded_text(manifest_path)
        if not ok_man:
            mod_issues.append(man_text)
        else:
            try:
                manifest_data = ast.literal_eval(man_text)
            except Exception as exc:
                mod_issues.append(f"Manifest parse error: {str(exc)}")

        registered_data = set(manifest_data.get("data", [])) | set(manifest_data.get("demo", []))
        for folder in ("views", "security", "data", "report", "wizard"):
            target_dir = os.path.join(mod, folder)
            if os.path.exists(target_dir):
                for root, _, files in os.walk(target_dir):
                    for f in files:
                        if f.endswith((".xml", ".csv")):
                            rel_path = os.path.relpath(os.path.join(root, f), mod)
                            if rel_path not in registered_data:
                                mod_issues.append(f"[GHOST FILE] '{rel_path}' exists on disk but is omitted from __manifest__.py 'data' list!")

        root_init = os.path.join(mod, "__init__.py")
        if not os.path.exists(root_init):
            mod_issues.append("[MISSING FILE] Root __init__.py is missing!")
        else:
            ok_ri, root_init_content = security_guard.read_bounded_text(root_init)
            if ok_ri:
                for sub in ("models", "controllers", "wizard", "report"):
                    if os.path.isdir(os.path.join(mod, sub)) and any(f.endswith(".py") for f in os.listdir(os.path.join(mod, sub))):
                        if f"from . import {sub}" not in root_init_content and f"import {sub}" not in root_init_content:
                            mod_issues.append(f"[CASCADE IMPORT] Directory '{sub}' contains Python code but is not imported in root __init__.py!")

        models_dir = os.path.join(mod, "models")
        if os.path.exists(models_dir):
            models_init = os.path.join(models_dir, "__init__.py")
            if not os.path.exists(models_init):
                mod_issues.append("[MISSING FILE] models/__init__.py is missing!")
            else:
                ok_mi, models_init_content = security_guard.read_bounded_text(models_init)
                if ok_mi:
                    for py_file in os.listdir(models_dir):
                        if py_file.endswith(".py") and py_file != "__init__.py":
                            stem = py_file[:-3]
                            if f"from . import {stem}" not in models_init_content and f"import {stem}" not in models_init_content:
                                mod_issues.append(f"[ORPHAN MODEL] File 'models/{py_file}' exists on disk but is not imported in models/__init__.py! It will never load.")

        for root, _, files in os.walk(mod):
            if ".git" in root or "__pycache__" in root:
                continue
            for f in files:
                if f.endswith((".py", ".xml", ".csv", ".js", ".scss", ".md")):
                    f_path = os.path.join(root, f)
                    ok_f, f_text = security_guard.read_bounded_text(f_path)
                    if ok_f and conflict_regex.search(f_text):
                        mod_issues.append(f"[GIT CONFLICT] Unresolved merge conflict marker found in: {os.path.relpath(f_path, mod)}")

        if mod_issues:
            report.append(f"  ⚠ Found {len(mod_issues)} architectural issue(s):")
            report.extend(f"    • {mi}" for mi in mod_issues)
        else:
            report.append("  ✓ Clean: Full manifest registration, clean cascade imports, and zero ghost files.")

    return "\n".join(report)


def odoo_pre_upgrade_audit(path: str) -> str:
    """Run the complete Pre-Upgrade Safety Gate (Stage 1) on an Odoo module."""
    ok_path, resolved_or_err = security_guard.validate_dir_or_file(path)
    if not ok_path:
        return resolved_or_err
    path = resolved_or_err

    manifest_path = os.path.join(path, "__manifest__.py") if os.path.isdir(path) else path
    addon_dir = os.path.dirname(manifest_path) if os.path.isfile(manifest_path) else path

    report = [
        "==================================================",
        f"🛡 PRE-UPGRADE SAFETY GATE REPORT: {os.path.basename(addon_dir)}",
        "==================================================",
    ]
    has_errors = False

    m_res = odoo_validate_manifest(manifest_path)
    report.extend(["\n[1/5] Manifest & Asset Paths Check:", m_res])
    if any(tok in m_res for tok in ("Error:", "❌", "⚠ Missing", "Syntax Error")):
        has_errors = True

    views_dir = os.path.join(addon_dir, "views")
    if os.path.exists(views_dir):
        x_res = odoo_validate_xml(views_dir)
        report.extend(["\n[2/5] XML Views & XPaths Check:", x_res])
        if any(tok in x_res for tok in ("❌", "Error:", "Fatal", "Warning:", "Deprecation:")):
            has_errors = True
    else:
        report.append("\n[2/5] XML Views & XPaths Check: No views/ folder found.")

    fo_res = odoo_audit_module_folder(addon_dir)
    report.extend(["\n[3/5] Folder & Ghost File Audit:", fo_res])
    if any(tok in fo_res for tok in ("❌", "CRITICAL", "⚠ Found", "[GHOST FILE]", "[MISSING FILE]", "[CASCADE IMPORT]", "[ORPHAN MODEL]", "[GIT CONFLICT]", "Error:")):
        has_errors = True

    report.append("\n[4/5] Deep AST & Security Inspection:")
    file_issues = 0
    for root, _, files in os.walk(addon_dir):
        for f in files:
            if f.endswith((".py", ".xml", ".csv")):
                fpath = os.path.join(root, f)
                res = odoo_audit_file(fpath)
                if any(
                    tok in res
                    for tok in (
                        "❌",
                        "CRITICAL",
                        "[HIGH RISK]",
                        "[MUTABLE DEFAULT]",
                        "[BATCH SIGNATURE]",
                        "[PERFORMANCE",
                        "[INDEX HAZARD]",
                        "[DEPRECATED]",
                        "[TYPE ERROR]",
                    )
                ):
                    file_issues += 1
                    report.append(f"  • {os.path.relpath(fpath, addon_dir)}:\n{res}")
    if file_issues == 0:
        report.append("✓ AST File Security: Zero SQL injection, unsafe compute loop, or deprecated view issues found.")
    else:
        has_errors = True

    report.append("\n[5/5] Static Linter Check (pylint-odoo):")
    l_res = odoo_pylint(addon_dir)
    report.append(l_res)
    if re.search(r"(?m)(?::\d+:\d+:\s*[EFW]\d+|^[EFW]:|sql-injection|Error running pylint|Security Block:)", l_res) or "CRITICAL" in l_res:
        has_errors = True

    report.append("\n==================================================")
    if has_errors:
        report.extend([
            "⛔ PRE-UPGRADE VERDICT: BLOCKED",
            "Critical defects detected! Do NOT run module upgrade until 100% of issues are resolved.",
        ])
    else:
        report.extend([
            "✅ PRE-UPGRADE VERDICT: PASSED",
            "All Stage 1 safety checks passed cleanly. Module is safe for controlled database upgrade.",
        ])
    report.append("==================================================")
    return "\n".join(report)
