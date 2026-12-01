import importlib.util
from pathlib import Path

import pytest
from helpers import NotesDB

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def albert():
    import albert as stub

    stub.opened.clear()
    return stub


@pytest.fixture
def logged():
    return []


@pytest.fixture
def plugin_module(albert, logged):
    """Load __init__.py like Albert: by path, outside sys.modules, log functions injected."""
    spec = importlib.util.spec_from_file_location("albert.python.apple_notes", ROOT / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    for level in ("debug", "info", "warning", "critical"):
        setattr(module, level, lambda text, level=level: logged.append((level, text)))
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def notes_db(tmp_path):
    return NotesDB(tmp_path / "NoteStore.sqlite")
