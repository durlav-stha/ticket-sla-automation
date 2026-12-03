import csv
import json
from datetime import datetime
from pathlib import Path


def log_event(message, log_path="output/automation.log"):
    """Append a timestamped event message to the automation log file."""
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as log_file:
        log_file.write(f"{timestamp} | {message}\n")


def load_settings(settings_path, log_path="output/automation.log"):
    """Load JSON configuration settings safely."""
    try:
        with open(settings_path, "r", encoding="utf-8") as settings_file:
            settings = json.load(settings_file)
    except (FileNotFoundError, json.JSONDecodeError, OSError) as err:
        log_event(f"Failed to load settings from {settings_path}: {err}", log_path)
        print(f"Error loading settings: {err}")
        return None

    required_keys = ["service_desk", "sla_limit_minutes", "quick_limit", "standard_limit"]
    for key in required_keys:
        if key not in settings:
            log_event(f"Missing setting key: {key}", log_path)
            print(f"Error: missing setting key {key}")
            return None
    return settings


def validate_ticket_id(ticket_id):
    """Check that ticket_id is present and non-blank."""
    if ticket_id is None or ticket_id.strip() == "":
        return None, "Missing ticket_id"
    return ticket_id.strip(), None


def validate_minutes(minutes_text):
    """Validate minutes_spent text and return an integer or an error reason."""
    if minutes_text is None or minutes_text.strip() == "":
        return None, "Missing minutes_spent"

    try:
        minutes = int(minutes_text.strip())
    except ValueError:
        return None, "Invalid minutes_spent"

    if minutes <= 0:
        return None, "Minutes must be positive"

    return minutes, None


def classify_duration(minutes, quick_limit, standard_limit):
    """Classify ticket resolution time into QUICK, STANDARD, or EXTENDED."""
    if minutes <= quick_limit:
        return "QUICK"
    elif minutes <= standard_limit:
        return "STANDARD"
    else:
        return "EXTENDED"


def is_sla_breach(minutes, sla_limit_minutes):
    """Return True if minutes exceed the SLA limit."""
    return minutes > sla_limit_minutes


def has_required_columns(fieldnames):
    """Check that all expected ticket CSV columns are present."""
    if fieldnames is None:
        return False
    required = ["ticket_id", "department", "minutes_spent", "priority", "status"]
    for col in required:
        if col not in fieldnames:
            return False
    return True


