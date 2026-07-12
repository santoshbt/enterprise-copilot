"""
load_banking77.py
------------------
Downloads BANKING77 from Hugging Face and normalizes it into a
routing-evaluation CSV. This does NOT go into PGVector -- it's
used purely to test whether your Supervisor Agent routes correctly
(see the eval report requirement in the handout).

Run with:  python data_pipeline/load_banking77.py
"""

import csv
from datasets import load_dataset

OUTPUT_PATH = "data_pipeline/banking77_routing_eval.csv"

# TODO: refine this mapping so it's genuinely useful for supervisor
# evaluation -- decide which BANKING77 intents map to which of your
# routes (rag_investigation / tool_assisted / guardrailed).
INTENT_TO_DEPARTMENT = {
    # example entries -- fill in based on the 77 label names
    # "card_arrival": "cards",
    # "transfer_not_received_by_recipient": "payments",
}


def main():
    dataset = load_dataset("PolyAI/banking77")

    rows = []
    for split_name in ["train", "test"]:
        for i, record in enumerate(dataset[split_name]):
            rows.append(
                {
                    "query_id": f"{split_name}_{i}",
                    "user_query": record["text"],
                    "intent_label": record["label"],
                    "priority": "medium",  # TODO: derive a real priority
                    "department": INTENT_TO_DEPARTMENT.get(record["label"], "general"),
                    "risk_level": "low",  # TODO: derive a real risk level
                }
            )

    with open(OUTPUT_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
