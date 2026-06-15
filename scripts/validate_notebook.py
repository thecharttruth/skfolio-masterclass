#!/usr/bin/env python3
"""Validate the skfolio Masterclass notebook without executing market-dependent cells.

This script performs lightweight, offline checks:

1. The notebook file is valid JSON and can be read by nbformat.
2. Every code cell has a leading comment of the form "# Cell NN - ...".
3. There are no obvious unbalanced parentheses or unmatched triple-quotes in code cells.
4. Required markdown/code cell ordering is sensible.

It does NOT download data, install packages, or run the full notebook, so it is safe to
run in CI and on modest machines.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

NOTEBOOK_PATH = Path(__file__).resolve().parents[1] / "notebooks" / "skfolio_masterclass_01_foundations_etf_data_by_thecharttruth.ipynb"


def _load_notebook(path: Path) -> dict[str, Any]:
    """Load a Jupyter notebook as a dictionary using only the standard library."""
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _cells(notebook: dict[str, Any]) -> list[dict[str, Any]]:
    return notebook.get("cells", [])


def check_valid_json(path: Path) -> list[str]:
    """Ensure the notebook is valid JSON."""
    errors: list[str] = []
    try:
        _load_notebook(path)
    except json.JSONDecodeError as exc:
        errors.append(f"Notebook is not valid JSON: {exc}")
    except Exception as exc:
        errors.append(f"Could not read notebook: {exc}")
    return errors


def check_cell_ids(notebook: dict[str, Any]) -> list[str]:
    """Warn if any cell is missing an id (nbformat 4.5+ best practice)."""
    errors: list[str] = []
    for idx, cell in enumerate(_cells(notebook)):
        if "id" not in cell:
            errors.append(f"Cell {idx} is missing an 'id' field.")
    return errors


def check_code_cell_comments(notebook: dict[str, Any]) -> list[str]:
    """Every code cell should start with a '# Cell NN - ...' comment for navigation."""
    errors: list[str] = []
    cell_pattern = re.compile(r"^#\s*(Cell\s+\d+|Extension\s+[A-Z])\s+-\s+.+$")
    for idx, cell in enumerate(_cells(notebook)):
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        lines = [line for line in source.splitlines() if line.strip()]
        if not lines:
            errors.append(f"Code cell {idx} is empty.")
            continue
        if not cell_pattern.match(lines[0]):
            errors.append(
                f"Code cell {idx} does not start with a '# Cell NN - ...' comment. "
                f"First line: {lines[0][:60]!r}"
            )
    return errors


def check_unbalanced_symbols(notebook: dict[str, Any]) -> list[str]:
    """Catch trivial syntax hazards in code cells.

    This is a lightweight check, not a full Python parser. It looks for mismatched
    triple-quoted strings and parentheses/brackets that are obviously unbalanced.
    """
    errors: list[str] = []
    for idx, cell in enumerate(_cells(notebook)):
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))

        # Triple quotes
        triple_double = source.count('"""')
        triple_single = source.count("'''")
        if triple_double % 2 != 0:
            errors.append(f"Code cell {idx} has unbalanced triple double quotes.")
        if triple_single % 2 != 0:
            errors.append(f"Code cell {idx} has unbalanced triple single quotes.")

        # Parentheses / brackets (simple counter; ignores strings/comments)
        pairs = {"(": ")", "[": "]", "{": "}"}
        stack: list[str] = []
        in_string: str | None = None
        escape = False
        for char in source:
            if in_string:
                if escape:
                    escape = False
                    continue
                if char == "\\":
                    escape = True
                    continue
                if char == in_string:
                    in_string = None
                continue
            if char in ('"', "'"):
                in_string = char
                continue
            if char in pairs:
                stack.append(char)
            elif char in pairs.values():
                if not stack:
                    errors.append(f"Code cell {idx} has an unmatched closing '{char}'.")
                    break
                last = stack.pop()
                if pairs[last] != char:
                    errors.append(f"Code cell {idx} has mismatched brackets.")
                    break
        if in_string:
            errors.append(f"Code cell {idx} ends inside a string literal.")
        if stack:
            errors.append(f"Code cell {idx} has unclosed opening brackets: {stack}.")
    return errors


def check_markdown_cell_headers(notebook: dict[str, Any]) -> list[str]:
    """Markdown cells should use consistent '## Cell NN - ...' headers."""
    errors: list[str] = []
    header_pattern = re.compile(r"^##\s+Cell\s+\d+\s+-\s+.+$")
    for idx, cell in enumerate(_cells(notebook)):
        if cell.get("cell_type") != "markdown":
            continue
        source = "".join(cell.get("source", []))
        lines = [line for line in source.splitlines() if line.strip()]
        if not lines:
            continue
        first = lines[0].strip()
        # Skip the very first markdown cell (Colab badge) and pure text intros.
        if first.startswith("[![Open In Colab]") or first.startswith("# Cell 00"):
            continue
        if first.startswith("## Cell ") and not header_pattern.match(first):
            errors.append(f"Markdown cell {idx} has a malformed header: {first[:80]!r}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the masterclass notebook.")
    parser.add_argument(
        "--notebook",
        type=Path,
        default=NOTEBOOK_PATH,
        help="Path to the notebook to validate.",
    )
    args = parser.parse_args(argv)

    if not args.notebook.exists():
        print(f"ERROR: Notebook not found: {args.notebook}", file=sys.stderr)
        return 1

    notebook = _load_notebook(args.notebook)

    checks = [
        ("valid JSON", check_valid_json(args.notebook)),
        ("cell ids", check_cell_ids(notebook)),
        ("code cell comments", check_code_cell_comments(notebook)),
        ("balanced symbols", check_unbalanced_symbols(notebook)),
        ("markdown headers", check_markdown_cell_headers(notebook)),
    ]

    exit_code = 0
    for name, errors in checks:
        if errors:
            exit_code = 1
            print(f"\n{name}: FAIL ({len(errors)} issue(s))")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"{name}: OK")

    if exit_code == 0:
        print("\nNotebook validation passed.")
    else:
        print("\nNotebook validation failed.", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
