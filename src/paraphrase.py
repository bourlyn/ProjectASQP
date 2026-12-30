from config import DATASETS, OUTPUT_DIR
from parser import parse_asqp_file
import json

POLARITY_MAP = {
    "positive": "great",
    "neutral": "ok",
    "negative": "bad",
}

def quad_to_paraphrase(quad):
    aspect, category, polarity, opinion = quad
    a = "it" if str(aspect).upper() == "NULL" else aspect
    p = POLARITY_MAP.get(polarity.lower(), "ok")
    return f"{category} is {p} because {a} is {opinion}"

def convert_split(records):
    result = []
    for r in records:
        targets = [quad_to_paraphrase(q) for q in r["quads"]]
        result.append({
            "input": r["sentence"],
            "target": " [SSEP] ".join(targets),
            "quads": r["quads"],
        })
    return result

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for ds_name, splits in DATASETS.items():
        for split_name, path in splits.items():
            records = parse_asqp_file(path)
            if not records:
                continue
            converted = convert_split(records)
            out_file = OUTPUT_DIR / f"{ds_name}_{split_name}_paraphrase.json"
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(converted, f, indent=2, ensure_ascii=False)
            print(f"Tersimpan: {out_file} ({len(converted)} baris)")

if __name__ == "__main__":
    main()