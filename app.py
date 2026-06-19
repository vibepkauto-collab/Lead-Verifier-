"""
Lead Address Verification System - Streamlit GUI
Run with: streamlit run app.py
"""

from __future__ import annotations

import asyncio
import io
import logging
import sys
import tempfile
import threading
import time
from pathlib import Path

import pandas as pd
import streamlit as st

# Add project root to path so src imports work
sys.path.insert(0, str(Path(__file__).parent))

from src.csv_handler import load_leads_from_csv
from src.deduplicator import deduplicate_leads
from src.log_config import setup_logging
from src.models import ProcessingStats, VerificationStatus
from src.output_handler import save_outputs
from src.processor import process_leads_async

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Lead Address Verifier",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Logging ────────────────────────────────────────────────────────────────────
setup_logging("lead_verifier.log")
logger = logging.getLogger(__name__)

# ── Session state defaults ──────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "processing": False,
        "stop_requested": False,
        "results": None,        # list[Lead]
        "stats": None,          # ProcessingStats
        "output_paths": None,   # dict[str, Path]
        "progress": 0,
        "total": 0,
        "current_lead": "",
        "log_lines": [],
        "warnings": [],
        "error": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ── Helpers ─────────────────────────────────────────────────────────────────────

def _progress_update(processed: int, total: int, lead_name: str):
    st.session_state.progress = processed
    st.session_state.total = total
    st.session_state.current_lead = lead_name


def _run_pipeline(csv_path: str, output_dir: str, dedup: bool):
    """Full pipeline run — called from a background thread."""
    try:
        # 1. Load
        leads, warnings = load_leads_from_csv(csv_path)
        st.session_state.warnings = warnings
        st.session_state.total = len(leads)
        logger.info("Loaded %d leads.", len(leads))

        # 2. Deduplicate
        if dedup:
            leads, n_removed = deduplicate_leads(leads)
            logger.info("Removed %d duplicates.", n_removed)
        else:
            n_removed = 0

        # 3. Async geocoding
        stop_event = asyncio.Event()
        st.session_state["_stop_event"] = stop_event

        def _check_stop():
            while not stop_event.is_set():
                if st.session_state.stop_requested:
                    stop_event.set()
                time.sleep(0.3)

        stopper = threading.Thread(target=_check_stop, daemon=True)
        stopper.start()

        # Run the async processor in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        enriched, stats = loop.run_until_complete(
            process_leads_async(leads, _progress_update, stop_event)
        )
        loop.close()

        stats.duplicates_removed = n_removed

        # 4. Save outputs
        paths = save_outputs(enriched, output_dir)

        st.session_state.results = enriched
        st.session_state.stats = stats
        st.session_state.output_paths = paths
        st.session_state.error = None
        logger.info("Pipeline complete.")

    except Exception as exc:
        logger.exception("Pipeline error: %s", exc)
        st.session_state.error = str(exc)
    finally:
        st.session_state.processing = False
        st.session_state.stop_requested = False


def _start_processing(uploaded_file, dedup: bool):
    """Save uploaded file to temp dir and launch pipeline thread."""
    st.session_state.processing = True
    st.session_state.stop_requested = False
    st.session_state.results = None
    st.session_state.stats = None
    st.session_state.output_paths = None
    st.session_state.progress = 0
    st.session_state.error = None

    # Write uploaded file to temp location
    tmp_dir = Path(tempfile.mkdtemp())
    csv_path = tmp_dir / "input.csv"
    csv_path.write_bytes(uploaded_file.getvalue())
    output_dir = tmp_dir / "output"
    output_dir.mkdir()

    t = threading.Thread(
        target=_run_pipeline,
        args=(str(csv_path), str(output_dir), dedup),
        daemon=True,
    )
    t.start()


def _read_csv_for_path(path: Path) -> bytes:
    return path.read_bytes()


def _status_color(status: str) -> str:
    colors = {
        "VERIFIED": "green",
        "PARTIALLY VERIFIED": "orange",
        "INVALID": "red",
        "NOT FOUND": "grey",
    }
    return colors.get(status, "black")


# ── Sidebar ─────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Camponotus_flavomarginatus_ant.jpg/320px-Camponotus_flavomarginatus_ant.jpg",
        width=40,
        use_container_width=False,
        output_format="auto",
    )
    st.title("📍 Lead Verifier")
    st.caption("Bulk address verification & postal code enrichment")

    st.divider()
    st.subheader("⚙️ Options")
    enable_dedup = st.checkbox("Remove duplicate leads", value=True)

    st.divider()
    st.subheader("ℹ️ About")
    st.markdown(
        """
        Validates business lead addresses using:
        - **OpenStreetMap Nominatim** (primary)
        - **Photon** (fallback)

        Outputs enriched CSVs with postal codes, lat/lon, and verification status.
        """
    )

# ── Main layout ──────────────────────────────────────────────────────────────────

st.title("📍 Lead Address Verification System")
st.markdown(
    "Upload a CSV of business leads (from Google Maps or similar sources) "
    "to enrich and verify addresses, retrieve postal codes, and clean your data."
)

# ── Upload section ───────────────────────────────────────────────────────────────
upload_col, sample_col = st.columns([3, 1])
with upload_col:
    uploaded = st.file_uploader(
        "Upload Lead CSV",
        type=["csv"],
        help="CSV with columns: Company Name, Street Address, City, State/Province, Country, (optional: Phone, Website)",
    )

