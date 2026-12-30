from collections import Counter
import json
from config import DATASETS, OUTPUT_DIR
import pandas as pd
from parser import parse_asqp_file


def analyze_split(records):
  if not records:
    return None

  word_counts = [r["word_count"] for r in records]
  sentiments = Counter()
  categories = Counter()
  null_aspects = 0
  total_quads = 0

  for r in records:
    for q in r["quads"]:
      aspect_term, aspect_category, sentiment, opinion_term = q
      total_quads += 1
      sentiments[sentiment.lower()] += 1
      categories[aspect_category.lower()] += 1
      if str(aspect_term).upper() == "NULL":
        null_aspects += 1

  return {
      "num_sentences": len(records),
      "total_quads": total_quads,
      "avg_quads_per_sentence": round(total_quads / len(records), 2),
      "word_length": {
          "min": min(word_counts),
          "max": max(word_counts),
          "avg": round(sum(word_counts) / len(word_counts), 2),
      },
      "sentiment_distribution": {
          "positive": sentiments.get("positive", 0),
          "neutral": sentiments.get("neutral", 0),
          "negative": sentiments.get("negative", 0),
      },
      "null_aspect_count": null_aspects,
      "null_aspect_ratio_pct": (
          round((null_aspects / total_quads) * 100, 2) if total_quads else 0
      ),
      "top_categories": dict(categories.most_common(10)),
      "sample_rows": records[:3],
  }


def main():
  OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
  summary = {}
  table_rows = []

  for dataset_name, splits in DATASETS.items():
    summary[dataset_name] = {}
    for split_name, file_path in splits.items():
      records = parse_asqp_file(file_path)
      stats = analyze_split(records)
      if stats is None:
        print(f"[SKIP] File belum ada: {file_path}")
        continue

      summary[dataset_name][split_name] = stats
      table_rows.append({
          "dataset": dataset_name,
          "split": split_name,
          "sentences": stats["num_sentences"],
          "total_quads": stats["total_quads"],
          "avg_words": stats["word_length"]["avg"],
          "min_words": stats["word_length"]["min"],
          "max_words": stats["word_length"]["max"],
          "pos": stats["sentiment_distribution"]["positive"],
          "neu": stats["sentiment_distribution"]["neutral"],
          "neg": stats["sentiment_distribution"]["negative"],
          "null_aspect_pct": stats["null_aspect_ratio_pct"],
      })

  json_path = OUTPUT_DIR / "eda_summary.json"
  with open(json_path, "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

  csv_path = OUTPUT_DIR / "eda_tables.csv"
  df = pd.DataFrame(table_rows)
  df.to_csv(csv_path, index=False)

  print("=== RINGKASAN EDA ===")
  print(df.to_string(index=False))
  print(f"\nTersimpan di:\n- {json_path}\n- {csv_path}")


if __name__ == "__main__":
  main()