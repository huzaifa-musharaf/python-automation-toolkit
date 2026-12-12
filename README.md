# Python Automation Toolkit

Practical Python automation scripts for everyday business data chores:
cleaning CSVs, turning API responses into spreadsheets, tidying folders and
building Excel summary reports. Each script is a small, dependency-light
command-line tool with no hardcoded paths — pass files and options as
arguments.

## Requirements

- Python 3.10+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Script catalogue

| Script | What it does |
| --- | --- |
| `scripts/csv_cleaner.py` | Trims whitespace, normalises headers to snake_case, drops empty rows and removes duplicates from a CSV. |
| `scripts/csv_merge.py` | Merges several CSV files with the same headers into one, with an optional `source_file` column recording where each row came from. |
| `scripts/json_to_csv.py` | Converts a JSON file holding a list of objects into a CSV, flattening nested objects into dot-separated columns. |
| `scripts/csv_to_json.py` | Converts a CSV file into a JSON list of objects, with an optional `--numbers` flag to write numeric-looking values as numbers and `--key` to wrap the list under one key. |
| `scripts/api_to_csv.py` | Fetches JSON from a REST API, flattens nested objects and writes a CSV. Handles list responses and object responses with a data key. |
| `scripts/file_organizer.py` | Sorts a folder's files into subfolders by extension (`pdf/`, `jpg/`, …), with a `--dry-run` preview mode and collision-safe renaming. |
| `scripts/excel_report.py` | Builds an `.xlsx` report from a CSV: the raw data plus a Summary sheet with count, total, average, min and max per category. |
| `scripts/duplicate_finder.py` | Finds files with identical contents in a folder (size first, then SHA-256 hash) and can delete the extra copies, keeping one of each. |
| `scripts/log_analyzer.py` | Summarises a plain-text log file: counts entries per level (ERROR, WARNING, INFO, DEBUG) and lists the most frequent messages, with an optional level filter. |
| `scripts/bulk_rename.py` | Renames many files in a folder at once (find/replace, prefix, suffix, running numbers), with a `--dry-run` preview and collision-safe skipping. |
| `scripts/csv_column_stats.py` | Prints quick summary stats for each column of a CSV: count, min, max and mean for numeric columns, and a non-empty count for text columns, with an optional `--output` summary CSV. |
| `scripts/csv_split.py` | Splits a large CSV into smaller files of N rows each, repeating the header row in every part so each part is a valid CSV on its own. |
| `scripts/find_large_files.py` | Lists the largest files in a folder (including subfolders), with a `--top` limit, a `--min-size` filter and an `--extensions` filter, so you can see what is using disk space. |
| `scripts/csv_dedupe.py` | Removes duplicate rows from a CSV, either whole-row duplicates or duplicates on one column (`--column email`), keeping the first or last copy and with an optional case-insensitive match. |
| `scripts/text_stats.py` | Summarises a plain-text file: line, word and character counts, blank lines, average words per line and the most common words, with a `--min-length` filter and an optional `--output` file. |

## Quick examples

Clean the sample messy CSV (dedupe, trim, normalise headers):

```bash
python scripts/csv_cleaner.py samples/messy_customers.csv -o cleaned.csv
```

Download users from a public test API into a CSV:

```bash
python scripts/api_to_csv.py https://jsonplaceholder.typicode.com/users -o users.csv
```

Combine monthly CSV files with the same headers into one, keeping track of each row's source file:

```bash
python scripts/csv_merge.py sales_jan.csv sales_feb.csv -o sales_h1.csv --add-source
```

Turn a JSON export into a spreadsheet, including one wrapped in a `data` key:

```bash
python scripts/json_to_csv.py products.json -o products.csv
python scripts/json_to_csv.py response.json -o rows.csv --key data
```

Turn a spreadsheet back into JSON, with numbers as numbers and the list wrapped under a `data` key:

```bash
python scripts/csv_to_json.py products.csv -o products.json --numbers
python scripts/csv_to_json.py sales.csv --numbers --key data -o sales.json
```

Preview how a folder would be organised, then do it for real:

```bash
python scripts/file_organizer.py ~/Downloads --dry-run
python scripts/file_organizer.py ~/Downloads
```

Summarise spending per city from the cleaned sample into an Excel report:

```bash
python scripts/excel_report.py cleaned.csv --category city --value amount_spent -o report.xlsx
```

Find duplicate files in a folder (same size, then same SHA-256 hash), and delete the extra copies after confirming:

```bash
python scripts/duplicate_finder.py ~/Downloads --min-size 1024
python scripts/duplicate_finder.py ~/Downloads --delete
```

Summarise a log file — how many entries per level, and the errors that show up most:

```bash
python scripts/log_analyzer.py app.log
python scripts/log_analyzer.py app.log --level ERROR --top 10 -o summary.txt
```

