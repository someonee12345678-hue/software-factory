"""Opens a built web page at phone size, presses its buttons, notes errors, saves pictures.

Only files in the page's own folder can load. No internet, no signing in.
Run from the folder that holds factory/: python3 -m factory.quality.browser_check FOLDER OUT
"""

import json
import os
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

PHONE = {"width": 390, "height": 844}


def pick_page(folder: Path) -> Path:
    pages = sorted(p for p in folder.iterdir()
                   if p.suffix.casefold() in (".html", ".htm") and p.is_file() and not p.is_symlink())
    if not pages:
        raise ValueError("no web page here")
    return next((p for p in pages if p.stem.casefold() == "index"), pages[0])


def may_load(url: str, folder: Path) -> bool:
    parsed = urlparse(url)
    if parsed.scheme in ("data", "blob"):
        return True
    return (parsed.scheme == "file" and not parsed.netloc
            and Path(unquote(parsed.path)).resolve().is_relative_to(folder))


def check(folder, out) -> dict:
    from playwright.sync_api import sync_playwright

    folder, out = Path(folder).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    page_file = pick_page(folder)
    problems, pressed = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
            chromium_sandbox=os.geteuid() != 0, timeout=30000)
        try:
            page = browser.new_context(viewport=PHONE, is_mobile=True, has_touch=True,
                                       service_workers="block", accept_downloads=False).new_page()
            page.set_default_timeout(5000)

            def gate(route):
                if may_load(route.request.url, folder):
                    route.continue_()
                else:
                    problems.append("tried to load " + route.request.url[:150])
                    route.abort()
            page.route("**/*", gate)
            page.on("pageerror", lambda e: problems.append("page error: " + str(e)[:300]))
            page.on("console", lambda m: problems.append("console: " + m.text[:300]) if m.type == "error" else None)
            page.on("dialog", lambda d: d.dismiss())
            page.goto(page_file.as_uri(), wait_until="load", timeout=15000)
            page.screenshot(path=str(out / "phone_first.png"), full_page=True)
            wide = page.evaluate("document.documentElement.scrollWidth")
            if wide > PHONE["width"]:
                problems.append("wider than the phone screen: %d instead of %d" % (wide, PHONE["width"]))
            buttons = page.locator("button, [role=button], input[type=button], input[type=submit]")
            for number in range(min(buttons.count(), 20)):
                button = buttons.nth(number)
                try:
                    if button.is_visible() and button.is_enabled():
                        label = (button.inner_text() or button.get_attribute("value") or "button %d" % number)
                        button.tap(timeout=3000)
                        pressed.append(label.strip()[:40])
                except Exception as exc:
                    problems.append("button %d can't be pressed: %s" % (number, str(exc).splitlines()[0][:200]))
            page.screenshot(path=str(out / "phone_after.png"), full_page=True)
        finally:
            browser.close()
    report = {"ok": not problems, "page": page_file.name, "buttons_clicked": pressed, "problems": problems[:20]}
    (out / "browser_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1], sys.argv[2]), indent=2))