with sample_col:
    sample_csv = """Company Name,Street Address,City,State/Province,Country,Phone Number,Website
Acme Corp,123 Main St,Springfield,IL,United States,+1-555-0100,https://acme.com
Maple Leaf Co,456 King St W,Toronto,ON,Canada,+1-416-555-0200,https://mapleleaf.ca
Best Pizza,789 Oak Ave,Chicago,IL,US,,
Top Roofing,321 Elm St,Vancouver,BC,Canada,+1-604-555-0300,
Global Goods,555 Commerce Blvd,Los Angeles,CA,,+1-310-555-0400,https://globalgoods.com
Acme Corp,123 Main St,Springfield,IL,United States,+1-555-0100,https://acme.com
"""
    st.download_button(
        "⬇️ Sample CSV",
        data=sample_csv,
        file_name="sample_leads.csv",
        mime="text/csv",
        help="Download a sample input CSV to test the system",
    )

# ── Control buttons ───────────────────────────────────────────────────────────────
ctrl_col1, ctrl_col2, _ = st.columns([1, 1, 4])
with ctrl_col1:
    start_btn = st.button(
        "▶ Start Processing",
        type="primary",
        disabled=uploaded is None or st.session_state.processing,
    )

with ctrl_col2:
    stop_btn = st.button(
        "⏹ Stop",
        type="secondary",
        disabled=not st.session_state.processing,
    )

if start_btn and uploaded:
    _start_processing(uploaded, enable_dedup)
    st.rerun()

if stop_btn:
    st.session_state.stop_requested = True
    st.warning("Stop requested — finishing current batch...")

# ── Progress section ───────────────────────────────────────────────────────────────
if st.session_state.processing:
    st.divider()
    progress_val = st.session_state.progress
    total_val = st.session_state.total or 1
    pct = progress_val / total_val

    st.subheader("⏳ Processing...")
    prog_bar = st.progress(pct)
    status_text = st.empty()
    status_text.caption(
        f"Processing {progress_val} / {total_val} leads... "
        f"Current: **{st.session_state.current_lead or '—'}**"
    )

    # Auto-refresh every 2 seconds while processing
    time.sleep(2)
    st.rerun()

# ── Error display ────────────────────────────────────────────────────────────────
if st.session_state.error:
    st.error(f"❌ Error: {st.session_state.error}")

# ── Warnings display ──────────────────────────────────────────────────────────────
if st.session_state.warnings and not st.session_state.processing:
    with st.expander("⚠️ Input warnings", expanded=False):
        for w in st.session_state.warnings:
            st.warning(w)

# ── Results section ───────────────────────────────────────────────────────────────
if st.session_state.stats and not st.session_state.processing:
    stats: ProcessingStats = st.session_state.stats
    st.divider()
    st.subheader("✅ Processing Complete")

    # KPI metrics
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Leads", stats.total)
    k2.metric("Verified", stats.verified, delta=None)
    k3.metric("Partially Verified", stats.partially_verified)
    k4.metric("Not Found / Invalid", stats.invalid + stats.not_found)
    k5.metric("Duplicates Removed", stats.duplicates_removed)
    k6.metric("Success Rate", f"{stats.success_rate}%")

    # Status breakdown bar
    if stats.total > 0:
        breakdown_df = pd.DataFrame(
            {
                "Status": ["Verified", "Partially Verified", "Invalid", "Not Found"],
                "Count": [
                    stats.verified,
                    stats.partially_verified,
                    stats.invalid,
                    stats.not_found,
                ],
            }
        )
        st.bar_chart(breakdown_df.set_index("Status"), color="#2ecc71")

    # Download buttons
    st.subheader("📥 Download Results")
    paths = st.session_state.output_paths
    if paths:
        dl1, dl2, dl3 = st.columns(3)
        with dl1:
            data = _read_csv_for_path(paths["all"])
            st.download_button(
                "📋 All Leads (Complete)",
                data=data,
                file_name=paths["all"].name,
                mime="text/csv",
                type="primary",
            )
        with dl2:
            data = _read_csv_for_path(paths["verified"])
            st.download_button(
                "✅ Verified Leads Only",
                data=data,
                file_name=paths["verified"].name,
                mime="text/csv",
            )
        with dl3:
            data = _read_csv_for_path(paths["invalid"])
            st.download_button(
                "❌ Invalid / Not Found",
                data=data,
                file_name=paths["invalid"].name,
                mime="text/csv",
            )

    # Preview table
    st.subheader("🔎 Preview Results")
    if st.session_state.results:
        rows = [lead.to_output_dict() for lead in st.session_state.results]
        df = pd.DataFrame(rows)

        # Status filter
        status_filter = st.multiselect(
            "Filter by status",
            options=[s.value for s in VerificationStatus],
            default=[s.value for s in VerificationStatus],
        )
        filtered = df[df["Verification Status"].isin(status_filter)]

        def _color_status(val):
            colors = {
                "VERIFIED": "background-color: #d4edda; color: #155724",
                "PARTIALLY VERIFIED": "background-color: #fff3cd; color: #856404",
                "INVALID": "background-color: #f8d7da; color: #721c24",
                "NOT FOUND": "background-color: #e2e3e5; color: #383d41",
            }
            return colors.get(val, "")

        styled = filtered.style.applymap(
            _color_status, subset=["Verification Status"]
        )
        st.dataframe(styled, use_container_width=True, height=420)
        st.caption(f"Showing {len(filtered)} of {len(df)} records")
