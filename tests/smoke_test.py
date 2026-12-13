import pathlib, sys
from playwright.sync_api import sync_playwright

URL = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 800})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload()
    pg.click('[data-tab="score"]')
    # tricky name with quote and tag must not break the page
    names = pg.locator("#nameFields input")
    names.nth(0).fill('Al"ice<b>'); names.nth(1).fill("Bob"); names.nth(2).fill("Cy"); names.nth(3).fill("Di")
    pg.fill("#target", "20")
    pg.click("#start")
    check("name kept intact", pg.input_value("#name-0") == 'Al"ice<b>')
    def play(vals):
        for i, v in enumerate(vals): pg.fill(f"#score-{i}", str(v))
        pg.click("#save")
    play([5, 3, 3, 9])              # no unique lowest? 3,3 tie -> no winner
    play([1, 7, 8, 2])              # P0 wins
    check("totals", [pg.inner_text(f"#total-{i} strong") for i in range(4)] == ["6", "10", "11", "11"])
    check("wins", "1 round win" in pg.inner_text("#total-0 small") and "0 round wins" in pg.inner_text("#total-1 small"))
    pg.click("#historyBox summary")
    check("history is table with 2 rows", pg.locator("#histTable tbody tr").count() == 2)
    check("tie round has no winner", pg.locator("#histTable tbody tr").nth(1).locator(".cell.win").count() == 0)
    check("winner cell marked", pg.locator("#histTable tbody tr").nth(0).locator(".cell.win").count() == 1)
    # penalty + sign buttons
    pg.fill("#score-1", "4"); pg.click('[data-act="pen"][data-v="30"][data-i="1"]')
    check("penalty adds", pg.input_value("#score-1") == "34")
    pg.click('[data-act="sign"][data-i="1"]')
    check("sign flips", pg.input_value("#score-1") == "-34")
    pg.fill("#score-1", "0")
    # edit a past cell
    cell = pg.locator('.cell[data-r="0"][data-p="3"]'); cell.fill("1"); cell.blur()
    check("edit updates total", pg.inner_text("#total-3 strong") == "3")
    cell.fill("abc"); cell.blur()
    check("invalid edit reverted", pg.input_value('.cell[data-r="0"][data-p="3"]') == "1")
    # invalid score blocks save
    pg.fill("#score-0", "x"); pg.click("#save")
    check("invalid score blocked", pg.inner_text("#roundLabel") == "Round 3")
    pg.fill("#score-0", "0")
    # persistence
    pg.reload(); pg.click('[data-tab="score"]')
    check("survives reload", pg.inner_text("#roundLabel") == "Round 3" and pg.input_value("#name-0") == 'Al"ice<b>')
    # undo
    pg.click("#undo")
    check("undo", pg.inner_text("#roundLabel") == "Round 2")
    # end score banner
    pg.fill("#score-0", "0"); pg.fill("#score-1", "0"); pg.fill("#score-2", "30"); pg.fill("#score-3", "0"); pg.click("#save")
    check("banner shown", not pg.locator("#banner").is_hidden())
    # finish game -> past games
    pg.once("dialog", lambda d: d.accept()); pg.click("#finish")
    check("past game saved", pg.locator("#pastBox").is_visible() and pg.locator("#pastTable tbody tr").count() == 1)
    # reset confirm cancel keeps data
    pg.click("#start"); pg.fill("#score-0", "2"); pg.click("#save")
    pg.once("dialog", lambda d: d.dismiss()); pg.click("#reset")
    check("reset cancel keeps", pg.inner_text("#roundLabel") == "Round 2")
    check("no page errors", not errors)
    pg.screenshot(path="/tmp/kabbu/shot.png", full_page=True)
    b.close()

sys.exit(1 if fails else 0)
