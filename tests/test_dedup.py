import pytest
from processing.dedup import dedup_and_filter
from collectors.base import RawItem

def test_dedup_empty():
    assert dedup_and_filter([]) == []

def test_dedup_heuristic_filter():
    # Should filter out empty content
    item = RawItem(source="Test", title="", content="", url="")
    assert dedup_and_filter([item]) == []
