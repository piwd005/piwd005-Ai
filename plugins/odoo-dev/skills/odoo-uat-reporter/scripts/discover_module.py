"""Deterministic Odoo module & workspace discovery for zero-guesswork UAT."""

import json
import re
import sys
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


def discover_module(module_path: str) -> dict:
    mod_dir = Path(module_path).resolve()
    menus = []
    actions = []
    reports = []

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
            if model in ("ir.actions.act_window", "ir.actions.report"):
                name_f = rec.find("field[@name='name']")
                res_model_f = rec.find("field[@name='res_model']") or rec.find("field[@name='model']")
                entry = {
                    "id": rid,
                    "name": name_f.text.strip() if name_f is not None and name_f.text else "",
                    "res_model": res_model_f.text.strip() if res_model_f is not None and res_model_f.text else "",
                    "file": rel,
                }
                (actions if model == "ir.actions.act_window" else reports).append(entry)

    menu_actions = {m["action"].split(".")[-1] for m in menus if m["action"]}
    unexposed = [a for a in actions if a["id"] not in menu_actions]

    return {
        "module": mod_dir.name,
        "path": str(mod_dir),
        "workspace": find_workspace_config(mod_dir),
        "menu_count": len(menus),
        "menus": menus,
        "window_actions": actions,
        "unexposed_actions": unexposed,
        "reports": reports,
    }


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    print(json.dumps(discover_module(target), indent=2))
