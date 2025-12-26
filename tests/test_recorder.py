import asyncio
import json
from src.interaction_recorder import InteractionRecorder


async def test_load_recording_example():
    data = InteractionRecorder.load_recording("examples/example_recordings.json")
    assert data["recording_id"] == "checkout_flow"


def test_recording_schema_keys():
    data = InteractionRecorder.load_recording("examples/example_recordings.json")
    assert "actions" in data
    assert isinstance(data["actions"], list)
