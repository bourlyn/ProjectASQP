import ast
import json
from collections import Counter
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DATASETS = ["rest15", "rest16"]
SPLITS = ["train", "dev", "test"]


def parse_file(file_path: Path):
    rows = []
    if not file_path.exists():
        return rows

    with open(file_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line or "####" not in line:
                continue
            sentence, quads_raw = line.split("####", 1)
            sentence = sentence.strip()
            quads = ast.literal_eval(quads_raw.strip())
            rows.append({
                "line_no": line_no,
                "sentence": sentence,
                "word_count": len(sentence.split()),
                "char_count": len(sentence),
                "quad_count": len(quads),
                "quads": quads,  # [aspect_term, aspect_category, sentiment, opinion_term]
            })
    return rows


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    category_rows = []
    report_data = {}

    for ds in DATASETS:
        report_data[ds] = {}
        all_categories = Counter()

        for sp in SPLITS:
            path = DATA_DIR / ds / f"{sp}.txt"
            records = parse_file(path)
            if not records:
                print(f"[SKIP] File belum ditemukan: {path}")
                continue

            word_counts = [r["word_count"] for r in records]
            sentiments = Counter()
            cat_counter = Counter()
            null_count = 0
            total_quads = 0

            for r in records:
                for q in r["quads"]:
                    a_term, a_cat, polarity, o_term = q
                    total_quads += 1
                    sentiments[polarity.lower()] += 1
                    cat_counter[a_cat.lower()] += 1
                    all_categories[a_cat.lower()] += 1
                    if str(a_term).upper() == "NULL":
                        null_count += 1

            shortest = min(records, key=lambda x: x["word_count"])
            longest = max(records, key=lambda x: x["word_count"])

            # Simpan ringkasan tabel
            summary_rows.append({
                "dataset": ds,
                "split": sp,
                "sentences": len(records),
                "total_quads": total_quads,
                "avg_quad_per_sent": round(total_quads / len(records), 2),
                "min_words": min(word_counts),
                "avg_words": round(sum(word_counts) / len(word_counts), 2),
                "max_words": max(word_counts),
                "pos": sentiments.get("positive", 0),
                "neu": sentiments.get("neutral", 0),
                "neg": sentiments.get("negative", 0),
                "null_aspect_count": null_count,
                "null_aspect_pct": round((null_count / total_quads) * 100, 2) if total_quads else 0,
            })

            report_data[ds][sp] = {
                "shortest_example": {
                    "words": shortest["word_count"],
                    "quads": shortest["quad_count"],
                    "sentence": shortest["sentence"],
                    "labels": shortest["quads"],
                },
                "longest_example": {
                    "words": longest["word_count"],
                    "quads": longest["quad_count"],
                    "sentence": longest["sentence"],
                    "labels": longest["quads"],
                },
                "categories": dict(cat_counter.most_common()),
            }

            print(f"\n=== {ds.upper()} - {sp.upper()} ===")
            print(f"Kalimat terpendek ({shortest['word_count']} kata, {shortest['quad_count']} quad): {shortest['sentence']}")
            print(f"Kalimat terpanjang ({longest['word_count']} kata, {longest['quad_count']} quad): {longest['sentence']}")

        for cat, cnt in all_categories.most_common():
            category_rows.append({"dataset": ds, "aspect_category": cat, "count": cnt})

    # Export ke CSV & JSON
    df_summary = pd.DataFrame(summary_rows)
    df_cats = pd.DataFrame(category_rows)

    df_summary.to_csv(OUTPUT_DIR / "ringkasan_dataset.csv", index=False)
    df_cats.to_csv(OUTPUT_DIR / "distribusi_kategori_aspek.csv", index=False)
    with open(OUTPUT_DIR / "detail_contoh_dan_kategori.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    print("\n================ TABEL RINGKASAN ================")
    print(df_summary.to_string(index=False))
    print("\n================ DISTRIBUSI KATEGORI ASPEK ================")
    print(df_cats.to_string(index=False))
    print(f"\nSelesai! Cek folder '{OUTPUT_DIR}' untuk file CSV dan JSON laporanmu.")


if __name__ == "__main__":
    main()