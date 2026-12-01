import gzip

from helpers import note_blob, pb_len


def test_extracts_text(plugin_module):
    assert plugin_module.note_text(note_blob("Groceries\nmilk, eggs")) == "Groceries\nmilk, eggs"


def test_strips_attachment_placeholders(plugin_module):
    assert plugin_module.note_text(note_blob("before￼after")) == "beforeafter"


def test_keeps_unicode(plugin_module):
    assert plugin_module.note_text(note_blob("Käse 🧀")) == "Käse 🧀"


def test_skips_fixed_width_fields(plugin_module):
    note = b"\x09" + b"\0" * 8 + b"\x15" + b"\0" * 4 + pb_len(2, b"hi")
    blob = gzip.compress(pb_len(2, pb_len(3, note)))
    assert plugin_module.note_text(blob) == "hi"


def test_bad_input_gives_empty_text(plugin_module):
    f = plugin_module.note_text
    assert f(None) == ""
    assert f(b"") == ""
    assert f(b"not gzip") == ""
    assert f(gzip.compress(b"\x12\x05ab")) == ""  # length beyond end
    assert f(gzip.compress(b"\x12")) == ""  # truncated varint
    assert f(gzip.compress(pb_len(1, b"x"))) == ""  # no document field
    assert f(gzip.compress(b"\x0b")) == ""  # unsupported wire type
