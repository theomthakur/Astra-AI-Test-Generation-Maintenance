"""Auto-generated tests from example recordings."""

from src.test_generator import TestGenerator

generator = TestGenerator()
code = generator.generate_from_recording("examples/example_recordings.json")
with open("examples/generated_test_output.py", "w") as f:
    f.write(code)
print(code)
