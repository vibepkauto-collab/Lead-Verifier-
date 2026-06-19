#!/usr/bin/env python3
"""
CLI entry point for the Lead Address Verification System.

Usage:
    python run_cli.py --input leads.csv --output ./results --no-dedup
"""

from __future__ import annotations
import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.csv_handler import load_leads_from_csv
from src.deduplicator import deduplicate_leads
from src.log_config import setup_logging
from src.output_handler import save_outputs
from src.processor import process_leads_async


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lead Address Verification System — CLI",
    )
    parser.add_argument("--input", "-i", required=True, help="Path to input CSV file")
    parser.add_argument(
        "--output", "-o", default="./output", help="Output directory (default: ./output)"
    )
    parser.add_argument(
        "--no-dedup", action="store_true", help="Disable deduplication"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser.parse_args()


def _progress(processed: int, total: int, name: str):
    pct = int(processed / total * 100) if total else 0
    bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
    print(f"\r[{bar}] {pct:3d}% ({processed}/{total}) {name[:40]:<40}", end="", flush=True)


async def main_async(args: argparse.Namespace):
    setup_logging("lead_verifier_cli.log", level=getattr(logging, args.log_level))
    logger = logging.getLogger(__name__)

    csv_path = Path(args.input)
    if not csv_path.exists():
        print(f"ERROR: File not found: {csv_path}")
        sys.exit(1)

    print(f"\n📂 Loading {csv_path.name}...")
    leads, warnings = load_leads_from_csv(csv_path)
    for w in warnings:
        print(f"  ⚠️  {w}")
    print(f"  → {len(leads)} leads loaded.")

    if not args.no_dedup:
        leads, removed = deduplicate_leads(leads)
        print(f"  → {removed} duplicates removed. {len(leads)} unique leads remaining.")

    print(f"\n🔍 Starting geocoding ({len(leads)} leads)...")
    start = time.monotonic()

    enriched, stats = await process_leads_async(leads, _progress)

    elapsed = time.monotonic() - start
    print(f"\n\n✅ Done in {elapsed:.1f}s")
    print(f"   Verified:          {stats.verified}")
    print(f"   Partially verified:{stats.partially_verified}")
    print(f"   Invalid:           {stats.invalid}")
    print(f"   Not found:         {stats.not_found}")
    print(f"   Errors:            {stats.errors}")
    print(f"   Success rate:      {stats.success_rate}%")

    output_dir = Path(args.output)
    paths = save_outputs(enriched, output_dir)
    print(f"\n📁 Outputs saved to {output_dir}/")
    print(f"   All:      {paths['all'].name}")
    print(f"   Verified: {paths['verified'].name}")
    print(f"   Invalid:  {paths['invalid'].name}")


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(main_async(args))
