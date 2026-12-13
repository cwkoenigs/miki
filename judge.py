#!/usr/bin/env python3
"""miki's judge: read lines of a repo that name a thing, and say how sure it is that each line shows
the repo using the thing and not only naming it.

    python judge.py JUDGE < asked.json

JUDGE is the folder of a trained judge: the model and its tokenizer as transformers saves them,
judge.json (`python`, the Python that has torch and transformers; `cut`, the score from which a thing
counts as used; `lines` and `max_length`, as it was trained; `aliases`, other spellings of a name)
and names.json (the names it was trained on). The training is in wiki-challenge/train/judge.py,
whose `bundle` stage writes those two files.

It reads {"lines": {name: [line, ...]}} and prints {"scores": {name: [0 to 1 for each line]}} as its
last line. miki runs it from `miki index` and `miki install`; miki itself needs neither package.
"""

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    bundle = Path(argv[0])
    asked = json.load(sys.stdin)["lines"]
    items = [(name, line) for name, lines in asked.items() for line in lines]
    scores: dict[str, list[float]] = {name: [] for name in asked}
    if items:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        settings = json.loads((bundle / "judge.json").read_text(encoding="utf-8"))
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        tokenizer = AutoTokenizer.from_pretrained(bundle)
        model = AutoModelForSequenceClassification.from_pretrained(bundle).to(device)
        model.eval()
        with torch.no_grad():
            for start in range(0, len(items), 64):
                batch = items[start : start + 64]
                read = tokenizer([name for name, _ in batch], [line for _, line in batch], truncation=True,
                                 max_length=settings.get("max_length", 160), padding=True, return_tensors="pt").to(device)  # fmt: skip
                for (name, _), sure in zip(batch, torch.softmax(model(**read).logits, -1)[:, 1].tolist()):
                    scores[name].append(round(sure, 4))
    print(json.dumps({"scores": scores}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
