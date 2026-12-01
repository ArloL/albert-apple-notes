import gc
import time
import weakref


def wait_for(predicate, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_indexes_title_and_body(plugin_module, notes_db):
    notes_db.add("Shopping", "oat milk")
    notes_db.add("Empty")
    p = plugin_module.Plugin(db=notes_db.path, poll=60)
    p.updateIndexItems()
    assert [(i.item.text(), i.string) for i in p.index] == [
        ("Shopping", "Shopping"),
        ("Shopping", "oat milk"),
        ("Empty", "Empty"),
    ]


def test_open_action_opens_note(plugin_module, albert, notes_db):
    nid = notes_db.add("Todo")
    p = plugin_module.Plugin(db=notes_db.path, poll=60)
    p.updateIndexItems()
    [action] = p.index[0].item.actions()
    action.callable()
    assert albert.opened == [f"applenotes:note/{nid}"]


def test_subtext(plugin_module):
    Note = plugin_module.Note
    assert plugin_module.subtext(Note("i", "t", "", 0.0, False, "")) == ""
    assert plugin_module.subtext(Note("i", "t", "Work", 0.0, True, "")) == "Work · locked"
    s = plugin_module.subtext(Note("i", "t", "Work", 1_000_000_000.0, False, ""))
    assert s.startswith("Work · 2001-09-")


def test_unreadable_db_warns_and_empties_index(plugin_module, logged, tmp_path):
    p = plugin_module.Plugin(db=tmp_path / "missing.sqlite", poll=60)
    p.updateIndexItems()
    assert p.index == []
    [(level, text)] = logged
    assert level == "warning" and "Full Disk Access" in text


def test_reindexes_when_db_changes(plugin_module, notes_db):
    notes_db.add("first")
    p = plugin_module.Plugin(db=notes_db.path, poll=0.02)
    p.updateIndexItems()
    time.sleep(0.05)
    notes_db.add("second")
    assert wait_for(lambda: "second" in [i.string for i in p.index])


def test_plugin_can_be_collected_and_watcher_stops(plugin_module, notes_db):
    p = plugin_module.Plugin(db=notes_db.path, poll=0.02)
    stop, ref = p._stop, weakref.ref(p)
    del p
    gc.collect()
    assert ref() is None
    assert stop.is_set()


def test_subtext_shows_snippet_for_last_query(plugin_module, albert, notes_db):
    notes_db.add("Shopping", "eggs\nbread\noat milk")
    p = plugin_module.Plugin(db=notes_db.path, poll=60)
    p.updateIndexItems()
    item = p.index[0].item
    p.rankItems(albert.QueryContext("mil"))
    assert item.subtext() == "eggs bread oat milk"
    p.rankItems(albert.QueryContext("shop"))
    assert item.subtext() == "Notes"


def test_snippet(plugin_module):
    f = plugin_module.snippet
    assert f("", "x") is None
    assert f("oat milk", "") is None
    assert f("oat milk", "ilk") is None
    assert f("Oat  Milk", "milk") == "Oat Milk"
    assert f("Käse und Brot", "brot käse") == "Käse und Brot"
    long = " ".join(f"w{i}" for i in range(100))
    s = f(long, "w50")
    assert s.startswith("… ") and s.endswith(" …")
    assert "w50" in s and len(s) <= plugin_module.SNIPPET_WIDTH + 4
    assert s.index("w50") < len(s) // 2
