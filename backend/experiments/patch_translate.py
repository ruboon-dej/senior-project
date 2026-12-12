import re
import shutil
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "routers/translate.py"

with open(PATH, encoding="utf-8") as f:
    src = f.read()

if "normalize_pronouns" in src:
    print("already patched")
    sys.exit(0)

lines = src.split("\n")

import_idx = max(
    (i for i, l in enumerate(lines) if re.match(r"^(from|import)\s", l)),
    default=-1,
)
unk_idx = next(
    (i for i, l in enumerate(lines) if "find_unknown_words(payload.text)" in l or "thai_to_tsl_glosses(payload.text)" in l),
    None,
)
miss_idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*missing_message\s*=", l)), None)

problems = []
if import_idx < 0:
    problems.append("no import lines found")
if unk_idx is None:
    problems.append("no find_unknown_words(payload.text) or thai_to_tsl_glosses(payload.text) found")
if miss_idx is None:
    problems.append("no 'missing_message =' line found")
if "messages" not in src:
    problems.append("no 'messages' variable found")
if unk_idx is not None and miss_idx is not None and miss_idx < unk_idx:
    problems.append("missing_message appears before the translate calls")
if problems:
    print("not patched:")
    for p in problems:
        print(" -", p)
    sys.exit(1)

unk_indent = re.match(r"^(\s*)", lines[unk_idx]).group(1)
miss_indent = re.match(r"^(\s*)", lines[miss_idx]).group(1)

block_miss = [
    f"{miss_indent}no_data = unsupported_pronouns(payload.text, TOKENIZER_ENGINE)",
    f"{miss_indent}if no_data:",
    f"{miss_indent}    messages.append(",
    f'{miss_indent}        "ไม่มีข้อมูลสรรพนาม: " + ", ".join(no_data) + " (ผลแปลอาจไม่ถูกต้อง)"',
    f"{miss_indent}    )",
]

for i in range(unk_idx, miss_idx):
    lines[i] = lines[i].replace("find_unknown_words(payload.text)", "find_unknown_words(text)")
    lines[i] = lines[i].replace("thai_to_tsl_glosses(payload.text)", "thai_to_tsl_glosses(text)")

lines[miss_idx:miss_idx] = block_miss
lines[unk_idx:unk_idx] = [f"{unk_indent}text = normalize_pronouns(payload.text, TOKENIZER_ENGINE)"]
lines[import_idx + 1:import_idx + 1] = [
    "from pronouns import normalize_pronouns, unsupported_pronouns",
    "from thai2thsl import TOKENIZER_ENGINE",
]

shutil.copyfile(PATH, PATH + ".bak")
with open(PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("patched, backup at", PATH + ".bak")
