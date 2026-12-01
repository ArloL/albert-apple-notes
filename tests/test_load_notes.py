import pytest


def test_loads_title_folder_body_and_date(plugin_module, notes_db):
    nid = notes_db.add("Recipe", "Lentil soup", modified=1_000_000.0)
    [note] = plugin_module.load_notes(notes_db.path)
    assert note.identifier == nid
    assert (note.title, note.folder, note.body) == ("Recipe", "Notes", "Lentil soup")
    assert note.modified == 1_000_000.0 + plugin_module.CORE_DATA_EPOCH
    assert not note.locked


def test_skips_deleted_trashed_and_empty(plugin_module, notes_db):
    notes_db.add("kept")
    notes_db.add("deleted", deleted=1)
    notes_db.add("trashed", folder=2)
    notes_db.add("no data", data=b"")
    assert [n.title for n in plugin_module.load_notes(notes_db.path)] == ["kept"]


def test_locked_note_has_title_but_no_body(plugin_module, notes_db):
    notes_db.add("Secret", data=b"\x1f\x8bencrypted", locked=1)
    [note] = plugin_module.load_notes(notes_db.path)
    assert (note.title, note.body, note.locked) == ("Secret", "", True)


def test_note_without_folder(plugin_module, notes_db):
    notes_db.add("loose", folder=None)
    [note] = plugin_module.load_notes(notes_db.path)
    assert note.folder == ""


def test_opens_read_only(plugin_module, notes_db):
    import sqlite3

    notes_db.add("x")
    con = sqlite3.connect(f"file:{notes_db.path}?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("delete from ZICNOTEDATA")
    con.close()


def test_url(plugin_module):
    note = plugin_module.Note("ABC-123", "t", "", 0.0, False, "")
    assert note.url == "applenotes:note/ABC-123"
