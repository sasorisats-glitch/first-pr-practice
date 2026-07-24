# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

This repository is a minimal sandbox for practicing the GitHub pull request workflow. It is intentionally small: a single calculator module and its tests. Do not add build tooling, packaging, CI, or dependencies unless the user explicitly asks for them — growing this repo's scope defeats its purpose.

## Commands

```bash
pytest                          # run the full test suite
pytest tests/test_calculator.py::test_divide_by_zero  # run a single test
```

There is no lint, build, or packaging configuration (no `pyproject.toml`, `setup.py`, or requirements file) — just `pytest`.

## Architecture

- `calculator.py` — the entire implementation: `add`, `subtract`, `multiply`, `divide`, each a standalone function operating on two numeric args. `divide` raises `ValueError` on division by zero; the other three have no special-casing.
- `tests/test_calculator.py` — one test function per behavior (including the zero-division case), imported directly from `calculator` at the repo root.

There is no package structure, no classes, and no cross-module dependencies — every function is independent, so changes to one operation never ripple into another.
