import pytest
from processing.validation import validate_and_route
from config import settings

def test_validation_routing_sent():
    report = {"confidence_score": settings.CONFIDENCE_SEND_THRESHOLD + 1}
    result = validate_and_route(report)
    assert result["status"] == "sent"

def test_validation_routing_pending():
    report = {"confidence_score": settings.CONFIDENCE_REVIEW_THRESHOLD + 1}
    result = validate_and_route(report)
    assert result["status"] == "pending"

def test_validation_routing_discarded():
    report = {"confidence_score": settings.CONFIDENCE_REVIEW_THRESHOLD - 1}
    result = validate_and_route(report)
    assert result["status"] == "discarded"
