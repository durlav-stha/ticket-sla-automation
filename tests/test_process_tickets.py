from pathlib import Path

from process_tickets import (
    classify_duration,
    is_sla_breach,
    run_pipeline,
    validate_minutes,
    validate_ticket_id,
)


def test_valid_resolved_ticket():
    ticket_id, id_error = validate_ticket_id(" TK101 ")
    minutes, min_error = validate_minutes("25")
    assert ticket_id == "TK101"
    assert id_error is None
    assert minutes == 25
    assert min_error is None


def test_missing_minutes_rejected():
    minutes, error = validate_minutes("")
    assert minutes is None
    assert error == "Missing minutes_spent"

    blank_minutes, blank_error = validate_minutes("   ")
    assert blank_minutes is None
    assert blank_error == "Missing minutes_spent"


def test_text_and_zero_minutes_rejected():
    text_minutes, text_error = validate_minutes("forty")
    assert text_minutes is None
    assert text_error == "Invalid minutes_spent"

    negative_minutes, negative_error = validate_minutes("-15")
    assert negative_minutes is None
    assert negative_error == "Minutes must be positive"

    zero_minutes, zero_error = validate_minutes("0")
    assert zero_minutes is None
    assert zero_error == "Minutes must be positive"


def test_sla_boundary_and_classification():
    assert classify_duration(25, 30, 120) == "QUICK"
    assert classify_duration(30, 30, 120) == "QUICK"
    assert classify_duration(31, 30, 120) == "STANDARD"
    assert classify_duration(120, 30, 120) == "STANDARD"
    assert classify_duration(121, 30, 120) == "EXTENDED"

    assert is_sla_breach(180, 180) is False
    assert is_sla_breach(181, 180) is True


def test_pipeline_keeps_input_unchanged(tmp_path):
    csv_source = Path("data/tickets.csv")
    settings_source = Path("config/settings.json")
    before_bytes = csv_source.read_bytes()

    out_dir = tmp_path / "output"
    summary = run_pipeline(str(csv_source), str(settings_source), str(out_dir))

    after_bytes = csv_source.read_bytes()
    assert before_bytes == after_bytes
    assert summary is not None
    assert summary["accepted_resolved"] == 4
    assert summary["excluded_open"] == 1
    assert summary["rejected_count"] == 5
    assert summary["total_minutes"] == 510
    assert summary["sla_breaches"] == 1
    assert (out_dir / "weekly_summary.json").exists()
    assert (out_dir / "department_totals.csv").exists()
    assert (out_dir / "rejected_tickets.csv").exists()
    assert (out_dir / "automation.log").exists()
