"""Browser tests for the Kabbu scorekeeper. Run: python3 tests/run_tests.py
Needs: pip install playwright && playwright install chromium"""
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
from helpers import FILE_URL, ROOT, App, serve  # noqa: E402

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


# ---------- Kabbu call rules ----------
@test
def caller_unique_lowest_succeeds(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    assert a.total(0) == "5" and "1 ✓" in a.calls(0) and "0 ✗" in a.calls(0)


@test
def caller_tied_with_one_other_fails(b):
    a = App(b).start()
    a.round([5, 5, 9, 12], caller=0)
    assert a.total(0) == "5" and a.total(1) == "5"
    assert "0 ✓" in a.calls(0) and "1 ✗" in a.calls(0)


@test
def caller_tied_with_two_others_fails(b):
    a = App(b).start()
    a.round([5, 5, 5, 12], caller=0)
    assert [a.total(i) for i in range(4)] == ["5", "5", "5", "12"]


@test
def caller_not_lowest_fails(b):
    a = App(b).start()
    a.round([9, 5, 7, 12], caller=0)
    assert [a.total(i) for i in range(4)] == ["9", "5", "7", "12"]
    assert "1 ✗" in a.calls(0)


@test
def tie_among_others_gives_caller_no_penalty_when_caller_lowest(b):
    a = App(b).start()
    a.round([2, 7, 7, 12], caller=0)  # others tie, caller unique lowest
    assert [a.total(i) for i in range(4)] == ["2", "7", "7", "12"]


@test
def auto_kabbu_fails_when_someone_has_zero_or_less(b):
    a = App(b).start()
    a.round([0, -1, 8, 9], caller=0)
    assert a.total(0) == "0" and a.total(1) == "-1" and "1 ✗" in a.calls(0)


@test
def ace_negative_score_can_succeed(b):
    a = App(b).start()
    a.round([-1, 3, 4, 5], caller=0)
    assert a.total(0) == "-1" and "1 ✓" in a.calls(0)


@test
def save_needs_a_caller(b):
    a = App(b).start()
    a.enter([1, 2, 3, 4])
    a.page.click("#save")
    assert a.round_label() == "Round 1"
    assert "Pick who called Kabbu" in a.page.inner_text("#toast")
    assert a.page.locator("#call-0.need").count() == 1


@test
def caller_button_toggles_and_resets_after_save(b):
    a = App(b).start()
    a.page.click("#call-1")
    assert a.page.get_attribute("#call-1", "aria-pressed") == "true"
    a.page.click("#call-2")
    assert a.page.get_attribute("#call-1", "aria-pressed") == "false"
    a.page.click("#call-2")
    assert a.page.get_attribute("#call-2", "aria-pressed") == "false"
    a.round([1, 2, 3, 4], caller=1)
    assert all(a.page.get_attribute(f"#call-{i}", "aria-pressed") == "false" for i in range(4))


# ---------- end of game and tie-breaks ----------
@test
def banner_names_lowest_even_if_two_passed_end_score(b):
    a = App(b).start(target=20)
    a.round([25, 22, 3, 5], caller=2)
    assert a.banner() == "End score reached. C wins with 3."


@test
def no_banner_without_end_score(b):
    a = App(b).start()
    a.round([25, 22, 3, 5], caller=2)
    assert a.banner() is None


@test
def tie_break_more_successful_kabbus(b):
    a = App(b).start(target=5)
    a.round([1, 5, 6, 7], caller=0)   # A succeeds
    a.round([4, 0, 8, 9], caller=2)   # C fails; A and B now both at 5
    assert a.total(0) == a.total(1) == "5"
    assert a.banner() == ("End score reached. A wins with 5 on tie-break "
                          "(1 successful Kabbu vs 0).")


@test
def tie_break_fewer_failed_kabbus(b):
    a = App(b).start(target=60)
    a.round([10, 10, 20, 20], caller=1)   # B fails
    a.round([50, 50, 60, 60], caller=2)  # C fails; A and B both at 60
    assert a.total(0) == a.total(1) == "60"
    assert a.banner() == "End score reached. A wins with 60 on tie-break (0 failed vs 1)."


@test
def still_tied_means_play_one_more_round(b):
    a = App(b).start(target=5)
    a.round([5, 5, 9, 9], caller=2)       # C fails; A and B tie with equal records
    assert "Still tied between A, B at 5. Play one more round." in a.banner()
    assert a.page.locator("#banner.again").count() == 1
    a.round([1, 2, 9, 9], caller=0)       # A succeeds: A 6, B 7, both over; A lowest
    assert "A wins with 6" in a.banner()


@test
def banner_hides_after_undo_and_after_edit(b):
    a = App(b).start(target=20)
    a.round([25, 22, 3, 5], caller=2)
    assert a.banner()
    a.page.click("#undo")
    assert a.banner() is None
    a.round([25, 22, 3, 5], caller=2)
    a.open_history()
    for p, v in ((0, "10"), (1, "10")):
        c = a.page.locator(f'.cell[data-r="0"][data-p="{p}"]')
        c.fill(v)
        c.blur()
    assert a.banner() is None


@test
def end_score_must_be_a_positive_whole_number(b):
    a = App(b)
    a.page.fill("#target", "abc")
    a.page.click("#start")
    assert a.page.locator("#target.invalid").count() == 1
    assert a.page.locator("#boardView.active").count() == 0


# ---------- history table ----------
@test
def history_is_a_table_with_marks_and_totals(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    a.round([5, 5, 9, 12], caller=1)
    a.open_history()
    assert a.page.locator("#histTable tbody tr").count() == 2
    assert a.page.locator("#histTable tbody tr").nth(0).locator("td.cbad").count() == 1
    assert a.page.locator("#histTable tbody tr").nth(1).locator("td.cok").count() == 1
    foot = a.page.inner_text("#histTable tfoot")
    assert "Total" in foot and "Kabbus" in foot


@test
def edit_past_score_rechecks_penalty(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    assert a.total(0) == "5"
    a.open_history()
    c = a.page.locator('.cell[data-r="0"][data-p="0"]')
    c.fill("8")
    c.blur()
    assert a.total(0) == "8" and "1 ✗" in a.calls(0)


@test
def invalid_edit_is_reverted(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    a.open_history()
    c = a.page.locator('.cell[data-r="0"][data-p="1"]')
    c.fill("abc")
    c.blur()
    assert a.page.input_value('.cell[data-r="0"][data-p="1"]') == "8"
    assert a.total(1) == "8"


@test
def change_caller_in_history(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    a.open_history()
    a.page.click('button.mk[data-r="0"][data-p="1"]')   # B was not lowest, now the caller
    assert a.total(0) == "5" and a.total(1) == "8" and "1 ✗" in a.calls(1)


@test
def all_rounds_are_kept(b):
    a = App(b).start()
    for _ in range(12):
        a.round([1, 2, 3, 4], caller=0)
    a.open_history()
    assert a.page.locator("#histTable tbody tr").count() == 12


# ---------- saving and bad data ----------
@test
def game_survives_reload_and_names_are_safe(b):
    a = App(b).start(names=('Al"ice<b>', "B", "C", "D"))
    a.round([1, 2, 3, 4], caller=0)
    a.reload()
    assert a.round_label() == "Round 2"
    assert a.page.input_value("#name-0") == 'Al"ice<b>'
    assert a.total(0) == "1"


@test
def undo_removes_last_round(b):
    a = App(b).start()
    a.round([1, 2, 3, 4], caller=0)
    a.round([9, 2, 3, 4], caller=1)
    a.page.click("#undo")
    assert a.round_label() == "Round 2" and a.total(1) == "2"
    assert a.page.locator("#undo:disabled").count() == 0
    a.page.click("#undo")
    assert a.page.locator("#undo:disabled").count() == 1


def _boots_clean_with(b, raw):
    a = App(b, init_script=f"localStorage.setItem('kabbu.v2', {json.dumps(raw)});")
    ok = a.page.locator("#setupView.active").count() == 1 and not a.errors
    a.close()
    return ok


@test
def broken_json_starts_clean(b):
    assert _boots_clean_with(b, "{not json")


@test
def wrong_shape_starts_clean(b):
    bad = [
        {"players": ["A", "B"], "rounds": [{"scores": [1], "caller": 0}], "started": True},
        {"players": ["A", "B"], "rounds": [{"scores": [1, 2], "caller": 5}], "started": True},
        {"players": ["A", "B"], "rounds": [{"scores": [1, 2]}], "started": True},
        {"players": ["A", "B"], "rounds": [{"scores": ["x", 2], "caller": 0}], "started": True},
        {"players": "nope", "rounds": []},
    ]
    for s in bad:
        assert _boots_clean_with(b, json.dumps(s)), s


@test
def good_saved_game_loads(b):
    s = {"players": ["A", "B"], "rounds": [{"scores": [1, 2], "caller": 0}],
         "target": None, "started": True, "past": []}
    a = App(b, init_script=f"localStorage.setItem('kabbu.v2', {json.dumps(json.dumps(s))});")
    assert a.round_label() == "Round 2" and a.total(0) == "1"


# ---------- players ----------
@test
def two_and_eight_players(b):
    for n in (2, 8):
        a = App(b).start(names=tuple(f"P{i}" for i in range(n)))
        a.round(list(range(1, n + 1)), caller=0)
        assert a.page.locator(".player").count() == n and a.total(0) == "1"
        a.close()


@test
def blank_name_becomes_player_number(b):
    a = App(b)
    a.page.click("#start")
    assert a.page.input_value("#name-0") == "Player 1" and a.page.input_value("#name-3") == "Player 4"


@test
def rename_during_game_updates_history_and_saves(b):
    a = App(b).start()
    a.round([1, 2, 3, 4], caller=0)
    a.page.fill("#name-1", "Zed")
    a.page.locator("#name-1").blur()
    a.open_history()
    assert "Zed" in a.page.inner_text("#histTable thead")
    a.reload()
    assert a.page.input_value("#name-1") == "Zed"


@test
def change_players_keeps_game_until_start(b):
    a = App(b).start()
    a.round([1, 2, 3, 4], caller=0)
    a.more("#change")
    assert a.page.locator("#setupView.active").count() == 1
    a.page.click("#cancelSetup")
    assert a.round_label() == "Round 2"
    a.more("#change")
    a.page.once("dialog", lambda d: d.dismiss())
    a.page.click("#start")
    assert a.page.locator("#setupView.active").count() == 1
    a.page.click("#cancelSetup")
    assert a.round_label() == "Round 2"
    a.more("#change")
    a.page.once("dialog", lambda d: d.accept())
    a.page.click("#start")
    assert a.round_label() == "Round 1"


@test
def reset_asks_first(b):
    a = App(b).start()
    a.round([1, 2, 3, 4], caller=0)
    a.page.once("dialog", lambda d: d.dismiss())
    a.more("#reset")
    assert a.round_label() == "Round 2"
    a.page.once("dialog", lambda d: d.accept())
    a.more("#reset")
    assert a.round_label() == "Round 1" and a.total(0) == "0"


# ---------- score entry ----------
@test
def sign_and_penalty_buttons(b):
    a = App(b).start()
    p = a.page
    p.fill("#score-0", "")
    p.click('[data-act="sign"][data-i="0"]')
    assert p.input_value("#score-0") == "-"
    p.fill("#score-0", "4")
    p.click('[data-act="pen"][data-v="30"][data-i="0"]')
    assert p.input_value("#score-0") == "34"
    p.click('[data-act="sign"][data-i="0"]')
    assert p.input_value("#score-0") == "-34"
    p.fill("#score-0", "4")
    p.click('[data-act="pen"][data-v="50"][data-i="0"]')
    assert p.input_value("#score-0") == "54"


@test
def invalid_score_blocks_save(b):
    a = App(b).start()
    a.enter([1, "x", 3, 4], caller=0)
    a.page.click("#save")
    assert a.round_label() == "Round 1" and a.page.locator("#score-1.invalid").count() == 1


@test
def enter_key_moves_on_and_saves_on_last(b):
    a = App(b).start()
    p = a.page
    p.click("#call-0")
    p.focus("#score-0")
    p.keyboard.press("Enter")
    assert p.evaluate("document.activeElement.id") == "score-1"
    p.fill("#score-3", "7")
    p.focus("#score-3")
    p.keyboard.press("Enter")
    assert a.round_label() == "Round 2"


# ---------- finish, past games, share ----------
@test
def finish_game_saves_past_game_safely(b):
    a = App(b).start(names=("<script>alert(1)</script>", "B", "C", "D"))
    a.round([1, 2, 3, 4], caller=0)
    a.page.once("dialog", lambda d: d.accept())
    a.more("#finish")
    assert a.page.locator("#setupView.active").count() == 1
    a.page.click("#pastBox summary")
    text = a.page.inner_text("#pastTable")
    assert "<script>" in text and a.page.locator("#pastTable script").count() == 0
    assert a.page.locator("#pastTable tbody tr").count() == 1 and "1✓" in text
    a.reload()
    assert a.page.locator("#pastBox").is_visible()
    a.page.click("#pastBox summary")
    a.page.once("dialog", lambda d: d.accept())
    a.page.click("#clearPast")
    assert a.page.locator("#pastBox").is_hidden()


@test
def finish_and_share_are_disabled_without_rounds(b):
    a = App(b).start()
    a.page.click("#more summary")
    assert a.page.locator("#finish:disabled").count() == 1
    assert a.page.locator("#share:disabled").count() == 1


@test
def share_text_has_standings_and_leader(b):
    stub = ("Object.defineProperty(navigator,'share',{value:undefined,configurable:true});"
            "window.__copied=null;Object.defineProperty(navigator,'clipboard',"
            "{value:{writeText:t=>{window.__copied=t;return Promise.resolve()}},configurable:true});")
    a = App(b, init_script=stub).start()
    a.round([5, 8, 9, 12], caller=0)
    a.more("#share")
    text = a.page.evaluate("window.__copied")
    assert text and "A: 5 (1 ✓ 0 ✗)" in text and "Leading: A" in text
    assert "Tie: Tie" not in text


@test
def more_menu_closes_after_click_and_on_outside_click(b):
    a = App(b).start()
    a.page.click("#more summary")
    assert a.page.evaluate("document.getElementById('more').open")
    a.page.mouse.click(5, 300)
    assert not a.page.evaluate("document.getElementById('more').open")


# ---------- card powers ----------
POWERS = [
    ("A–6", "Swap with one of your cards."),
    ("7–8", "Look at one of your cards."),
    ("9–10", "Look at one card of another player."),
    ("Jack", "Swap one of your cards with one of another player’s cards. Do not look."),
    ("Queen", "Look at one of your cards and one of another player’s cards. Swap them."),
    ("King", "Discard it."),
]


def _rows(page, selector):
    out = []
    for li in page.locator(f"{selector} li.power").all():
        rank = li.locator(".rank").inner_text().replace("Drawn card", "").strip()
        out.append((rank, " ".join(li.locator(".powerBody p").inner_text().split())))
    return out


@test
def card_powers_tab_has_the_six_short_rows(b):
    a = App(b, tab="cards")
    assert a.page.locator("#cardsPanel.active").count() == 1
    assert _rows(a.page, "#powerList") == POWERS


@test
def card_powers_tab_works_with_keyboard(b):
    a = App(b, tab=None)
    a.page.focus('.tab[data-tab="cards"]')
    a.page.keyboard.press("Enter")
    assert a.page.locator("#cardsPanel.active").count() == 1
    assert a.page.get_attribute('.tab[data-tab="cards"]', "aria-selected") == "true"
    assert a.page.locator("#play.active, #score.active").count() == 0


@test
def card_powers_hash_opens_the_tab_and_keeps_tabs_in_view(b):
    ctx = b.new_context(viewport={"width": 390, "height": 800})
    App.opened.append(ctx)
    pg = ctx.new_page()
    pg.goto(FILE_URL + "#cards")
    assert pg.locator("#cardsPanel.active").count() == 1
    assert pg.evaluate("window.scrollY") == 0
    pg.click('.tab[data-tab="play"]')
    assert "#cards" not in pg.url


@test
def score_tab_has_no_floating_cards_button_or_sheet(b):
    a = App(b).start()
    assert a.page.locator("#fab").count() == 0 and a.page.locator("#cardsSheet").count() == 0
    assert a.page.locator("#powerList").count() == 1   # the list lives only in the Card powers tab


@test
def page_ids_are_unique(b):
    a = App(b, tab="cards")
    dup = a.page.evaluate("""() => { const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
        return ids.filter((x, i) => ids.indexOf(x) !== i); }""")
    assert dup == [], dup


@test
def tabs_fit_on_one_line_on_a_phone(b):
    a = App(b, tab=None)
    heights = a.page.evaluate("[...document.querySelectorAll('.tab')].map(t => t.getBoundingClientRect().height)")
    assert max(heights) < 60, heights


# ---------- fast score entry on phones ----------
@test
def score_boxes_open_the_number_pad(b):
    a = App(b).start()
    modes = a.page.evaluate("[...document.querySelectorAll('.score')].map(e => e.inputMode)")
    assert modes == ["numeric"] * 4, modes
    # history cells keep the full keyboard, because the number pad has no minus key
    a.round([1, 2, 3, 4], caller=0)
    a.open_history()
    assert a.page.evaluate("document.querySelector('.cell').inputMode") == "text"


@test
def tapping_a_score_selects_it_so_typing_replaces_it(b):
    a = App(b).start()
    a.page.click("#score-2")
    a.page.wait_for_timeout(100)
    sel = a.page.evaluate("(() => { const e = document.activeElement; return [e.selectionStart, e.selectionEnd, e.value.length]; })()")
    assert sel == [0, 1, 1], sel
    a.page.keyboard.type("12")
    assert a.page.input_value("#score-2") == "12"


@test
def entry_bar_steps_through_players_and_finishes(b):
    a = App(b, touch=True).start()
    p = a.page
    assert p.locator("#entryBar").is_hidden()
    p.focus("#score-0")
    assert p.locator("#entryBar").is_visible() and "Next · B" in p.inner_text("#barNext")
    p.click("#barNext")
    assert p.evaluate("document.activeElement.id") == "score-1"
    p.click("#barNext"); p.click("#barNext")
    assert p.evaluate("document.activeElement.id") == "score-3"
    assert p.inner_text("#barNext").strip() == "Done"
    p.click("#barNext")
    assert p.evaluate("document.activeElement.tagName") == "BODY"
    p.locator("#entryBar").wait_for(state="hidden")


@test
def entry_bar_sign_button_keeps_the_keyboard_and_flips_the_score(b):
    a = App(b, touch=True).start()
    p = a.page
    p.focus("#score-1")
    p.keyboard.type("1")
    p.click("#barSign")
    assert p.input_value("#score-1") == "-1"
    assert p.evaluate("document.activeElement.id") == "score-1"       # keyboard stays open
    p.click("#barSign")
    assert p.input_value("#score-1") == "1"
    p.fill("#score-1", "")
    p.click("#barSign")
    assert p.input_value("#score-1") == "-"


@test
def entry_bar_shows_only_on_touch(b):
    a = App(b, touch=True).start()
    a.page.focus("#score-0")
    assert a.page.locator("#entryBar").is_visible()
    d = App(b).start()                       # mouse and keyboard: no bar
    d.page.focus("#score-0")
    assert d.page.locator("#entryBar").is_hidden()


@test
def focused_score_stays_in_view_on_a_phone(b):
    a = App(b, touch=True).start(names=tuple("ABCDEFGH"))
    p = a.page
    p.focus("#score-7")
    p.wait_for_timeout(700)
    box = p.locator("#score-7").bounding_box()
    h = p.evaluate("window.innerHeight")
    assert 0 <= box["y"] and box["y"] + box["height"] <= h - 60, (box, h)


@test
def entry_bar_flow_can_save_a_whole_round(b):
    a = App(b, touch=True).start()
    p = a.page
    p.click("#call-0")
    p.focus("#score-0")
    for v in ("3", "9", "4", "7"):
        p.keyboard.type(v)
        p.click("#barNext")
    p.click("#save")
    assert [a.total(i) for i in range(4)] == ["3", "9", "4", "7"]


# ---------- files and offline ----------
@test
def manifest_icon_and_page_links(b):
    m = json.loads((ROOT / "manifest.webmanifest").read_text())
    assert m["display"] == "standalone" and m["icons"] and m["start_url"]
    ET.fromstring((ROOT / "icon.svg").read_text())
    html = (ROOT / "index.html").read_text()
    assert 'rel="manifest"' in html and "sw.js" in html
    assert "addEventListener('fetch'" in (ROOT / "sw.js").read_text()


@test
def service_worker_registers_on_localhost(b):
    srv, url = serve()
    try:
        a = App(b, url=url)
        ready = a.page.evaluate(
            "Promise.race([navigator.serviceWorker.ready.then(()=>true),"
            "new Promise(r=>setTimeout(()=>r(false),8000))])")
        assert ready is True
        a.close()
    finally:
        srv.shutdown()


@test
def rules_guide_text_is_intact(b):
    a = App(b)
    a.page.click('.tab[data-tab="play"]')
    text = a.page.inner_text("#play")
    for s in ("Auto-Kabbu", "Matching discards", "Kabbu called without the unique lowest total",
              "+50 penalty"):
        assert s in text, s


# ---------- keeping saved games safe ----------
CLIP = ("Object.defineProperty(navigator,'share',{value:undefined,configurable:true});"
        "window.__copied=null;Object.defineProperty(navigator,'clipboard',"
        "{value:{writeText:t=>{window.__copied=t;return Promise.resolve()}},configurable:true});")


def _backups(page):
    return page.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('kabbu.backup.')).sort()"
                         ".map(k=>localStorage.getItem(k))")


@test
def unreadable_save_is_kept_and_user_is_told(b):
    raw = '{"players":["A","B"],"rounds":[{"scores":[1],"caller":0}],"started":true}'
    a = App(b, init_script=f"localStorage.setItem('kabbu.v2', {json.dumps(raw)});")
    assert a.page.locator("#recoverNote").is_visible()
    assert _backups(a.page) == [raw]
    a.page.click("#dismissOld")
    assert a.page.locator("#recoverNote").is_hidden()


@test
def copy_old_data_button_copies_the_kept_copy(b):
    raw = "{not json"
    a = App(b, init_script=CLIP + f"localStorage.setItem('kabbu.v2', {json.dumps(raw)});")
    a.page.click("#copyOld")
    assert a.page.evaluate("window.__copied") == raw


@test
def save_from_a_newer_app_is_not_used_or_lost(b):
    raw = json.dumps({"v": 99, "players": ["A", "B"], "rounds": [], "started": True})
    a = App(b, init_script=f"localStorage.setItem('kabbu.v2', {json.dumps(raw)});")
    assert a.page.locator("#setupView.active").count() == 1
    assert _backups(a.page) == [raw]


@test
def clean_start_and_normal_save_show_no_notice(b):
    a = App(b)
    assert a.page.locator("#recoverNote").is_hidden() and _backups(a.page) == []
    a.start().round([5, 8, 9, 12], caller=0)
    a.reload()
    assert a.page.locator("#recoverNote").is_hidden() and a.total(0) == "5"


@test
def only_the_newest_three_backups_are_kept(b):
    a = App(b)
    for i in range(5):
        a.page.evaluate(f"localStorage.setItem('kabbu.v2', '{{bad{i}')")
        a.page.reload()
    got = _backups(a.page)
    assert len(got) == 3 and got[-1] == "{bad4", got


@test
def saves_carry_a_version_number(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    assert json.loads(a.page.evaluate("localStorage.getItem('kabbu.v2')"))["v"] == 2


@test
def old_save_without_version_still_loads_and_gets_one(b):
    s = {"players": ["A", "B"], "rounds": [{"scores": [1, 2], "caller": 0}],
         "target": None, "started": True, "past": []}
    a = App(b, init_script=f"localStorage.setItem('kabbu.v2', {json.dumps(json.dumps(s))});")
    assert a.total(0) == "1" and a.page.locator("#recoverNote").is_hidden()
    a.round([3, 4], caller=0)
    assert json.loads(a.page.evaluate("localStorage.getItem('kabbu.v2')"))["v"] == 2


@test
def browser_is_asked_to_keep_the_data_once(b):
    stub = ("window.__persist=0;Object.defineProperty(navigator,'storage',{value:"
            "{persist:()=>{window.__persist++;return Promise.resolve(true)}},configurable:true});")
    a = App(b, init_script=stub)
    assert a.page.evaluate("window.__persist") == 0
    a.start().round([5, 8, 9, 12], caller=0).round([6, 8, 9, 12], caller=0)
    assert a.page.evaluate("window.__persist") == 1


@test
def storage_that_fails_gives_a_warning_and_no_crash(b):
    stub = "Storage.prototype.setItem=function(){throw new Error('full')};"
    a = App(b, init_script=stub).start()
    assert "cannot save" in a.page.inner_text("#toast").lower()
    a.round([5, 8, 9, 12], caller=0)
    assert not a.errors and a.total(0) == "5"


NAMES = ("Zoë <b>", "Ann & Bo", "李", "D'Arcy")


def _code_for(b, names=NAMES):
    a = App(b, init_script=CLIP).start(names=names)
    a.round([5, 8, 9, 12], caller=0)
    a.round([20, 8, 9, 12], caller=0)
    a.more("#backup")
    a.page.click("#copyCode")
    code = a.page.evaluate("window.__copied")
    assert code and code.startswith("KABBU1.")
    return a, code


@test
def game_code_round_trip_to_a_blank_phone(b):
    a, code = _code_for(b)
    want = [a.total(i) for i in range(4)]
    c = App(b)
    c.page.click("#restoreSetup")
    c.page.fill("#codeIn", "my game:\n" + code + "\nthanks")
    c.page.click("#restoreCode")
    c.page.wait_for_selector("#boardView.active", state="attached")
    c.page.click('.tab[data-tab="score"]')
    assert [c.total(i) for i in range(4)] == want and c.round_label() == "Round 3"
    assert json.loads(c.page.evaluate("localStorage.getItem('kabbu.v2')"))["players"] == list(NAMES)
    assert "1 ✓" in c.calls(0) or "1 ✗" in c.calls(0)
    assert not c.errors
    c.reload()
    assert [c.total(i) for i in range(4)] == want


@test
def game_code_keeps_past_games(b):
    a = App(b, init_script=CLIP).start()
    a.round([5, 8, 9, 12], caller=0)
    a.page.once("dialog", lambda d: d.accept())
    a.more("#finish")
    a.page.click("#restoreSetup")
    a.page.click("#copyCode")
    code = a.page.evaluate("window.__copied")
    c = App(b)
    c.page.click("#restoreSetup")
    c.page.fill("#codeIn", code)
    c.page.click("#restoreCode")
    c.page.wait_for_selector("#setupView.active", state="attached")
    c.page.wait_for_function("document.getElementById('pastCount').textContent.includes('1')")
    assert "(1)" in c.page.inner_text("#pastCount")


@test
def bad_code_shows_an_error_and_changes_nothing(b):
    a = App(b).start()
    a.round([5, 8, 9, 12], caller=0)
    a.more("#backup")
    for bad in ("", "hello", "KABBU1.!!!", "KABBU1.e30=.", "KABBU1." + "QQ" * 10 + "."):
        a.page.fill("#codeIn", bad)
        a.page.click("#restoreCode")
        assert a.page.locator("#codeErr").is_visible(), bad
    a.page.click("#backupClose")
    assert a.total(0) == "5" and not a.errors


@test
def restore_asks_before_replacing_a_game(b):
    a, code = _code_for(b)
    d = App(b).start()
    d.round([1, 2, 3, 4], caller=0)
    d.more("#backup")
    d.page.fill("#codeIn", code)
    d.page.once("dialog", lambda x: x.dismiss())
    d.page.click("#restoreCode")
    d.page.click("#backupClose")
    assert d.total(0) == "1"


@test
def copy_code_shows_the_code_when_clipboard_is_missing(b):
    stub = "Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});"
    a = App(b, init_script=stub).start()
    a.round([5, 8, 9, 12], caller=0)
    a.more("#backup")
    a.page.click("#copyCode")
    assert a.page.locator("#codeOut").is_visible()
    assert a.page.input_value("#codeOut").startswith("KABBU1.")


@test
def backup_sheet_opens_and_closes_from_both_places(b):
    a = App(b)
    a.page.click("#restoreSetup")
    assert a.page.evaluate("document.getElementById('backupSheet').open")
    a.page.keyboard.press("Escape")
    assert not a.page.evaluate("document.getElementById('backupSheet').open")
    a.start()
    a.more("#backup")
    assert a.page.evaluate("document.getElementById('backupSheet').open")
    assert not a.page.evaluate("document.getElementById('more').open")
    a.page.click("#backupClose")
    assert not a.page.evaluate("document.getElementById('backupSheet').open")


ASK_CASES = [("what does a queen do","queen"),("what happens when i draw a king","king"),("jack power","jack"),("what does a 3 do","p16"),("what does an ace do","p16"),("what does a three do","p16"),("what does a 7 do","p78"),("what does 10 do","p910"),
("how much is a king worth","values"),("how many points is an ace","values"),("what is a jack worth","values"),("what is the value of a queen","values"),
("what if two people tie","tie"),("scores are tied who wins","tie"),("what happens if i call kabbu and lose","failcall"),("called kabbu but not lowest","failcall"),
("penalty for wrong discard","wrongmatch"),("what if i discard a card that does not match","wrongmatch"),("how does matching work","match"),
("can i pick from the discard pile","pile"),("can i take from discard","pile"),("how do i deal","setup"),("how do i set up","setup"),
("how many players","players"),("what is auto kabbu","auto"),("when can i call kabbu","callwhen"),("what happens after kabbu is called","aftercall"),
("what are the penalties","penalties"),("how do i win","goal"),("what is the goal","goal"),("i have no cards left","nocards"),
("can i look at my cards","look"),("what if i peek out of turn","outofturn"),("how does the app handle a failed kabbu","appfail"),
("how does the game end","endscore"),("what is the end score","endscore"),("i entered a wrong score","fix"),("how do i undo","fix"),
("how do i save my game","save"),("how do i backup","save"),("how to share","share"),("start a new game","newgame"),("what is kabbu","what"),
("discard from another players grid","othergrid"),("what happens on my turn","turn"),
("what is the weather","none"),("how to cook rice","none"),("asdf","none"),("who starts first","none"),("how many cards in the deck","none"),("what is the capital of france","none")]


def _ask(a, text):
    a.page.fill("#askInput", text)
    a.page.press("#askInput", "Enter")
    return a.page.get_attribute("#askAnswer", "data-id")


# ---------- rules helper ----------
@test
def rules_helper_answers_many_ways_of_asking(b):
    a = App(b, tab="play")
    bad = [(q, exp, got) for q, exp in ASK_CASES if (got := _ask(a, q)) != exp]
    assert not bad, bad
    assert not a.errors


@test
def rules_helper_every_listed_question_finds_its_own_answer(b):
    a = App(b, tab="play")
    n = a.page.locator("#askList button").count()
    assert n >= 30
    for i in range(n):
        btn = a.page.locator("#askList button").nth(i)
        q = btn.text_content()
        a.page.fill("#askInput", q)
        a.page.press("#askInput", "Enter")
        shown = a.page.inner_text("#askAnswer h3")
        assert shown == q, (q, shown)
        btn.evaluate("e => e.click()")
        assert a.page.inner_text("#askAnswer h3") == q


@test
def rules_helper_says_it_does_not_know_and_offers_questions(b):
    a = App(b, tab="play")
    assert _ask(a, "who starts first") == "none"
    assert "do not know" in a.page.inner_text("#askAnswer")
    assert a.page.locator("#askAnswer button").count() >= 3
    a.page.locator("#askAnswer button").first.click()
    assert a.page.get_attribute("#askAnswer", "data-id") not in ("none", "")


@test
def rules_helper_empty_question_hides_answer_and_chips_work(b):
    a = App(b, tab="play")
    assert a.page.locator("#askAnswer").is_hidden()
    a.page.locator("#askChips button").first.click()
    assert a.page.locator("#askAnswer").is_visible()
    a.page.fill("#askInput", "   ")
    a.page.press("#askInput", "Enter")
    assert a.page.locator("#askAnswer").is_hidden()


@test
def rules_helper_is_the_same_every_time_and_works_offline(b):
    a = App(b, tab="play")
    first = [(_ask(a, q), a.page.inner_text("#askAnswer")) for q, _ in ASK_CASES]
    a.page.reload()
    a.page.click('.tab[data-tab="play"]')
    again = [(_ask(a, q), a.page.inner_text("#askAnswer")) for q, _ in ASK_CASES]
    assert first == again
    assert "fetch(" not in (ROOT / "index.html").read_text()


@test
def rules_helper_answers_agree_with_the_written_rules(b):
    a = App(b, tab="play")
    rules = " ".join(a.page.inner_text("#play .guide").split())
    for q, want in (("what does a queen do", None), ("what does a king do", None), ("what does a jack do", None),
                    ("what does a 7 do", None), ("what does a 9 do", None), ("what does an ace do", None)):
        _ask(a, q)
        ans = " ".join(a.page.inner_text("#askAnswer p").split())
        body = ans.split(": ", 1)[1]
        assert body in rules, (q, body)
    for q, bits in (("what are the penalties", ("+30", "+30", "+50")), ("how much is a king worth", ("King 30", "Jack and Queen 10", "Ace −1"))):
        _ask(a, q)
        text = a.page.inner_text("#askAnswer")
        assert all(x in text for x in bits), (q, text)
    for fact in ("30-point penalty", "50-point penalty", "score of 0"):
        assert fact in rules, fact


@test
def rules_helper_does_not_change_the_rules_text(b):
    a = App(b, tab="play")
    text = a.page.inner_text("#play .guide")
    for s in ("Auto-Kabbu", "Matching discards", "Calling Kabbu", "Card values and penalties"):
        assert s in text, s

# ---------- UI overhaul ----------
@test
def score_rows_are_compact_with_a_column_header(b):
    a = App(b, touch=True).start()
    assert a.page.locator(".colsHead").count() == 1
    h = [a.page.locator(f"#name-{i}").evaluate("e => e.closest('.player').getBoundingClientRect().height") for i in range(4)]
    assert max(h) < 90, h
    assert a.page.locator("#call-0").evaluate("e => e.getBoundingClientRect().width") <= 48


@test
def caller_is_a_radio_style_circle(b):
    a = App(b).start()
    a.page.click("#call-1")
    assert a.page.inner_text("#call-1").strip() == "✓"
    assert a.page.inner_text("#call-0").strip() == ""
    assert "called Kabbu" in a.page.get_attribute("#call-1", "aria-label")


@test
def tool_chips_do_not_shift_the_layout_on_focus(b):
    a = App(b).start()
    y0 = a.page.locator("#total-3").evaluate("e => e.getBoundingClientRect().top")
    a.page.focus("#score-0")
    y1 = a.page.locator("#total-3").evaluate("e => e.getBoundingClientRect().top")
    assert y0 == y1


@test
def entry_bar_has_a_plus_30_button(b):
    a = App(b, touch=True).start()
    a.page.focus("#score-1")
    a.page.fill("#score-1", "4")
    a.page.click("#barPen")
    assert a.page.input_value("#score-1") == "34"


@test
def bottom_tab_bar_on_phone_and_top_on_desktop(b):
    a = App(b, tab=None)
    assert a.page.locator(".tabs").evaluate("e => getComputedStyle(e).position") == "fixed"
    ctx = b.new_context(viewport={"width": 1000, "height": 800})
    App.opened.append(ctx)
    pg = ctx.new_page()
    pg.goto(FILE_URL)
    assert pg.locator(".tabs").evaluate("e => getComputedStyle(e).position") != "fixed"


@test
def dark_mode_uses_dark_colors(b):
    ctx = b.new_context(viewport={"width": 390, "height": 800}, color_scheme="dark")
    App.opened.append(ctx)
    pg = ctx.new_page()
    pg.goto(FILE_URL)
    bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    r, g, bl = [int(x) for x in bg[bg.index("(") + 1:bg.index(")")].split(",")[:3]]
    assert r < 60 and g < 60 and bl < 60, bg
    assert pg.locator('meta[name="theme-color"]').count() == 2


@test
def keep_screen_on_toggle_uses_wake_lock(b):
    stub = ("window.__locks=0;Object.defineProperty(navigator,'wakeLock',{value:{request:function(){window.__locks++;"
            "return Promise.resolve({release:function(){return Promise.resolve()},addEventListener:function(){}})}}});")
    a = App(b, init_script=stub).start()
    a.more("#wake")
    assert a.page.evaluate("window.__locks") == 1
    assert a.page.evaluate("localStorage.getItem('kabbu.wake')") == "1"
    a.more("#wake")
    assert a.page.evaluate("localStorage.getItem('kabbu.wake')") == "0"


@test
def keep_screen_on_hidden_without_wake_lock(b):
    a = App(b, init_script="Object.defineProperty(navigator,'wakeLock',{value:undefined})").start()
    a.page.click("#more summary")
    assert not a.page.locator("#wake").is_visible()


@test
def rules_helper_chip_shows_answer_and_all_sheet_opens(b):
    a = App(b, tab="play")
    a.page.click("#askChips button >> nth=0")
    assert a.page.is_visible("#askAnswer")
    a.page.click("#askAll")
    assert a.page.evaluate("document.querySelector('#askSheet').open")
    a.page.click("#askList button >> nth=2")
    assert not a.page.evaluate("document.querySelector('#askSheet').open")
    assert a.page.get_attribute("#askAnswer", "data-id")


@test
def rules_helper_clear_button_resets(b):
    a = App(b, tab="play")
    a.page.fill("#askInput", "queen")
    assert a.page.is_visible("#askClear")
    a.page.press("#askInput", "Enter")
    assert a.page.is_visible("#askAnswer")
    a.page.click("#askClear")
    assert a.page.input_value("#askInput") == ""
    assert not a.page.is_visible("#askAnswer")


@test
def no_horizontal_overflow_on_a_phone(b):
    for tab in ("play", "score", "cards"):
        a = App(b, tab=tab, touch=True)
        assert a.page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), tab


@test
def restore_from_code_is_a_link_on_setup(b):
    a = App(b)
    assert "linkBtn" in a.page.get_attribute("#restoreSetup", "class")

# ---------- no automatic penalty ----------
@test
def failed_kabbu_adds_no_automatic_penalty(b):
    a = App(b).start()
    a.round([12, 5, 7, 9], caller=0)
    assert a.total(0) == "12" and "1 ✗" in a.calls(0)
    assert "Add the penalty" in a.page.inner_text("#toast")


@test
def player_adds_the_penalty_with_the_plus_50_chip(b):
    a = App(b).start()
    a.page.fill("#score-0", "12")
    a.page.click('[data-act="pen"][data-v="50"][data-i="0"]')
    assert a.page.input_value("#score-0") == "62"
    a.enter([62, 5, 7, 9], caller=0)
    a.page.click("#save")
    assert a.total(0) == "62" and "1 ✗" in a.calls(0)


@test
def entry_bar_has_a_plus_50_button(b):
    a = App(b, touch=True).start()
    a.page.focus("#score-1")
    a.page.fill("#score-1", "4")
    a.page.click("#barPen50")
    assert a.page.input_value("#score-1") == "54"


@test
def history_mark_for_failed_kabbu_has_no_penalty_text(b):
    a = App(b).start()
    a.round([12, 5, 7, 9], caller=0)
    a.open_history()
    assert a.page.locator("button.mk").nth(0).inner_text().strip() == "✗"



def main():
    failed = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fn in TESTS:
            try:
                fn(browser)
                print("PASS", fn.__name__)
            except Exception as e:  # noqa: BLE001
                failed.append(fn.__name__)
                print("FAIL", fn.__name__, "-", repr(e)[:300])
            finally:
                App.close_all()
        browser.close()
    print(f"\n{len(TESTS) - len(failed)}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
