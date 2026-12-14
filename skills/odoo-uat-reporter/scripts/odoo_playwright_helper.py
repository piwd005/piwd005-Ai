"""Reusable Playwright UAT helpers for Odoo 18/19/20 (zero module hardcoding)."""

import json
from pathlib import Path


class OdooUATSession:
    def __init__(self, page, out_dir: str, results_path: str):
        self.page = page
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.results_path = Path(results_path)
        self.results = {
            "menus": [],
            "workflows": [],
            "mobile": [],
            "dialogs": [],
            "toasts": [],
            "page_errors": [],
            "console_errors": [],
        }
        page.on("pageerror", lambda err: self.results["page_errors"].append(str(err)))
        page.on(
            "console",
            lambda msg: self.results["console_errors"].append(msg.text)
            if msg.type == "error"
            else None,
        )

    def log(self, bucket: str, name: str, status: str, detail: str = "", screenshot: str | None = None):
        print(f"[{bucket.upper()}][{status}] {name}: {detail}")
        self.results[bucket].append(
            {"name": name, "status": status, "detail": detail, "screenshot": screenshot}
        )

    def shot(self, filename: str) -> str:
        path = self.out_dir / filename
        self.page.screenshot(path=str(path), full_page=False)
        return filename

    def check_ui_errors(self, context_name: str, capture_shot: str | None = None) -> str | None:
        found_txt = None
        dlg = self.page.locator(
            ".o_error_dialog, .o_technical_modal, "
            ".modal-dialog:has-text('Oops!'), .modal-dialog:has-text('Odoo Server Error'), "
            ".modal-dialog:has(.o_dialog_error)"
        )
        if dlg.count() > 0 and dlg.first.is_visible():
            det = dlg.first.locator(":text('See technical details')").first
            if det.count() > 0 and det.is_visible():
                det.click()
                self.page.wait_for_timeout(400)
            txt = dlg.first.inner_text()[:1500].replace("\n", " | ")
            if capture_shot:
                self.shot(capture_shot)
            close_btn = dlg.first.locator("button:has-text('Ok'), button:has-text('Close'), .btn-close").first
            if close_btn.count() > 0:
                close_btn.click()
                self.page.wait_for_timeout(400)
            self.results["dialogs"].append(f"{context_name}: {txt[:500]}")
            found_txt = txt[:500]

        toast = self.page.locator(
            ".o_notification.border-danger, .o_notification.bg-danger, "
            ".o_notification:has-text('Missing required fields')"
        )
        if toast.count() > 0 and toast.first.is_visible():
            ttxt = toast.first.inner_text()[:300].replace("\n", " ")
            self.results["toasts"].append(f"{context_name}: {ttxt}")
            if not found_txt:
                found_txt = ttxt
        return found_txt

    def login(self, base_url: str, login: str, password: str):
        self.page.goto(f"{base_url.rstrip('/')}/web/login", wait_until="domcontentloaded")
        self.page.fill("input[name='login']", login)
        self.page.fill("input[name='password']", password)
        self.page.click("form.oe_login_form button[type='submit']")
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(1500)

    def open_app(self, app_name: str):
        self.page.locator(".o_navbar_apps_menu button, button[title='Home Menu']").first.click()
        self.page.wait_for_timeout(700)
        self.page.get_by_text(app_name, exact=True).first.click()
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(1200)

    def click_menu(self, parent_text: str, child_text: str | None = None) -> bool:
        if child_text:
            parent = self.page.locator(
                f".o_menu_sections button:has-text('{parent_text}'), .o_menu_sections a:has-text('{parent_text}')"
            ).first
            if parent.count() == 0:
                return False
            parent.click()
            self.page.wait_for_timeout(400)
            child = self.page.locator(
                f".o-dropdown--menu a:has-text('{child_text}'), .dropdown-menu a:has-text('{child_text}')"
            ).first
            if child.count() == 0:
                return False
            child.click()
        else:
            item = self.page.locator(
                f".o_menu_sections a:has-text('{parent_text}'), .o_menu_sections button:has-text('{parent_text}')"
            ).first
            if item.count() == 0:
                return False
            item.click()
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(1000)
        return True

    def select_m2o(self, field_name: str, search_text: str):
        inp = self.page.locator(f"div[name='{field_name}'] input").first
        inp.click()
        self.page.wait_for_timeout(200)
        inp.fill(search_text)
        self.page.wait_for_timeout(700)
        opt = self.page.locator(f".o-autocomplete--dropdown-item:has-text('{search_text}')").first
        if opt.count() == 0:
            opt = self.page.locator(".o-autocomplete--dropdown-item").first
        opt.click()
        self.page.wait_for_timeout(300)

    def select_option(self, field_name: str, label_text: str):
        sel = self.page.locator(f"div[name='{field_name}'] select").first
        if sel.count() > 0:
            sel.select_option(label=label_text)
            self.page.wait_for_timeout(300)
            return
        toggler = self.page.locator(f"div[name='{field_name}'] .o_select_menu_toggler, div[name='{field_name}'] input").first
        toggler.click()
        self.page.wait_for_timeout(350)
        opt = self.page.locator(f".o_select_menu_item:has-text('{label_text}'), .dropdown-item:has-text('{label_text}')").first
        opt.click()
        self.page.wait_for_timeout(300)

    def save_form(self) -> str | None:
        btn = self.page.locator("button.o_form_button_save").first
        if btn.count() > 0 and btn.is_visible():
            btn.click()
            self.page.wait_for_timeout(1000)
        return self.check_ui_errors("Save Form")

    def check_mobile_overflow(self) -> bool:
        return bool(self.page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))

    def check_container_clipping(self, container_selector: str) -> dict:
        return self.page.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return {found: false, clientW: 0, scrollW: 0, overflowX: false, clipped: []};
                const br = el.getBoundingClientRect();
                const clipped = [];
                for (const ch of el.querySelectorAll('button, a, .btn')) {
                    const cr = ch.getBoundingClientRect();
                    if (cr.width > 0 && cr.height > 0 && (cr.right > br.right + 2 || cr.left < br.left - 2)) {
                        clipped.push((ch.innerText || ch.getAttribute('title') || ch.className || 'btn').trim().slice(0, 40));
                    }
                }
                return {
                    found: true,
                    clientW: Math.round(el.clientWidth),
                    scrollW: Math.round(el.scrollWidth),
                    overflowX: el.scrollWidth > el.clientWidth + 2,
                    clipped,
                };
            }""",
            container_selector,
        )

    def assert_reload_persists(self, expected_selector: str, expected_text: str = "") -> str | None:
        self.page.reload(wait_until="domcontentloaded")
        self.page.wait_for_timeout(1200)
        ui_err = self.check_ui_errors("After F5 Reload")
        if ui_err:
            return ui_err
        url_parts = [seg for seg in self.page.url.split("/") if seg.startswith("action-")]
        if len(url_parts) > 1:
            return f"Duplicated action segments in URL after reload: {self.page.url}"
        loc = self.page.locator(expected_selector).first
        if loc.count() == 0 or not loc.is_visible():
            return f"Expected selector '{expected_selector}' missing/blank after F5 reload"
        if expected_text:
            txt = loc.inner_text()
            if expected_text not in txt:
                return f"Expected '{expected_text}' after F5 reload, got '{txt[:120]}'"
        return None

    def write_results(self):
        self.results_path.write_text(json.dumps(self.results, indent=2), encoding="utf-8")
