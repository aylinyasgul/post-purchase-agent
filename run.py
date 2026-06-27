"""
run.py
------
Entry point for the post-purchase personalization agent.

Usage:
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...   # from https://console.anthropic.com
    python run.py
"""

from agent import run_agent

CUSTOMERS = [
    {
        "segment": "new",
        "name": "Elena",
        "last_purchase": "Bottega Veneta Andiamo Bag",
        "category": "Bags",
        "spend_level": "€3,800",
        "last_purchase_date": "June 22, 2026",
    },
    {
        "segment": "loyal",
        "name": "Marco",
        "last_purchase": "Bottega Veneta Andiamo Bag",
        "category": "Bags",
        "spend_level": "€3,800",
        "last_purchase_date": "June 22, 2026",
    },
    {
        "segment": "VIP",
        "name": "Sofia",
        "last_purchase": "Bottega Veneta Andiamo Bag",
        "category": "Bags",
        "spend_level": "€3,800",
        "last_purchase_date": "June 22, 2026",
    },
]


def main():
    results = [run_agent(c, verbose=True) for c in CUSTOMERS]

    print(f"\n\n{'#'*70}\n# FINAL OUTPUT — THREE SEGMENTS, SAME PRODUCT\n{'#'*70}")
    for trace in results:
        c = trace["customer"]
        print(f"\n\n{'─'*70}\n▶ {c['segment'].upper()} — {c['name']}\n{'─'*70}")
        print(trace["final_email"])


if __name__ == "__main__":
    main()
