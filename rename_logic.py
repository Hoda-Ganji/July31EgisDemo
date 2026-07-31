"""Scan and rename Revit family (.rfa) files by normalizing name separators."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def scan_families(folder: Path) -> list[Path]:
    """List .rfa files in a folder (non-recursive)."""
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f"Folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {folder}")
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".rfa")


def normalize_name(stem: str) -> str:
    """Replace spaces/dashes/hyphens with underscores; collapse repeats."""
    name = re.sub(r"[\s\-–—]+", "_", stem)
    name = re.sub(r"_+", "_", name)
    return name.strip("_")


def build_rename_plan(files: list[Path]) -> list[dict[str, Any]]:
    """
    Build a rename plan for each file.

    Each row: old_path, old_name, new_name, new_path, needs_rename, conflict, conflict_reason
    """
    plan: list[dict[str, Any]] = []
    target_counts: dict[str, int] = {}

    for path in files:
        new_stem = normalize_name(path.stem)
        new_name = f"{new_stem}{path.suffix}" if new_stem else path.name
        target_counts[new_name.lower()] = target_counts.get(new_name.lower(), 0) + 1

    claimed_targets: set[str] = set()

    for path in files:
        old_name = path.name
        new_stem = normalize_name(path.stem)
        new_name = f"{new_stem}{path.suffix}" if new_stem else old_name
        new_path = path.with_name(new_name)
        needs_rename = new_name != old_name

        conflict = False
        conflict_reason = ""

        if not new_stem:
            conflict = True
            conflict_reason = "Normalized name is empty"
        elif target_counts[new_name.lower()] > 1:
            conflict = True
            conflict_reason = f"Multiple files would become '{new_name}'"
        elif needs_rename and new_path.exists() and new_path.resolve() != path.resolve():
            conflict = True
            conflict_reason = f"Target already exists: '{new_name}'"
        elif needs_rename and new_name.lower() in claimed_targets:
            conflict = True
            conflict_reason = f"Duplicate target in plan: '{new_name}'"

        if needs_rename and not conflict:
            claimed_targets.add(new_name.lower())

        plan.append(
            {
                "old_path": path,
                "old_name": old_name,
                "new_name": new_name,
                "new_path": new_path,
                "needs_rename": needs_rename,
                "conflict": conflict,
                "conflict_reason": conflict_reason,
            }
        )

    return plan


def apply_renames(plan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply non-conflicting renames. Returns result rows with status/message."""
    results: list[dict[str, Any]] = []

    for row in plan:
        old_name = row["old_name"]
        new_name = row["new_name"]

        if not row["needs_rename"]:
            results.append(
                {
                    "old_name": old_name,
                    "new_name": new_name,
                    "status": "skipped",
                    "message": "Already normalized",
                }
            )
            continue

        if row["conflict"]:
            results.append(
                {
                    "old_name": old_name,
                    "new_name": new_name,
                    "status": "skipped",
                    "message": row["conflict_reason"] or "Conflict",
                }
            )
            continue

        try:
            old_path: Path = row["old_path"]
            new_path: Path = row["new_path"]
            if not old_path.exists():
                results.append(
                    {
                        "old_name": old_name,
                        "new_name": new_name,
                        "status": "error",
                        "message": "Source file no longer exists",
                    }
                )
                continue
            if new_path.exists() and new_path.resolve() != old_path.resolve():
                results.append(
                    {
                        "old_name": old_name,
                        "new_name": new_name,
                        "status": "skipped",
                        "message": f"Target already exists: '{new_name}'",
                    }
                )
                continue

            old_path.rename(new_path)
            results.append(
                {
                    "old_name": old_name,
                    "new_name": new_name,
                    "status": "renamed",
                    "message": "OK",
                }
            )
        except OSError as exc:
            results.append(
                {
                    "old_name": old_name,
                    "new_name": new_name,
                    "status": "error",
                    "message": str(exc),
                }
            )

    return results
