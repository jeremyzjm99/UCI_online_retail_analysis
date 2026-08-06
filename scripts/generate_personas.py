"""Generate a persona and a draft retention email per RFM segment via the Claude API.

This is a script, not a notebook cell, because it costs money and returns a
different answer on every run. It runs once, deliberately, and writes its output
to a file; notebooks/08_personas.ipynb only reads that file, so re-running the
notebook costs nothing and always shows the same personas.

Requires ANTHROPIC_API_KEY in a .env file at the project root (see .env.example).
That file is git-ignored and is never read or printed by this script beyond
handing it to the API client.

Run from the project root:
    python scripts/generate_personas.py
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-opus-5"

# Recency/frequency wording per segment, so the model is told what each name
# means rather than guessing from the name alone (D-014).
SEGMENT_NOTES = {
    "Champions": "Most recent purchase and highest order count of any group.",
    "Loyal": "Buys regularly; not as recent or frequent as Champions.",
    "At Risk": "Used to order 5-9 times; has gone quiet for months.",
    "Cannot Lose": "Ordered 9+ times historically; silent for over a year.",
    "Hibernating": "One or two orders, then stopped a year or more ago.",
    "Lost": "A single order, over 18 months ago.",
    "New": "One order, but recent - too early to call a habit.",
    "Cooling": "One order a few months ago; the window to convert them is closing.",
}

PROMPT_TEMPLATE = """You are writing for a UK-based online gift wholesaler with two years \
of transaction history (2009-2011). Most orders are dozens of units at a time, \
consistent with small shops restocking rather than individual consumers - do not \
invent a fictional named individual, an age, a household, or any demographic \
detail the data does not contain. Describe buying *behaviour* only.

Segment: {segment}
What defines it: {notes}
Customers: {customers}
Share of total revenue: {revenue_pct}%
Median days since last order: {recency}
Median number of orders: {frequency}
Median lifetime spend: £{monetary}

Write:
- persona_summary: 2-3 sentences on this segment's buying behaviour and what it implies about their relationship with the business. No invented names or demographics.
- recommended_action: one concrete sentence on what the business should do about this segment.
- email_subject: a short, plain subject line. No hype, no exclamation marks, no "exclusive" or "don't miss out".
- email_body: 3-5 sentences of plain, direct email copy addressed to a shop owner who buys from this wholesaler. Reference their buying pattern honestly - do not thank a lapsed customer for their "continued loyalty". No superlatives, no fake urgency."""

# Constraining the shape at the API level rather than asking for JSON in the prompt.
# An earlier run returned the four fields as four separate JSON objects, which parses
# as invalid; a schema makes that shape impossible rather than unlikely.
PERSONA_SCHEMA = {
    "type": "object",
    "properties": {
        "persona_summary": {"type": "string"},
        "recommended_action": {"type": "string"},
        "email_subject": {"type": "string"},
        "email_body": {"type": "string"},
    },
    "required": ["persona_summary", "recommended_action", "email_subject", "email_body"],
    "additionalProperties": False,
}


def build_prompt(segment, stats):
    return PROMPT_TEMPLATE.format(
        segment=segment,
        notes=SEGMENT_NOTES[segment],
        customers=int(stats["customers"]),
        revenue_pct=stats["revenue_pct"],
        recency=int(stats["median_recency"]),
        frequency=int(stats["median_frequency"]),
        monetary=int(stats["median_monetary"]),
    )


def subject_schema(segments):
    return {
        "type": "object",
        "properties": {s: {"type": "string"} for s in segments},
        "required": list(segments),
        "additionalProperties": False,
    }


DEDUPE_PROMPT = """These subject lines were written independently for different customer \
segments of the same wholesaler, and several came out identical or near-identical. \
Rewrite them so each one is distinct.

{listing}

Keep the plain, unhyped tone — no exclamation marks, no "exclusive", no fake urgency. \
Each subject line should fit its segment's situation, described in brackets above.

Return JSON only: an object mapping each segment name to its new subject line. No other text."""


def dedupe_subjects(client, results, notes):
    """Rewrite subject lines that collide across segments.

    Each segment is generated in its own request, so the model cannot see what it
    wrote for the others. Identical subject lines are the predictable result, not
    a failure - this pass is where they get resolved.
    """
    subjects = {seg: r.get("email_subject", "") for seg, r in results.items()}
    seen = {}
    for segment, subject in subjects.items():
        seen.setdefault(subject.strip().lower(), []).append(segment)
    clashing = [segs for segs in seen.values() if len(segs) > 1]

    if not clashing:
        print("subject lines: all distinct, no rewrite needed")
        return results

    affected = sorted({s for group in clashing for s in group})
    print(f"subject lines: {len(clashing)} collision(s) across {affected} - rewriting")

    listing = "\n".join(
        f'- {segment} [{notes[segment]}]: "{subjects[segment]}"' for segment in affected
    )
    response = client.messages.create(
        model=MODEL,
        max_tokens=800,
        output_config={"format": {"type": "json_schema", "schema": subject_schema(affected)}},
        messages=[{"role": "user", "content": DEDUPE_PROMPT.format(listing=listing)}],
    )
    text = next(b.text for b in response.content if b.type == "text")
    rewritten = json.loads(text)

    for segment, subject in rewritten.items():
        if segment in results:
            print(f"  {segment}: {subjects[segment]!r} -> {subject!r}")
            results[segment]["email_subject"] = subject
    return results


def main():
    load_dotenv(ROOT / ".env")
    client = Anthropic()

    seg = pd.read_parquet(ROOT / "data" / "processed" / "rfm_segments.parquet")
    summary = (seg.groupby("segment")
                  .agg(customers=("monetary", "size"),
                       revenue=("monetary", "sum"),
                       median_recency=("recency", "median"),
                       median_frequency=("frequency", "median"),
                       median_monetary=("monetary", "median")))
    summary["revenue_pct"] = (summary["revenue"] / seg["monetary"].sum() * 100).round(1)
    summary = summary.sort_values("revenue", ascending=False)

    results = {}
    for segment, stats in summary.iterrows():
        print(f"generating: {segment} ...")
        prompt = build_prompt(segment, stats)
        response = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            output_config={"format": {"type": "json_schema", "schema": PERSONA_SCHEMA}},
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "max_tokens":
            raise RuntimeError(f"{segment}: response truncated, raise max_tokens")
        text = next(b.text for b in response.content if b.type == "text")
        results[segment] = json.loads(text)
        print(f"  done ({response.usage.input_tokens} in / {response.usage.output_tokens} out tokens)")

    print()
    results = dedupe_subjects(client, results, SEGMENT_NOTES)

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
        "segments": results,
    }
    out_path = ROOT / "data" / "processed" / "segment_personas.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()