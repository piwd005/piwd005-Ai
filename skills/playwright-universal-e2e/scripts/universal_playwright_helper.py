"""Reusable cross-stack Playwright UAT helpers for React/Next.js, Laravel, FastAPI, Django, and Go web apps."""

import json
import re
from pathlib import Path


class UniversalUATSession:
    """Stack-agnostic Playwright E2E UAT session with runtime traps, F5 persistence, clipping, and download checks."""

    def __init__(self, page, out_dir: str, results_path: str):
        self.page = page
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.results_path = Path(results_path)
        self.results = {
            "routes": [],
            "workflows": [],
            "mobile": [],
            "http_5xx": [],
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
        page.on(
            "response",
            lambda resp: self.results["http_5xx"].append(f"{resp.status} {resp.url}")
            if resp.status >= 500
            else None,
        )

    def log(self, bucket: str, name: str, status: str, detail: str = "", screenshot: str | None = None):
        target_bucket = bucket if bucket in self.results else "workflows"
        print(f"[{target_bucket.upper()}][{status}] {name}: {detail}")
        self.results[target_bucket].append(
            {"name": name, "status": status, "detail": detail, "screenshot": screenshot}
        )

    def shot(self, filename: str, full_page: bool = False) -> str:
        path = self.out_dir / filename
        self.page.screenshot(path=str(path), full_page=full_page)
        return filename

    def check_ui_errors(self, context_name: str, capture_shot: str | None = None) -> str | None:
        body_h = self.page.evaluate("document.body ? document.body.scrollHeight : 0")
        body_txt = self.page.evaluate("document.body ? document.body.innerText.trim() : ''")
        if body_h <= 10 or not body_txt:
            if capture_shot:
                self.shot(capture_shot)
            return f"{context_name}: Blank screen / WSOD detected (bodyHeight={body_h})"

        err_loc = self.page.locator(
            "[role='alert'].alert-danger, .toast.bg-danger, .nextjs-toast-errors-parent, "
            ".error-page, :text('Internal Server Error'), :text('Application error: a client-side exception')"
        ).first
        if err_loc.count() > 0 and err_loc.is_visible():
            txt = err_loc.inner_text()[:400].replace("\n", " | ")
            if capture_shot:
                self.shot(capture_shot)
            return f"{context_name}: {txt}"
        return None

    def check_mobile_overflow(self) -> bool:
        return bool(self.page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))

    def check_container_clipping(self, container_selector: str = "aside, nav, header, [class*='sidebar'], [class*='panel']") -> dict:
        return self.page.evaluate(
            """(sel) => {
                const boxes = document.querySelectorAll(sel);
                const clipped = [];
                let checked = 0;
                for (const box of boxes) {
                    const br = box.getBoundingClientRect();
                    if (br.width < 20 || br.height < 20) continue;
                    checked++;
                    const cs = getComputedStyle(box);
                    if ((cs.overflowX === 'hidden' || cs.overflowX === 'clip') && box.scrollWidth > box.clientWidth + 2) {
                        clipped.push(`overflowX:${box.tagName.toLowerCase()}(${Math.round(box.scrollWidth)}>${Math.round(box.clientWidth)})`);
                    }
                    for (const ch of box.querySelectorAll('button, a, .btn')) {
                        const cr = ch.getBoundingClientRect();
                        if (cr.width > 0 && cr.height > 0 && (cr.right > br.right + 2 || cr.left < br.left - 2)) {
                            clipped.push((ch.innerText || ch.getAttribute('aria-label') || ch.getAttribute('title') || 'control').trim().slice(0, 40));
                        }
                    }
                }
                return {checked, clipped};
            }""",
            container_selector,
        )

    def assert_reload_persists(self, expected_selector: str, expected_text: str = "") -> str | None:
        self.page.reload(wait_until="domcontentloaded")
        self.page.wait_for_timeout(1000)
        ui_err = self.check_ui_errors("After F5 Reload")
        if ui_err:
            return ui_err
        segs = [s for s in re.split(r"[/?#]+", self.page.url) if s]
        for idx in range(len(segs) - 2):
            if segs[idx] == segs[idx + 2] and len(segs[idx]) > 4:
                return f"Duplicated route segments after reload: {self.page.url}"
        loc = self.page.locator(expected_selector).first
        if loc.count() == 0 or not loc.is_visible():
            return f"Expected selector '{expected_selector}' missing/blank after F5 reload"
        if expected_text:
            txt = loc.inner_text()
            if expected_text not in txt:
                return f"Expected '{expected_text}' after F5 reload, got '{txt[:120]}'"
        return None

    def verify_download_dynamic(self, trigger_fn, out_name: str, required_substrings: list[str] | None = None, min_bytes: int = 100) -> tuple[bool, str]:
        with self.page.expect_download(timeout=15000) as dl_info:
            trigger_fn()
        dl = dl_info.value
        dest = self.out_dir / out_name
        dl.save_as(str(dest))
        raw = dest.read_bytes()
        if len(raw) < min_bytes:
            return False, f"Downloaded file too small ({len(raw)} bytes < {min_bytes})"
        if required_substrings:
            text_blob = raw.decode("utf-8", errors="ignore")
            missing = [s for s in required_substrings if s not in text_blob]
            if missing:
                return False, f"Downloaded file missing dynamic values: {missing}"
        return True, f"Downloaded {len(raw)} bytes ({out_name})"

    def write_results(self):
        self.results_path.write_text(json.dumps(self.results, indent=2), encoding="utf-8")
