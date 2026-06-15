"""Tests for the notebook validation helper."""
from __future__ import annotations

from pathlib import Path

import pytest

from scripts.validate_notebook import (
    check_cell_ids,
    check_code_cell_comments,
    check_markdown_cell_headers,
    check_unbalanced_symbols,
)


@pytest.fixture
def notebook_path() -> Path:
    repo_root = Path(__file__).resolve().parents[1]
    return repo_root / "notebooks" / "skfolio_masterclass_01_foundations_etf_data_by_thecharttruth.ipynb"


def test_notebook_exists(notebook_path: Path) -> None:
    assert notebook_path.exists(), "Notebook file should exist"


def test_notebook_cells_have_ids(notebook_path: Path) -> None:
    import json

    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert check_cell_ids(notebook) == []


def test_notebook_code_cells_have_headers(notebook_path: Path) -> None:
    import json

    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert check_code_cell_comments(notebook) == []


def test_notebook_symbols_are_balanced(notebook_path: Path) -> None:
    import json

    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert check_unbalanced_symbols(notebook) == []


def test_notebook_markdown_headers_are_consistent(notebook_path: Path) -> None:
    import json

    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert check_markdown_cell_headers(notebook) == []