Rename a batch of photos — preview first, then do it for real:

```bash
python scripts/bulk_rename.py ~/Photos --find IMG_ --replace photo_ --dry-run
python scripts/bulk_rename.py ~/Photos --find IMG_ --replace photo_
python scripts/bulk_rename.py ~/Scans --prefix holiday- --number 1
```

Get a quick feel for a CSV — which columns are numbers, and their range and average:

```bash
python scripts/csv_column_stats.py sales.csv
python scripts/csv_column_stats.py sales.csv --columns amount,quantity -o stats.csv
```

Split a large CSV into smaller files of 500 rows each (header repeated in every part):

```bash
python scripts/csv_split.py big_export.csv --rows-per-file 500
python scripts/csv_split.py big_export.csv --rows-per-file 500 --output-prefix chunk --start-at 10
```

Find what is using the disk space in a folder — the 10 largest files, or only files over 10 MB:

```bash
python scripts/find_large_files.py ~/Downloads
python scripts/find_large_files.py ~/Downloads --top 20 --min-size 10MB --extensions .mp4,.zip
```

Remove duplicate rows from a CSV — one copy of each email, keeping the last (corrected) row, or just preview how many would go:

```bash
python scripts/csv_dedupe.py signups.csv -o unique.csv --column email --keep last
python scripts/csv_dedupe.py signups.csv --column email --dry-run
```

Get a quick summary of a text file — counts plus the words that show up most, skipping short words:

```bash
python scripts/text_stats.py notes.txt
python scripts/text_stats.py report.txt --top 20 --min-length 4 -o summary.txt
```

Every script supports `--help` for full options.

## Tests

```bash
pip install pytest
pytest
```

The tests cover the CSV cleaning logic (`clean_rows`, `normalise_header`)
in `tests/test_csv_cleaner.py`, the CSV merging logic (`merge_tables`)
in `tests/test_csv_merge.py` — including the `source_file` column and the
error on mismatched headers — the JSON conversion logic
(`flatten_record`, `records_to_table`, `load_records`) in
`tests/test_json_to_csv.py` — including nested objects, the `--key`
wrapper, and the errors on bad input — and the CSV conversion logic
(`convert_value`, `rows_to_records`, `load_rows`) in
`tests/test_csv_to_json.py` — including numbers written as numbers,
leading-zero codes left as strings, the `--key` wrapper, printing to
stdout, and the errors on a missing file and a header-only file — and the file organising logic
(`organise`, `target_folder_name`, `unique_destination`) in
`tests/test_file_organizer.py` — including the `--dry-run` preview, hidden
files being left alone, and name collisions being renamed instead of
overwritten — and the duplicate finding logic (`find_duplicates`,
`hash_file`, `group_by_size`, `delete_duplicates`) in
`tests/test_duplicate_finder.py` — including same-size files with different
content not being flagged, hidden files being skipped, and deleting keeping
the first copy — and the log analysing logic (`parse_line`,
`analyse_lines`, `top_messages`, `format_summary`) in
`tests/test_log_analyzer.py` — including level detection, the level
filter, repeated-message counting, and writing the summary to a file —
and the bulk renaming logic (`build_new_name`, `plan_renames`,
`apply_renames`) in `tests/test_bulk_rename.py` — including find/replace
and numbering, unchanged files and existing targets being skipped, and
the `--dry-run` preview changing nothing — and the column stats logic
(`parse_number`, `column_stats`, `format_summary`) in
`tests/test_csv_column_stats.py` — including numeric min/max/mean,
empty cells being ignored, mixed columns reported as text, and the
`--columns` filter and `--output` CSV through `main` — and the CSV
splitting logic (`split_rows`, `part_filename`, `write_part`) in
`tests/test_csv_split.py` — including uneven splits, the header being
repeated in every part, the `--output-prefix` and `--start-at`
options, and the errors on a missing file, a zero row count and a
file without a header — and the large-file finding logic
(`parse_size`, `format_size`, `largest_files`, `format_report`) in
`tests/test_find_large_files.py` — including size suffixes, the
`--top` limit, the `--min-size` and `--extensions` filters, and
subfolders being scanned — and the CSV deduping logic (`row_key`,
`dedupe_rows`, `read_csv`) in `tests/test_csv_dedupe.py` — including
whole-row and single-column dedupe, keeping the first or last copy,
case-insensitive matching, and the `--dry-run` preview and unknown-column
error through `main` — and the text stats logic (`count_words`,
`analyse_text`, `top_words`, `format_summary`) in
`tests/test_text_stats.py` — including blank-line counting, most-common
words with ties broken alphabetically, the `--min-length` filter, and
the `--output` file and missing-file error through `main`.

## License

MIT — see [LICENSE](LICENSE).
