"""Smoke test against this Mac's Notes database. Prints counts only, never note content."""

import os
import sqlite3

import pytest

pytestmark = pytest.mark.real_db


@pytest.fixture
def real_db(plugin_module):
    db = plugin_module.NOTES_DB
    if not os.access(db, os.R_OK):
        pytest.skip("Notes database not readable (needs Full Disk Access)")
    try:
        return plugin_module.load_notes(db)
    except sqlite3.Error as e:
        pytest.skip(f"Notes database not readable: {e}")


def test_decodes_most_bodies(real_db):
    unlocked = [n for n in real_db if not n.locked]
    with_body = [n for n in unlocked if n.body]
    assert unlocked
    assert len(with_body) >= 0.9 * len(unlocked), f"{len(with_body)}/{len(unlocked)} decoded"


def test_titles_and_ids(real_db):
    assert all(n.identifier for n in real_db)
    assert sum(bool(n.title) for n in real_db) >= 0.9 * len(real_db)
