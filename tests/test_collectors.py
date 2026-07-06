import pytest
from collectors.base import RawItem

def test_raw_item_hash():
    item1 = RawItem(source="A", title="B", content="C", url="D")
    item2 = RawItem(source="A", title="B", content="C", url="D")
    assert item1.item_hash == item2.item_hash
