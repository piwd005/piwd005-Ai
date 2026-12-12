"""Deterministic Odoo module & workspace discovery for zero-guesswork UAT and Enterprise parity."""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def find_workspace_config(start_path: Path) -> dict:
    config = {"conf_files": [], "db_name": None, "http_port": None, "url": None, "logfile": None}
    search_roots = [start_path, start_path.parent, start_path.parent.parent]
    seen = set()
    for root in search_roots:
        if not root.is_dir() or root in seen:
            continue
        seen.add(root)
        for pattern in ("*.conf", ".env", "docker-compose*.yml", "docker-compose*.yaml"):
            for cfg in sorted(root.glob(pattern)):
                if not cfg.is_file():
                    continue
                config["conf_files"].append(str(cfg))
                try:
                    txt = cfg.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if config["db_name"] is None:
                    m = re.search(r"^\s*(?:db_name|POSTGRES_DB|ODOO_DB)\s*[:=]\s*([^\s#,]+)", txt, re.M)
                    if m and m.group(1) not in ("False", "false", "None"):
                        config["db_name"] = m.group(1).strip("'\"")
                if config["http_port"] is None:
                    m = re.search(r"^\s*(?:http_port|xmlrpc_port)\s*=\s*(\d+)", txt, re.M)
                    if m:
                        config["http_port"] = int(m.group(1))
                        config["url"] = f"http://localhost:{config['http_port']}"
                if config["logfile"] is None:
                    m = re.search(r"^\s*logfile\s*=\s*([^\s#]+)", txt, re.M)
                    if m and m.group(1) not in ("False", "false", "None"):
                        config["logfile"] = m.group(1).strip("'\"")
    return config


def discover_module(module_path: str, compare_path: str | None = None) -> dict:
    mod_dir = Path(module_path).resolve()
    menus = []
    actions = []
    client_actions = []
    reports = []
    buttons = []
    notebook_pages = []
    inherited_views = []
    settings_items = []
    crons = []
    mail_templates = []
    http_routes = []
    wizards = []
    models = []

    py_sources: list[tuple[str, str]] = []
    for py_file in sorted(mod_dir.rglob("*.py")):
        rel_py = str(py_file.relative_to(mod_dir))
        try:
            src = py_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        py_sources.append((rel_py, src))

        for m in re.finditer(r"@http\.route\(([^)]+)\)", src, re.S):
            route_args = " ".join(m.group(1).split())
            http_routes.append({"route": route_args[:180], "file": rel_py})

        if "TransientModel" in src:
            for cm in re.finditer(r"class\s+(\w+)\s*\([^)]*TransientModel[^)]*\)", src):
                wizards.append({"class": cm.group(1), "file": rel_py})

        for nm in re.finditer(r"^\s*_name\s*=\s*['\"]([^'\"]+)['\"]", src, re.M):
            models.append({"model": nm.group(1), "kind": "model", "file": rel_py})
        for im in re.finditer(r"^\s*_inherit\s*=\s*['\"]([^'\"]+)['\"]", src, re.M):
            models.append({"model": im.group(1), "kind": "inherit", "file": rel_py})

    all_py_blob = "\n".join(s for _, s in py_sources)

    for xml_file in sorted(mod_dir.rglob("*.xml")):
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
        except ET.ParseError:
            continue

        rel = str(xml_file.relative_to(mod_dir))
        for mi in root.iter("menuitem"):
            menus.append(
                {
                    "id": mi.attrib.get("id", ""),
                    "name": mi.attrib.get("name", ""),
                    "parent": mi.attrib.get("parent", ""),
                    "action": mi.attrib.get("action", ""),
                    "file": rel,
                }
            )
        for rec in root.iter("record"):
            model = rec.attrib.get("model", "")
            rid = rec.attrib.get("id", "")
            if model in ("ir.actions.act_window", "ir.actions.report", "ir.actions.client"):
                name_f = rec.find("field[@name='name']")
                res_model_f = rec.find("field[@name='res_model']") or rec.find("field[@name='model']")
                entry = {
                    "id": rid,
                    "name": name_f.text.strip() if name_f is not None and name_f.text else "",
                    "res_model": res_model_f.text.strip() if res_model_f is not None and res_model_f.text else "",
                    "file": rel,
                }
                if model == "ir.actions.client":
                    tag_f = rec.find("field[@name='tag']")
                    entry["tag"] = tag_f.text.strip() if tag_f is not None and tag_f.text else ""
                    client_actions.append(entry)
                elif model == "ir.actions.act_window":
                    actions.append(entry)
                else:
                    rtype_f = rec.find("field[@name='report_type']")
                    rname_f = rec.find("field[@name='report_name']")
                    rname = rname_f.text.strip() if rname_f is not None and rname_f.text else ""
                    entry["report_type"] = rtype_f.text.strip() if rtype_f is not None and rtype_f.text else ""
                    entry["report_name"] = rname
                    entry["has_python_handler"] = bool(rname and f"report.{rname}" in all_py_blob)
                    reports.append(entry)
            elif model == "ir.ui.view":
                inh_f = rec.find("field[@name='inherit_id']")
                view_model_f = rec.find("field[@name='model']")
                view_model = view_model_f.text.strip() if view_model_f is not None and view_model_f.text else ""
                if inh_f is not None and inh_f.attrib.get("ref"):
                    inherited_views.append(
                        {
                            "id": rid,
                            "model": view_model,
                            "inherit_id": inh_f.attrib.get("ref", ""),
                            "file": rel,
                        }
                    )
                if view_model == "res.config.settings":
                    for st in rec.iter("setting"):
                        s_id = st.attrib.get("id", "")
                        fields_in_s = [f.attrib.get("name", "") for f in st.iter("field") if f.attrib.get("name")]
                        btns_in_s = [b.attrib.get("name", "") for b in st.iter("button") if b.attrib.get("name")]
                        settings_items.append(
                            {"setting_id": s_id, "fields": fields_in_s, "buttons": btns_in_s, "file": rel}
                        )
            elif model == "ir.cron":
                name_f = rec.find("field[@name='name']")
                crons.append(
                    {
                        "id": rid,
                        "name": name_f.text.strip() if name_f is not None and name_f.text else "",
                        "file": rel,
                    }
                )
            elif model in ("mail.template", "mail.activity.type"):
                name_f = rec.find("field[@name='name']")
                mail_templates.append(
                    {
                        "id": rid,
                        "model": model,
                        "name": name_f.text.strip() if name_f is not None and name_f.text else "",
                        "file": rel,
                    }
                )

        for btn in root.iter("button"):
            bname = btn.attrib.get("name", "")
            btype = btn.attrib.get("type", "")
            if bname and btype in ("object", "action"):
                buttons.append(
                    {
                        "name": bname,
                        "type": btype,
                        "string": btn.attrib.get("string", ""),
                        "file": rel,
                    }
                )

        for pg in root.iter("page"):
            pstr = pg.attrib.get("string", "")
            pname = pg.attrib.get("name", "")
            if pstr or pname:
                notebook_pages.append({"name": pname, "string": pstr, "file": rel})

    access_models = []
    acl_csv = mod_dir / "security" / "ir.model.access.csv"
    if acl_csv.is_file():
        for line in acl_csv.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 4:
                access_models.append({"id": parts[0], "model_id": parts[2], "group_id": parts[3]})

    static_files = []
    static_src = mod_dir / "static" / "src"
    if static_src.is_dir():
        static_files = sorted(str(p.relative_to(mod_dir)) for p in static_src.rglob("*") if p.is_file())

    menu_actions = {m["action"].split(".")[-1] for m in menus if m["action"]}
    unexposed = [a for a in actions if a["id"] not in menu_actions]

    result = {
        "module": mod_dir.name,
        "path": str(mod_dir),
        "workspace": find_workspace_config(mod_dir),
        "menu_count": len(menus),
        "menus": menus,
        "window_actions": actions,
        "client_actions": client_actions,
        "unexposed_actions": unexposed,
        "reports": reports,
        "inherited_views": inherited_views,
        "settings_items": settings_items,
        "buttons": buttons,
        "notebook_pages": notebook_pages,
        "wizards": wizards,
        "http_routes": http_routes,
        "crons": crons,
        "mail_templates": mail_templates,
        "models": models,
        "access_models": access_models,
        "static_files_count": len(static_files),
        "static_files": static_files[:120],
    }

    if compare_path:
        ref = discover_module(compare_path, compare_path=None)
        result["enterprise_comparison"] = compare_discoveries(result, ref)

    return result


