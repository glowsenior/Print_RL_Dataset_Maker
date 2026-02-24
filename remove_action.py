"""
Remove entries from result_with_answers.jsonl where the answer field is empty ("").
Writes filtered output to result_with_answers_cleaned.jsonl
"""
import json
import os
from pathlib import Path

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "result_with_answers.jsonl")
OUTPUT_FILE = os.path.join(BASE_DIR, "result_with_answers_cleaned.jsonl")


def main():
    if not os.path.isfile(INPUT_FILE):
        print(f"Input file not found: {INPUT_FILE}")
        return

    removed_count = 0
    kept_count = 0

    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
             open(OUTPUT_FILE, "w", encoding="utf-8") as fout:
            
            for line_num, line in enumerate(fin, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    record = json.loads(line)
                    
                    # Check if answer field is empty
                    answer = record.get("answer", "")
                    if answer == "":
                        removed_count += 1
                        if (removed_count + kept_count) % 1000 == 0:
                            print(f"Processed {removed_count + kept_count} records... "
                                  f"({kept_count} kept, {removed_count} removed)")
                    else:
                        # Write non-empty answers to output file
                        fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                        kept_count += 1
                
                except json.JSONDecodeError as e:
                    print(f"Warning: Failed to parse line {line_num}: {e}")
                    removed_count += 1
        
        print(f"\n=== Processing Complete ===")
        print(f"Total records kept:   {kept_count}")
        print(f"Total records removed: {removed_count}")
        print(f"Output file: {OUTPUT_FILE}")
        
    except Exception as e:
        print(f"Error processing file: {e}")
        raise


if __name__ == "__main__":
    main()
