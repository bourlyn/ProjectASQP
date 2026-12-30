import ast
from pathlib import Path


def parse_asqp_file(file_path: Path):
  records = []
  if not file_path.exists():
    return records

  with open(file_path, "r", encoding="utf-8") as f:
    for line in f:
      line = line.strip()
      if not line or "####" not in line:
        continue

      sentence, quads_raw = line.split("####", 1)
      sentence = sentence.strip()
      quads = ast.literal_eval(quads_raw.strip())

      records.append({
          "sentence": sentence,
          "word_count": len(sentence.split()),
          "quad_count": len(quads),
          "quads": quads,
      })
  return records