from src.test_generator import TestGenerator


def test_generate_from_example():
    gen = TestGenerator()
    code = gen.generate_from_recording("examples/example_recordings.json")
    assert "async def test_checkout_flow" in code
    assert "page.goto" in code