def run_pipeline(
    csv_path="data/tickets.csv",
    settings_path="config/settings.json",
    output_dir="output",
):
    """Validate ticket CSV rows, compute SLA and department totals, and write outputs."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    log_path = out_path / "automation.log"

    log_event("Processing started", log_path)

    settings = load_settings(settings_path, log_path)
    if settings is None:
        log_event("Processing stopped due to settings error", log_path)
        return None

    sla_limit = settings["sla_limit_minutes"]
    quick_limit = settings["quick_limit"]
    standard_limit = settings["standard_limit"]

    total_rows_read = 0
    accepted_resolved = 0
    excluded_open = 0
    total_minutes = 0
    sla_breaches = 0

    category_counts = {
        "QUICK": 0,
        "STANDARD": 0,
        "EXTENDED": 0,
    }
    department_stats = {}
    department_totals = {}
    rejected_rows = []

    try:
        with open(csv_path, "r", encoding="utf-8", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            if not has_required_columns(reader.fieldnames):
                log_event(f"Invalid CSV headers in {csv_path}: {reader.fieldnames}", log_path)
                print(f"Error: missing required columns in {csv_path}")
                return None

            for row in reader:
                total_rows_read = total_rows_read + 1
                raw_id = row.get("ticket_id", "")
                raw_dept = row.get("department", "")
                raw_minutes = row.get("minutes_spent", "")
                raw_status = row.get("status", "")

                if raw_dept is None or raw_dept.strip() == "":
                    department = "Unknown"
                else:
                    department = raw_dept.strip()

                ticket_id, id_error = validate_ticket_id(raw_id)
                if id_error is not None:
                    rejected_rows.append(
                        {"ticket_id": "", "department": department, "reason": id_error}
                    )
                    log_event(f"Rejected row {total_rows_read}: {id_error}", log_path)
                    continue

                minutes, min_error = validate_minutes(raw_minutes)
                if min_error is not None:
                    rejected_rows.append(
                        {"ticket_id": ticket_id, "department": department, "reason": min_error}
                    )
                    log_event(f"Rejected {ticket_id}: {min_error}", log_path)
                    continue

                if raw_status is None:
                    status_clean = ""
                    status_label = ""
                else:
                    status_clean = raw_status.strip().lower()
                    status_label = raw_status.strip()

                if status_clean != "resolved":
                    excluded_open = excluded_open + 1
                    log_event(
                        f"Excluded {ticket_id}: status is {status_label}",
                        log_path,
                    )
                    continue

                accepted_resolved = accepted_resolved + 1
                total_minutes = total_minutes + minutes
                category = classify_duration(minutes, quick_limit, standard_limit)
                category_counts[category] = category_counts[category] + 1

                breach = is_sla_breach(minutes, sla_limit)
                if breach:
                    sla_breaches = sla_breaches + 1

                if department not in department_stats:
                    department_stats[department] = {
                        "ticket_count": 0,
                        "total_minutes": 0,
                        "sla_breaches": 0,
                    }
                    department_totals[department] = 0

                department_stats[department]["ticket_count"] = (
                    department_stats[department]["ticket_count"] + 1
                )
                department_stats[department]["total_minutes"] = (
                    department_stats[department]["total_minutes"] + minutes
                )
                if breach:
                    department_stats[department]["sla_breaches"] = (
                        department_stats[department]["sla_breaches"] + 1
                    )
                department_totals[department] = department_totals[department] + minutes

                log_event(
                    f"Accepted {ticket_id}: {department}, {minutes} mins, {category}, SLA breach={breach}",
                    log_path,
                )
    except (FileNotFoundError, OSError) as err:
        log_event(f"Failed to read CSV file {csv_path}: {err}", log_path)
        print(f"Error reading CSV file: {err}")
        return None

    rejected_file = out_path / "rejected_tickets.csv"
    with open(rejected_file, "w", encoding="utf-8", newline="") as out_rejected:
        writer = csv.DictWriter(out_rejected, fieldnames=["ticket_id", "department", "reason"])
        writer.writeheader()
        for item in rejected_rows:
            writer.writerow(item)

    dept_file = out_path / "department_totals.csv"
    with open(dept_file, "w", encoding="utf-8", newline="") as out_dept:
        writer = csv.DictWriter(
            out_dept,
            fieldnames=["department", "ticket_count", "total_minutes", "sla_breaches"],
        )
        writer.writeheader()
        for dept_name in sorted(department_stats.keys()):
            stats = department_stats[dept_name]
            writer.writerow(
                {
                    "department": dept_name,
                    "ticket_count": stats["ticket_count"],
                    "total_minutes": stats["total_minutes"],
                    "sla_breaches": stats["sla_breaches"],
                }
            )

    summary = {
        "service_desk": settings["service_desk"],
        "sla_limit_minutes": sla_limit,
        "total_rows_read": total_rows_read,
        "accepted_resolved": accepted_resolved,
        "excluded_open": excluded_open,
        "rejected_count": len(rejected_rows),
        "total_minutes": total_minutes,
        "sla_breaches": sla_breaches,
        "category_counts": category_counts,
        "department_totals": department_totals,
    }

    summary_file = out_path / "weekly_summary.json"
    with open(summary_file, "w", encoding="utf-8") as out_summary:
        json.dump(summary, out_summary, indent=2)

    log_event("Processing finished", log_path)
    print(f"Completed: {summary}")
    return summary


def main():
    run_pipeline()


if __name__ == "__main__":
    main()
