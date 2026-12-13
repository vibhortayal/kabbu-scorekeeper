"""Shared helpers for the Kabbu browser tests."""
import http.server
import pathlib
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE_URL = (ROOT / "index.html").as_uri()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass


def serve():
    """Serve the repo on localhost (needed for the service worker)."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/index.html"


class App:
    """Drives one fresh browser context."""

    opened = []   # every context made by the current test, closed by the runner

    @classmethod
    def close_all(cls):
        for ctx in cls.opened:
            try:
                ctx.close()
            except Exception:  # noqa: BLE001
                pass
        cls.opened = []

    def __init__(self, browser, url=FILE_URL, init_script=None, tab="score", touch=False):
        self.ctx = browser.new_context(viewport={"width": 390, "height": 800},
                                       has_touch=touch, is_mobile=touch)
        App.opened.append(self.ctx)
        if init_script:
            self.ctx.add_init_script(init_script)
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(url)
        if tab:
            self.page.click(f'.tab[data-tab="{tab}"]')

    def close(self):
        pass  # the runner closes every context after each test

    # setup / start
    def start(self, names=("A", "B", "C", "D"), target=None):
        p = self.page
        p.select_option("#playerCount", str(len(names)))
        inputs = p.locator("#nameFields input")
        for i, n in enumerate(names):
            inputs.nth(i).fill(n)
        if target is not None:
            p.fill("#target", str(target))
        p.click("#start")
        return self

    # play
    def enter(self, scores, caller=None):
        p = self.page
        for i, s in enumerate(scores):
            p.fill(f"#score-{i}", str(s))
        if caller is not None:
            p.click(f"#call-{caller}")

    def round(self, scores, caller):
        self.enter(scores, caller)
        self.page.click("#save")
        return self

    # read
    def total(self, i):
        return self.page.inner_text(f"#total-{i} strong").strip()

    def calls(self, i):
        return self.page.inner_text(f"#total-{i} small").strip()

    def banner(self):
        b = self.page.locator("#banner")
        return None if b.is_hidden() else b.inner_text().strip()

    def round_label(self):
        return self.page.inner_text("#roundLabel").strip()

    def reload(self):
        self.page.reload()
        self.page.click('.tab[data-tab="score"]')

    def open_history(self):
        if not self.page.locator("#historyBox").evaluate("e => e.open"):
            self.page.click("#historyBox summary")

    def more(self, button):
        self.page.click("#more summary")
        self.page.click(button)
