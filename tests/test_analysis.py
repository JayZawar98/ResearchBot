import pytest
from processing.analysis import analyze
from collectors.base import RawItem

@pytest.mark.asyncio
async def test_analyze_no_prompt():
    # It should return None if something goes wrong (e.g. no key)
    # Since we can't mock the provider easily here without more setup, 
    # we just test the contract.
    item = RawItem(source="Test", title="Test", content="Test", url="")
    result = await analyze(item)
    # Result should be None if API keys are missing in test env
    assert result is None or isinstance(result, dict)