def compare_discoveries(target: dict, reference: dict) -> dict:
    """Compute a deterministic 6-dimension parity diff between target and reference modules."""
    tgt_models = {m["model"] for m in target.get("models", [])}
    ref_models = {m["model"] for m in reference.get("models", [])}

    tgt_routes = {r["route"].split(",")[0].strip() for r in target.get("http_routes", [])}
    ref_routes = {r["route"].split(",")[0].strip() for r in reference.get("http_routes", [])}

    tgt_wiz = {w["class"] for w in target.get("wizards", [])}
    ref_wiz = {w["class"] for w in reference.get("wizards", [])}

    tgt_btns = {b["name"] for b in target.get("buttons", [])}
    ref_btns = {b["name"] for b in reference.get("buttons", [])}

    tgt_rep = {r.get("report_name") or r.get("name") for r in target.get("reports", [])}
    ref_rep = {r.get("report_name") or r.get("name") for r in reference.get("reports", [])}

    return {
        "reference_module": reference.get("module"),
        "reference_path": reference.get("path"),
        "counts": {
            "target": {
                "menus": target.get("menu_count", 0),
                "models": len(tgt_models),
                "wizards": len(tgt_wiz),
                "http_routes": len(target.get("http_routes", [])),
                "reports": len(target.get("reports", [])),
                "buttons": len(tgt_btns),
                "static_files": target.get("static_files_count", 0),
            },
            "reference": {
                "menus": reference.get("menu_count", 0),
                "models": len(ref_models),
                "wizards": len(ref_wiz),
                "http_routes": len(reference.get("http_routes", [])),
                "reports": len(reference.get("reports", [])),
                "buttons": len(ref_btns),
                "static_files": reference.get("static_files_count", 0),
            },
        },
        "reference_only_models": sorted(ref_models - tgt_models),
        "reference_wizards": [w for w in reference.get("wizards", [])],
        "reference_routes": [r["route"] for r in reference.get("http_routes", [])],
        "reference_only_routes": sorted(ref_routes - tgt_routes),
        "reference_only_buttons": sorted(ref_btns - tgt_btns),
        "reference_only_reports": sorted(ref_rep - tgt_rep),
        "reports_without_python_handler": [
            r for r in target.get("reports", []) if not r.get("has_python_handler")
        ],
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Discover Odoo module menus, actions, buttons, routes, and optional reference parity.")
    parser.add_argument("module_path", nargs="?", default=".", help="Path to target Odoo module")
    parser.add_argument("--compare", default=None, help="Optional path to reference Odoo module (e.g. Enterprise)")
    args = parser.parse_args()
    print(json.dumps(discover_module(args.module_path, compare_path=args.compare), indent=2))
