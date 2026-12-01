"""Albert plugin: Apple Notes titles and contents in the global search."""

from __future__ import annotations

import gzip
import sqlite3
import threading
import time
import weakref
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

from albert import (
    Action,
    Icon,
    IndexItem,
    IndexQueryHandler,
    PluginInstance,
    StandardItem,
    openUrl,
)

md_iid = "5.0"
md_version = "1.0"
md_name = "Apple Notes"
md_description = "Search Apple Notes titles and contents"
md_license = "MIT"
md_url = "https://github.com/ArloL/albert-apple-notes"
md_readme_url = "https://github.com/ArloL/albert-apple-notes/blob/main/README.md"
md_authors = ["@ArloL"]
md_platforms = ["Darwin"]

# Albert injects debug(), info(), warning() and critical() into this module before running it.

NOTES_DIR = Path.home() / "Library/Group Containers/group.com.apple.notes"
NOTES_DB = NOTES_DIR / "NoteStore.sqlite"
NOTES_APP = Path("/System/Applications/Notes.app")
CORE_DATA_EPOCH = 978307200  # 2001-01-01 in Unix time
POLL_SECONDS = 2.0
ATTACHMENT_CHAR = chr(0xFFFC)  # object replacement char marks inline attachments

QUERY = """
select n.ZIDENTIFIER,
       coalesce(n.ZTITLE1, ''),
       coalesce(f.ZTITLE2, ''),
       coalesce(n.ZMODIFICATIONDATE1, 0),
       coalesce(n.ZISPASSWORDPROTECTED, 0),
       d.ZDATA
from ZICCLOUDSYNCINGOBJECT n
join ZICNOTEDATA d on d.Z_PK = n.ZNOTEDATA
left join ZICCLOUDSYNCINGOBJECT f on f.Z_PK = n.ZFOLDER
where length(d.ZDATA) > 0
  and coalesce(n.ZMARKEDFORDELETION, 0) = 0
  and coalesce(f.ZFOLDERTYPE, 0) != 1
"""


class Note(NamedTuple):
    identifier: str
    title: str
    folder: str
    modified: float
    locked: bool
    body: str

    @property
    def url(self) -> str:
        return "applenotes:note/" + quote(self.identifier)


def _varint(buf: bytes, i: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        if i >= len(buf):
            raise ValueError("truncated varint")
        b = buf[i]
        i += 1
        value |= (b & 0x7F) << shift
        if b < 0x80:
            return value, i
        shift += 7


def _length_delimited(buf: bytes, field: int) -> bytes | None:
    """First length-delimited value of protobuf field number `field`."""
    i = 0
    while i < len(buf):
        key, i = _varint(buf, i)
        number, wire = key >> 3, key & 7
        if wire == 0:
            _, i = _varint(buf, i)
        elif wire == 1:
            i += 8
        elif wire == 2:
            size, i = _varint(buf, i)
            if number == field:
                return buf[i : i + size]
            i += size
        elif wire == 5:
            i += 4
        else:
            raise ValueError(f"unsupported wire type {wire}")
    return None


def note_text(data: bytes | None) -> str:
    """Plain text of a gzipped NoteStoreProto blob (document 2 → note 3 → text 2)."""
    if not data:
        return ""
    try:
        blob = gzip.decompress(data)
        for field in (2, 3, 2):
            blob = _length_delimited(blob, field)
            if blob is None:
                return ""
        return blob.decode("utf-8", "replace").replace(ATTACHMENT_CHAR, "")
    except OSError, EOFError, ValueError:
        return ""


def load_notes(db: Path = NOTES_DB) -> list[Note]:
    con = sqlite3.connect(f"file:{quote(str(db))}?mode=ro", uri=True)
    try:
        rows = con.execute(QUERY).fetchall()
    finally:
        con.close()
    return [
        Note(
            identifier=identifier,
            title=title,
            folder=folder,
            modified=modified + CORE_DATA_EPOCH if modified else 0.0,
            locked=bool(locked),
            body="" if locked else note_text(data),
        )
        for identifier, title, folder, modified, locked, data in rows
    ]


def db_stamp(db: Path = NOTES_DB) -> tuple:
    """Changes whenever Notes writes to its database or WAL."""
    stamp = []
    for suffix in ("", "-wal"):
        try:
            st = Path(str(db) + suffix).stat()
            stamp.append((st.st_mtime_ns, st.st_size))
        except OSError:
            stamp.append(None)
    return tuple(stamp)


def subtext(note: Note) -> str:
    parts = [note.folder] if note.folder else []
    if note.modified:
        parts.append(time.strftime("%Y-%m-%d %H:%M", time.localtime(note.modified)))
    if note.locked:
        parts.append("locked")
    return " · ".join(parts)


def _watch(ref: weakref.ref, stop: threading.Event, db: Path, poll: float):
    last = db_stamp(db)
    while not stop.wait(poll):
        stamp = db_stamp(db)
        if stamp == last:
            continue
        last = stamp
        plugin = ref()
        if plugin is None:
            return
        plugin.updateIndexItems()
        del plugin


class Plugin(PluginInstance, IndexQueryHandler):
    def __init__(self, db: Path = NOTES_DB, poll: float = POLL_SECONDS):
        PluginInstance.__init__(self)
        IndexQueryHandler.__init__(self)
        self.db = db
        self._stop = threading.Event()
        threading.Thread(
            target=_watch,
            args=(weakref.ref(self), self._stop, db, poll),
            daemon=True,
            name="apple-notes-watch",
        ).start()

    def __del__(self):
        self._stop.set()

    def defaultTrigger(self) -> str:
        return "n "

    def synopsis(self, query: str) -> str:
        return "<title or text>"

    def items_for(self, notes: list[Note]) -> list[IndexItem]:
        index = []
        for note in notes:
            item = StandardItem(
                id=note.identifier,
                text=note.title or "(untitled)",
                subtext=subtext(note),
                icon_factory=lambda: Icon.fileType(NOTES_APP),
                actions=[Action("open", "Open in Notes", lambda u=note.url: openUrl(u))],
            )
            index.append(IndexItem(item, note.title))
            if note.body:
                index.append(IndexItem(item, note.body))
        return index

    def updateIndexItems(self):
        try:
            notes = load_notes(self.db)
        except sqlite3.Error as e:
            warning(f"Cannot read {self.db} (grant Albert Full Disk Access): {e}")
            notes = []
        self.setIndexItems(self.items_for(notes))
