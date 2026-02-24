"""
Read result.jsonl, run each problem's Python program with the given stdin,
and write a JSONL file with problem + captured stdout as the answer.
No LLM: answers are produced by actually executing the code.
"""
import json
import re
import subprocess
import sys
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get configuration from environment variables with defaults
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, os.getenv("INPUT_FILE", "result.jsonl"))
OUTPUT_FILE = os.path.join(BASE_DIR, os.getenv("RESULT_WITH_ANSWERS_FILE", "result_with_answers.jsonl"))
RUN_TIMEOUT = float(os.getenv("RUN_TIMEOUT", "10"))  # seconds per program


def extract_code_and_stdin(problem: str):
    """Extract Python code block and stdin block from problem text. Returns (code, stdin) or (None, None)."""
    # Program is in first ```python ... ``` block
    code_match = re.search(r"```python\s*\n(.*?)```", problem, re.DOTALL)
    if not code_match:
        return None, None
    code = code_match.group(1).strip()

    # Input (stdin) is in the ``` block after "Input (stdin):"
    stdin_label = problem.find("Input (stdin):")
    if stdin_label == -1:
        return code, ""
    # Find the next ``` after that label (opening of input block)
    after_label = problem[stdin_label:]
    block_match = re.search(r"```\s*\n(.*?)```", after_label, re.DOTALL)
    if not block_match:
        return code, ""
    stdin_content = block_match.group(1)
    # Preserve trailing newline behavior: strip only leading/trailing whitespace from block
    if stdin_content and not stdin_content.endswith("\n"):
        stdin_content = stdin_content.rstrip() + "\n"
    return code, stdin_content


def run_python(code: str, stdin_text: str, timeout: float) -> str:
    """Run code with stdin_text as stdin; return captured stdout. On error/timeout, return empty or error message."""
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            input=stdin_text.encode("utf-8"),
            capture_output=True,
            timeout=timeout,
            cwd=os.path.dirname(os.path.abspath(__file__)),
        )
        out = result.stdout.decode("utf-8", errors="replace")
        # Normalize to Unix newlines so output is identical on Windows and Linux
        return out.replace("\r\n", "\n").replace("\r", "\n")
    except subprocess.TimeoutExpired:
        return ""
    except Exception:
        return ""


def process_problem(problem: str, timeout: float) -> tuple[str, str]:
    """
    Process a single problem: extract code/stdin and run it.
    Returns (answer, error_flag) where error_flag is "error" if extraction failed, "" otherwise.
    """
    code, stdin_text = extract_code_and_stdin(problem)
    if code is None:
        return "", "error"
    answer = run_python(code, stdin_text, timeout)
    return answer, ""


def main():
    if not os.path.isfile(INPUT_FILE):
        print(f"Input file not found: {INPUT_FILE}")
        sys.exit(1)

    # Read all problems first
    problems = []
    with open(INPUT_FILE, "r", encoding="utf-8") as fin:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            problem = rec.get("problem", "")
            problems.append(problem)

    total = len(problems)
    if total == 0:
        print("No problems found in input file.")
        return

    # Determine number of workers (use CPU count, but cap at configured limit)
    max_workers_env = os.getenv("MAX_WORKERS")
    if max_workers_env:
        max_workers = min(os.cpu_count() or 4, int(max_workers_env))
    else:
        max_workers = min(os.cpu_count() or 4, 16)
    print(f"Processing {total} problems with {max_workers} parallel workers...")

    # Process problems in parallel while maintaining order
    results = {}
    failed = 0
    completed = 0

    # Create a partial function with timeout pre-filled
    process_func = partial(process_problem, timeout=RUN_TIMEOUT)

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_index = {
            executor.submit(process_func, problem): idx
            for idx, problem in enumerate(problems)
        }

        # Process completed tasks as they finish
        for future in as_completed(future_to_index):
            idx = future_to_index[future]
            try:
                answer, error_flag = future.result()
                if error_flag == "error":
                    failed += 1
                results[idx] = answer
                completed += 1
                # Log progress
                msg = f"{completed}/{total} completed : {failed} errors"
                sys.stdout.write("\r" + msg.ljust(50))
                sys.stdout.flush()
            except Exception:
                results[idx] = ""
                failed += 1
                completed += 1
                msg = f"{completed}/{total} completed : {failed} errors"
                sys.stdout.write("\r" + msg.ljust(50))
                sys.stdout.flush()

    # Write results in original order
    with open(OUTPUT_FILE, "w", encoding="utf-8") as fout:
        for idx, problem in enumerate(problems):
            answer = results.get(idx, "")
            out_rec = {"problem": problem, "answer": answer}
            fout.write(json.dumps(out_rec, ensure_ascii=False) + "\n")

    print(f"\nWrote {total} records to {OUTPUT_FILE} (extract/run failed for {failed}).")


if __name__ == "__main__":
    main()
