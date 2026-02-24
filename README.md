# Print RL Dataset Maker

A tool for creating reinforcement learning training datasets for the "Print" environment. This project processes conversation samples containing Python programming problems and generates a dataset where each problem is paired with its actual execution output.

## Overview

The "Print" environment is a reinforcement learning task where an agent must predict the exact standard output (stdout) of Python programs, including all print statements and debug outputs. This dataset maker processes raw conversation data and generates training examples by:

1. **Extracting problems** from conversation samples (user messages containing Python code)
2. **Executing the code** with provided stdin inputs
3. **Capturing the actual output** as ground-truth answers

## Project Structure

```
Print_RL_Dataset_Maker/
├── merge_samples.py          # Step 1: Merge JSON samples into result.jsonl
├── run_problems.py            # Step 2: Execute problems and capture outputs
├── requirements.txt           # Python dependencies
├── .env                       # Configuration file (create from .env.example)
├── .env.example               # Configuration template
├── samples/                   # Input: JSON conversation files
├── result.jsonl               # Intermediate: Merged problems (no answers)
└── result_with_answers.jsonl  # Output: Final dataset with answers
```

## Features

- **Automatic deduplication**: Removes duplicate problems based on normalized text
- **Parallel processing**: Executes multiple Python programs concurrently for faster processing
- **Configurable**: All paths, timeouts, and worker counts via `.env` file
- **Error handling**: Gracefully handles execution errors and timeouts
- **Progress tracking**: Real-time progress updates during processing

## Installation

1. Clone or download this repository

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file (optional, defaults will be used if not present):
   ```bash
   # Copy the example file
   cp .env.example .env
   ```

## Configuration

Edit `.env` to customize settings:

```env
# merge_samples.py settings
SAMPLES_DIR=samples
OUTPUT_FILE=result.jsonl

# run_problems.py settings
INPUT_FILE=result.jsonl
RESULT_WITH_ANSWERS_FILE=result_with_answers.jsonl
RUN_TIMEOUT=10
MAX_WORKERS=16
```

### Configuration Options

- `SAMPLES_DIR`: Directory containing input JSON conversation files
- `OUTPUT_FILE`: Output file for merged problems (step 1)
- `INPUT_FILE`: Input file for problem execution (step 2)
- `RESULT_WITH_ANSWERS_FILE`: Final output file with answers
- `RUN_TIMEOUT`: Maximum execution time per program (seconds)
- `MAX_WORKERS`: Maximum number of parallel workers (defaults to CPU count if not set)

## Usage

### Step 1: Merge Samples

Extract problems from conversation JSON files in the `samples/` directory:

```bash
python merge_samples.py
```

This script:
- Reads all `.json` files from the `samples/` directory
- Extracts user messages (problems) from `extra.conversation` fields
- Deduplicates problems (normalizes newlines for comparison)
- Writes to `result.jsonl` with empty answer fields

**Output format** (`result.jsonl`):
```jsonl
{"problem": "Predict the exact output...\n```python\ncode...```\nInput (stdin):\n```\ninput...\n```", "answer": ""}
```

### Step 2: Run Problems

Execute the Python programs and capture their outputs:

```bash
python run_problems.py
```

This script:
- Reads problems from `result.jsonl`
- Extracts Python code and stdin from each problem
- Executes each program with the provided stdin
- Captures stdout as the answer
- Writes to `result_with_answers.jsonl` with complete problem-answer pairs

**Output format** (`result_with_answers.jsonl`):
```jsonl
{"problem": "Predict the exact output...\n```python\ncode...```\nInput (stdin):\n```\ninput...\n```", "answer": "__DBG_0__ ...\nactual output\n"}
```

## Input Format

### Sample JSON Files

The `samples/` directory should contain JSON files with conversation data. Each file can contain either:
- A single conversation object
- An array of conversation objects

**Expected structure**:
```json
{
  "extra": {
    "conversation": [
      {
        "role": "user",
        "content": "Predict the exact output...\n```python\ncode...```\nInput (stdin):\n```\ninput...\n```"
      },
      {
        "role": "assistant",
        "content": "..."
      }
    ]
  }
}
```

### Problem Format

Each problem should contain:
1. A Python code block in markdown format: ````python ... `````
2. An "Input (stdin):" section followed by a code block with stdin data

Example:
```
Predict the exact output of the following Python program...

Program:
```python
N = int(input())
print(N * 2)
```

Input (stdin):
```
5
```

## Output Format

The final dataset (`result_with_answers.jsonl`) contains JSONL entries where:
- `problem`: The original problem text (with code and stdin)
- `answer`: The actual stdout output from executing the code

This format is suitable for:
- Training RL agents in the Print environment
- Fine-tuning language models for code execution prediction
- Evaluating model performance on code output prediction tasks

## Performance

- **Parallel execution**: Uses `ProcessPoolExecutor` for concurrent program execution
- **Worker count**: Automatically uses CPU count (capped at `MAX_WORKERS`)
- **Timeout protection**: Each program has a configurable timeout to prevent hangs
- **Progress tracking**: Real-time updates show completion status and error counts

## Error Handling

- **Invalid JSON**: Skipped with error message
- **Missing code blocks**: Answer set to empty string
- **Execution timeout**: Answer set to empty string
- **Execution errors**: Answer set to empty string
- **Duplicate problems**: Automatically skipped during merge

## Notes

- Programs are executed in isolated subprocesses for safety
- Output is normalized to Unix newlines (`\n`) for consistency across platforms
- The deduplication algorithm normalizes newline sequences (treats `\n\n` same as `\n`)
- All file paths are resolved relative to the script directory

