import pytest
from delivery.telegram_bot import format_report

def test_format_report_gap():
    report = {
        "signal_type": "gap",
        "domain": "Test Domain",
        "confidence_score": 90,
        "issue_identified": "Test issue"
    }
    msg = format_report(report)
    assert "🚨 NEW UNDERSERVED GAP IDENTIFIED 🔥" in msg
    assert "Test Domain" in msg
    assert "Test issue" in msg

def test_format_report_trend():
    report = {
        "signal_type": "trend",
        "domain": "Test Domain",
        "confidence_score": 75,
        "issue_identified": "Test trend"
    }
    msg = format_report(report)
    assert "📈 NEW EMERGING TREND IDENTIFIED ✅" in msg
