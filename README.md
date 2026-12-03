# Northgate Campus IT Service Desk: Weekly Support Ticket and SLA Validator

Author: Durlav Bahadur Shrestha  
Module: CYS403 / BCO403 System Automation (Level 4, Ravensbourne University London)  
Repository: https://github.com/durlav-stha/ticket-sla-automation

## Overview
Every Friday, Northgate Campus IT Service Desk exports weekly support ticket data to `data/tickets.csv`. This Python automation script checks each row against rules stored in `config/settings.json`, logs every decision to `output/automation.log`, separates invalid rows into `output/rejected_tickets.csv`, excludes open tickets from resolved totals, classifies resolution duration (`QUICK`, `STANDARD`, `EXTENDED`), flags SLA breaches above 180 minutes, and writes weekly department and summary reports.

The original `data/tickets.csv` file is opened in read-only mode and is never changed.

## Folder Structure
```text
ticket-sla-automation/
  config/
    settings.json
  data/
    tickets.csv
    tickets_corrupted_demo.csv
  diagrams/
    TicketAudit_AsIs.drawio
    TicketAudit_AsIs.png
    TicketAudit_ToBe.drawio
    TicketAudit_ToBe.png
  tests/
    test_process_tickets.py
  output/                  (created automatically at runtime, ignored by Git)
    automation.log
    department_totals.csv
    rejected_tickets.csv
    weekly_summary.json
  .gitignore
  process_tickets.py
  README.md
```

## Setup
1. Confirm Python 3.10 or newer is installed:
   ```bash
   python --version
   ```
2. Open a terminal inside the `ticket-sla-automation` project folder.
3. No third-party Python packages are required to run `process_tickets.py`. Only the Python standard library (`csv`, `json`, `pathlib`, `datetime`) is used. `pytest` is used only for running the automated tests.

## How to Run the Script
Run the weekly ticket validation pipeline against `data/tickets.csv`:
```bash
python process_tickets.py
```

When the run finishes, check the `output/` folder for:
- `output/weekly_summary.json`: Overall counts (`total_rows_read`, `accepted_resolved`, `excluded_open`, `rejected_count`, `total_minutes`, `sla_breaches`), category counts, and department totals.
- `output/department_totals.csv`: Resolved ticket count, total minutes, and SLA breach count per department.
- `output/rejected_tickets.csv`: Invalid ticket rows with rejection reasons for staff follow-up.
- `output/automation.log`: Timestamped audit log of processing start, row decisions, and completion.

### Testing Invalid CSV Headers Safely
To test how the script handles a malformed CSV export (`data/tickets_corrupted_demo.csv`), run:
```bash
python -c "from process_tickets import run_pipeline; run_pipeline('data/tickets_corrupted_demo.csv', 'config/settings.json', 'output')"
```
The script detects the missing required column names, logs the error to `output/automation.log`, prints a clear message, and exits without crashing.

## How to Run Automated Tests
Run the `pytest` suite from the project root:
```bash
python -m pytest -v
```
Expected result: all 5 tests in `tests/test_process_tickets.py` pass (`test_valid_resolved_ticket`, `test_missing_minutes_rejected`, `test_text_and_zero_minutes_rejected`, `test_sla_boundary_and_classification`, `test_pipeline_keeps_input_unchanged`).

## Expected Sample Output (for `data/tickets.csv`)
With the 10 sample rows in `data/tickets.csv`:
- Accepted resolved tickets: 4 (`TK101`, `TK102`, `TK106`, `TK109`)
- Total resolved minutes: 510 (`25 + 95 + 210 + 180`)
- SLA breaches (> 180 minutes): 1 (`TK106` at 210 minutes; `TK109` at 180 minutes is within SLA)
- Excluded open tickets: 1 (`TK107`)
- Rejected invalid tickets: 5 (`TK103` missing minutes, `TK104` non-numeric minutes, `TK105` negative minutes, row 8 missing `ticket_id`, `TK110` zero minutes)
- Department totals: `Admissions` = 25 (1 ticket), `Finance` = 305 (2 tickets, 1 SLA breach), `IT Operations` = 180 (1 ticket)

## Troubleshooting
| Problem | Likely Cause | Fix |
| --- | --- | --- |
| `Error reading CSV file: [Errno 2] No such file or directory` | Script run from outside the project root folder, or `data/tickets.csv` is missing | Change directory to `ticket-sla-automation` and verify `data/tickets.csv` exists |
| `Error loading settings` | `config/settings.json` is missing, unreadable, or contains invalid JSON | Check that `config/settings.json` exists and has valid JSON syntax |
| `Error: missing required columns` | Input CSV headers do not include `ticket_id`, `department`, `minutes_spent`, `priority`, `status` | Re-export the CSV with the expected column headers |
| Zero-minute ticket wrongly accepted | Running an older version before the `fix/zero-minute-validation` branch merge | Ensure `process_tickets.py` checks `minutes <= 0` and run `pytest -v` |
| `No module named pytest` | `pytest` is not installed in the active Python environment | Activate the virtual environment that has `pytest` installed before running `python -m pytest -v` |
