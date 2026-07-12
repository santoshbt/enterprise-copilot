"""
load_enron.py
-------------
Parses the raw Enron email corpus into clean records ready for
chunking + embedding. Expects the extracted maildir folder to
already be on disk (download separately -- it's several GB).

Run with:  python data_pipeline/load_enron.py --input /path/to/maildir
"""

import argparse
import email
import json
import os
from pathlib import Path

OUTPUT_PATH = "data_pipeline/enron_clean.jsonl"


def parse_email_file(path: Path) -> dict | None:
    try:
        with open(path, "r", encoding="latin-1") as f:
            msg = email.message_from_file(f)
    except Exception:
        return None

    body = msg.get_payload()
    if not isinstance(body, str) or not body.strip():
        return None

    return {
        "subject": msg.get("Subject", ""),
        "sender": msg.get("From", ""),
        "recipients": msg.get("To", ""),
        "date": msg.get("Date", ""),
        "folder_path": str(path),
        "body": body.strip(),
        "document_type": "enron_email",
        "department": "unknown",   # TODO: infer from folder structure
        "sensitivity": "internal",
    }


def main(input_dir: str, limit: int | None):
    seen_content = set()
    records = []

    for root, _, files in os.walk(input_dir):
        for fname in files:
            path = Path(root) / fname
            record = parse_email_file(path)
            if not record:
                continue

            # simple de-duplication on body text
            fingerprint = hash(record["body"][:200])
            if fingerprint in seen_content:
                continue
            seen_content.add(fingerprint)

            record["content"] = f"{record['subject']}\n\n{record['body']}"
            records.append(record)

            if limit and len(records) >= limit:
                break
        if limit and len(records) >= limit:
            break

    with open(OUTPUT_PATH, "w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    print(f"Wrote {len(records)} cleaned emails to {OUTPUT_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to extracted Enron maildir folder")
    parser.add_argument("--limit", type=int, default=2000, help="Cap the number of emails for a manageable demo")
    args = parser.parse_args()
    main(args.input, args.limit)
