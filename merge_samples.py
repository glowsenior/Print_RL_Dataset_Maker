"""
Merge all JSON files in the samples directory into result.jsonl.
- Extract user message content from extra.conversation (role "user") as "problem"
- Set "answer" to empty string
- No duplicate problems (deduplicate by normalized problem text;
  differences only in line breaks, e.g. 1 vs 2 newlines, count as same problem)
"""
import json
import os
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get configuration from environment variables with defaults
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLES_DIR = os.path.join(BASE_DIR, os.getenv("SAMPLES_DIR", "samples"))
OUTPUT_FILE = os.path.join(BASE_DIR, os.getenv("OUTPUT_FILE", "result.jsonl"))


def get_user_content(record):
    """Extract the first user message content from extra.conversation."""
    try:
        conv = record.get("extra", {}).get("conversation", [])
        for msg in conv:
            if msg.get("role") == "user":
                return msg.get("content", "")
    except (AttributeError, TypeError):
        pass
    return None


def normalize_for_dedup(problem):
    """Collapse any run of newline characters to a single \\n for duplicate check."""
    return re.sub(r"[\r\n]+", "\n", problem)


def main():
    seen_problems = set()
    count = 0
    dup_count = 0

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for filename in sorted(os.listdir(SAMPLES_DIR)):
            if not filename.lower().endswith(".json"):
                continue
            path = os.path.join(SAMPLES_DIR, filename)
            if not os.path.isfile(path):
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                print(f"Skip {filename}: {e}")
                continue
            if not isinstance(data, list):
                data = [data] if isinstance(data, dict) else []
            for record in data:
                if not isinstance(record, dict):
                    continue
                problem = get_user_content(record)
                if problem is None or problem.strip() == "":
                    continue
                normalized = normalize_for_dedup(problem)
                if normalized in seen_problems:
                    dup_count += 1
                    continue
                seen_problems.add(normalized)
                line = json.dumps({"problem": problem, "answer": ""}, ensure_ascii=False) + "\n"
                out.write(line)
                count += 1

    print(f"Wrote {count} unique problems to {OUTPUT_FILE} (skipped {dup_count} duplicates).")


if __name__ == "__main__":
    main()
