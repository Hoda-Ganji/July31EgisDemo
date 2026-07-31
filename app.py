"""Streamlit prototype: rename Revit family (.rfa) files with Claude review."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from claude_client import summarize_rename_plan
from rename_logic import apply_renames, build_rename_plan, scan_families

load_dotenv()


def _resolve_api_key(ui_key: str) -> str:
    if ui_key and ui_key.strip():
        return ui_key.strip()
    try:
        secret = st.secrets.get("ANTHROPIC_API_KEY", "")
        if secret:
            return str(secret).strip()
    except Exception:
        pass
    return os.getenv("ANTHROPIC_API_KEY", "").strip()


def _plan_table_rows(plan: list[dict]) -> list[dict]:
    rows = []
    for row in plan:
        status = "unchanged"
        if row["conflict"]:
            status = "conflict"
        elif row["needs_rename"]:
            status = "will rename"
        rows.append(
            {
                "Current name": row["old_name"],
                "New name": row["new_name"],
                "Status": status,
                "Notes": row.get("conflict_reason") or "",
            }
        )
    return rows


st.set_page_config(page_title="Revit Family Rename", layout="wide")
st.title("Revit Family Rename")
st.write(
    "Enter a folder path containing Revit family files (`.rfa`). "
    "Spaces, dashes, and hyphens in file names are replaced with underscores. "
    "Files are renamed in place after you confirm."
)

folder_path = st.text_input(
    "Folder path",
    placeholder=r"C:\Path\To\RevitFamilies",
    help="Absolute path to the folder that stores .rfa files (top-level only).",
)

with st.expander("Claude API settings", expanded=False):
    api_key_input = st.text_input(
        "Anthropic API key (optional if set in .env or secrets)",
        type="password",
        help="Uses ANTHROPIC_API_KEY from the environment or Streamlit secrets when left blank.",
    )

col_scan, col_claude, col_apply = st.columns(3)
scan_clicked = col_scan.button("Scan", type="primary", use_container_width=True)
claude_clicked = col_claude.button("Ask Claude", use_container_width=True)
apply_clicked = col_apply.button("Apply renames", use_container_width=True)

if "plan" not in st.session_state:
    st.session_state.plan = None
if "claude_summary" not in st.session_state:
    st.session_state.claude_summary = None
if "apply_results" not in st.session_state:
    st.session_state.apply_results = None

if scan_clicked:
    st.session_state.claude_summary = None
    st.session_state.apply_results = None
    if not folder_path or not folder_path.strip():
        st.error("Please enter a folder path.")
        st.session_state.plan = None
    else:
        try:
            files = scan_families(Path(folder_path.strip()))
            plan = build_rename_plan(files)
            st.session_state.plan = plan
            if not files:
                st.warning("No `.rfa` files found in that folder.")
            else:
                st.success(f"Found {len(files)} `.rfa` file(s). Review the plan below.")
        except (FileNotFoundError, NotADirectoryError, OSError) as exc:
            st.session_state.plan = None
            st.error(str(exc))

plan = st.session_state.plan

if plan is not None:
    st.subheader("Rename plan")
    st.dataframe(_plan_table_rows(plan), use_container_width=True, hide_index=True)

    rename_count = sum(1 for r in plan if r["needs_rename"] and not r["conflict"])
    conflict_count = sum(1 for r in plan if r["conflict"])
    st.caption(
        f"{rename_count} file(s) ready to rename · {conflict_count} conflict(s) will be skipped"
    )

if claude_clicked:
    if plan is None:
        st.warning("Scan a folder first so Claude has a rename plan to review.")
    else:
        api_key = _resolve_api_key(api_key_input)
        if not api_key:
            st.warning(
                "No Anthropic API key found. Set ANTHROPIC_API_KEY in `.env`, "
                "Streamlit secrets, or the field above. You can still apply renames without Claude."
            )
        else:
            with st.spinner("Asking Claude to review the plan..."):
                try:
                    summary = summarize_rename_plan(plan, api_key=api_key)
                    st.session_state.claude_summary = summary
                except Exception as exc:
                    st.session_state.claude_summary = None
                    st.warning(
                        f"Claude review failed ({exc}). You can still apply renames without it."
                    )

if st.session_state.claude_summary:
    st.subheader("Claude summary")
    st.info(st.session_state.claude_summary)

if apply_clicked:
    if plan is None:
        st.warning("Scan a folder first to build a rename plan.")
    else:
        results = apply_renames(plan)
        st.session_state.apply_results = results
        # Refresh plan from disk after apply
        if folder_path and folder_path.strip():
            try:
                files = scan_families(Path(folder_path.strip()))
                st.session_state.plan = build_rename_plan(files)
            except (FileNotFoundError, NotADirectoryError, OSError):
                pass

if st.session_state.apply_results is not None:
    st.subheader("Apply results")
    result_rows = [
        {
            "Current name": r["old_name"],
            "New name": r["new_name"],
            "Status": r["status"],
            "Message": r["message"],
        }
        for r in st.session_state.apply_results
    ]
    st.dataframe(result_rows, use_container_width=True, hide_index=True)
    renamed = sum(1 for r in st.session_state.apply_results if r["status"] == "renamed")
    errors = sum(1 for r in st.session_state.apply_results if r["status"] == "error")
    if errors:
        st.error(f"Finished with {renamed} renamed and {errors} error(s).")
    else:
        st.success(f"Finished: {renamed} file(s) renamed in the original folder.")
