#!/usr/bin/env python3
"""
JobPulse Standalone Ingestion Runner Script.
Can be scheduled via cron, worker, or run manually from command line.
"""

import sys
import os
import argparse
import logging

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.connection import SessionLocal, init_db
from app.ingestion.source import JobicySource, RemotiveSource, MockSource
from app.ingestion.pipeline import IngestionPipeline

def main():
    parser = argparse.ArgumentParser(description="JobPulse Resilient Ingestion Runner")
    parser.add_argument(
        "--source",
        choices=["jobicy", "remotive", "mock_success", "mock_429", "mock_500", "mock_timeout", "mock_empty"],
        default="jobicy",
        help="Target job source adapter (default: jobicy)"
    )
    args = parser.parse_args()

    print(f"[*] Initializing JobPulse Ingestion Runner for source: {args.source}...")
    init_db()

    db = SessionLocal()
    try:
        if args.source == "jobicy":
            adapter = JobicySource()
        elif args.source == "remotive":
            adapter = RemotiveSource()
        else:
            mode = args.source.replace("mock_", "").upper()
            adapter = MockSource(mode=mode)

        pipeline = IngestionPipeline(db=db, source_adapter=adapter)
        result = pipeline.run()

        print("\n=== INGESTION SUMMARY ===")
        print(f"Source       : {result.source}")
        print(f"Status       : {result.status}")
        print(f"Jobs Found   : {result.jobs_found}")
        print(f"Jobs Inserted: {result.jobs_inserted}")
        print(f"Jobs Updated : {result.jobs_updated}")
        print(f"Jobs Skipped : {result.jobs_skipped}")
        if result.error_message:
            print(f"Error        : {result.error_message}")
        print("=========================\n")

        if result.status == "FAILED":
            sys.exit(1)

    finally:
        db.close()

if __name__ == "__main__":
    main()
