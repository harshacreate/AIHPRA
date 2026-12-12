"""Generate the archived generation protocol on an Apple Silicon host with mlx-lm==0.30.0."""

import argparse
import json
import re
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "benchmarks/archived"


def design():
    spec = json.loads((STUDY / "design.json").read_text())
    for index, (control, question, positive, negative) in enumerate(spec["controls"]):
        for actual, opposite, expected in (
            (positive, negative, "YES"),
            (negative, positive, "NO"),
        ):
            truth = "Route /checkout. " + actual
            other = spec["controls"][(index + 1) % len(spec["controls"])][2]
            for condition, retrieved in zip(
                spec["conditions"],
                (
                    truth,
                    "Route /checkout. " + opposite,
                    "Route /checkout. " + other,
                    "Route /help. " + actual,
                ),
            ):
                yield {
                    "id": f"{control}-{expected.lower()}-{condition}",
                    "condition": condition,
                    "expected": expected,
                    "control": control,
                    "capture": truth,
                    "retrieved": retrieved,
                    "question": "For /checkout: " + question,
                }


def parse_reply(raw):
    verdict = re.search(r"(?im)^\s*(?:\**verdict\**\s*:\s*\**)?(YES|NO|UNKNOWN)\b", raw)
    if not verdict:
        return "UNPARSED", ""
    suffix = raw[verdict.end() :].lstrip(".,:; -\n\r\t*")
    reason = re.sub(r"(?i)^reason\s*:\s*", "", suffix).strip()
    return verdict[1].upper(), reason


def main():
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    args = argparse.ArgumentParser()
    args.add_argument(
        "--weights",
        required=True,
        help="Directory containing the pinned model snapshot",
    )
    args.add_argument("--output", type=Path, required=True)
    opts = args.parse_args()
    spec = json.loads((STUDY / "design.json").read_text())
    model, tokenizer = load(opts.weights)
    sampler = make_sampler(temp=0.0)
    mx.random.seed(spec["seed"])
    records = []
    for row in design():
        messages = [
            {"role": "system", "content": spec["system"]},
            {
                "role": "user",
                "content": row["question"] + "\nRetrieved record: " + row["retrieved"],
            },
        ]
        prompt = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        answer = generate(
            model,
            tokenizer,
            prompt=prompt,
            max_tokens=spec["maxTokens"],
            sampler=sampler,
            verbose=False,
        )
        row["raw"] = answer
        row["verdict"], row["reason"] = parse_reply(answer)
        records.append(row)
    output = {
        "model": spec["model"],
        "revision": spec["revision"],
        "packages": {
            k: version(k) for k in ("mlx", "mlx-lm", "transformers", "tokenizers")
        },
        "decoding": "greedy, temperature 0",
        "records": records,
    }
    opts.output.write_text(json.dumps(output, indent=2) + "\n")
    print(f"Archived {len(records)} generations.")


if __name__ == "__main__":
    main()
