"""Builders for synthetic Notes data."""

import gzip
import sqlite3
from pathlib import Path


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def pb_len(field: int, payload: bytes) -> bytes:
    return _varint(field << 3 | 2) + _varint(len(payload)) + payload


def pb_varint(field: int, value: int) -> bytes:
    return _varint(field << 3) + _varint(value)


def note_blob(text: str) -> bytes:
    """Minimal NoteStoreProto: document (2) → note (3) → note_text (2), with noise fields."""
    note = pb_varint(1, 7) + pb_len(2, text.encode()) + pb_len(5, b"\x08\x01")
    document = pb_varint(2, 0) + pb_len(3, note)
    return gzip.compress(pb_varint(1, 0) + pb_len(2, document))


SCHEMA = """
create table ZICNOTEDATA (Z_PK integer primary key, ZDATA blob);
create table ZICCLOUDSYNCINGOBJECT (
    Z_PK integer primary key, ZIDENTIFIER text, ZTITLE1 text, ZTITLE2 text,
    ZFOLDER integer, ZFOLDERTYPE integer, ZNOTEDATA integer,
    ZMODIFICATIONDATE1 real, ZISPASSWORDPROTECTED integer, ZMARKEDFORDELETION integer);
"""


class NotesDB:
    def __init__(self, path: Path):
        self.path = path
        con = sqlite3.connect(path)
        con.executescript(SCHEMA)
        con.execute("insert into ZICCLOUDSYNCINGOBJECT (Z_PK, ZTITLE2) values (1, 'Notes')")
        con.execute(
            "insert into ZICCLOUDSYNCINGOBJECT (Z_PK, ZTITLE2, ZFOLDERTYPE) values (2, 'Trash', 1)"
        )
        con.commit()
        con.close()
        self.next_pk = 100

    def add(self, title, text="", folder=1, data=None, modified=0.0, locked=0, deleted=0):
        pk, self.next_pk = self.next_pk, self.next_pk + 1
        blob = note_blob(text) if data is None else data
        con = sqlite3.connect(self.path)
        con.execute("insert into ZICNOTEDATA values (?, ?)", (pk, blob))
        con.execute(
            "insert into ZICCLOUDSYNCINGOBJECT (Z_PK, ZIDENTIFIER, ZTITLE1, ZFOLDER, ZNOTEDATA,"
            " ZMODIFICATIONDATE1, ZISPASSWORDPROTECTED, ZMARKEDFORDELETION)"
            " values (?, ?, ?, ?, ?, ?, ?, ?)",
            (pk, f"ID-{pk}", title, folder, pk, modified, locked, deleted),
        )
        con.commit()
        con.close()
        return f"ID-{pk}"
