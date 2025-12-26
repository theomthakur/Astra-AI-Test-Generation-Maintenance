# Astra: AI Test Generation & Maintenance

AI-powered system that records real user interactions, generates Playwright/Selenium tests, detects UI drift with computer vision, auto-updates selectors, and explains failures using ML.

## System Architecture

```
                        User Session
                             |
                             v
                   +----------------------+
                   | Interaction Recorder |
                   +----------+-----------+
                              |
                       recordings (*.json)
                              |
                              v
                   +----------------------+
                   |    Test Generator    |
                   +----------+-----------+
                              |
                        tests/*.py
                              |
                              v
                 +------------------------+
                 |  Test Runner (CI/CD)   |
                 +----+-----------+-------+
                      |           |
                screenshots   logs/metrics
                      |           |
          +-----------v---+   +---v----------------+
          | CV Change Det |<->| Selector Updater   |
          +-----------+---+   +--------------------+
                      |
                      v
             +------------------+
             | Failure Analyzer |
             +---------+--------+
                       |
                       v
             +------------------+
             | Flakiness Detect |
             +------------------+
```

## Project Layout

```
sdet-project/
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── interaction_recorder.py
│   ├── test_generator.py
│   ├── ui_change_detector.py
│   ├── selector_updater.py
│   ├── failure_analyzer.py
│   └── flakiness_detector.py
├── tests/
│   ├── __init__.py
│   ├── test_recorder.py
│   ├── test_generator.py
│   ├── test_ui_detector.py
│   └── test_failure_analyzer.py
├── examples/
│   ├── example_recordings.json
│   └── ui_changes.json
├── recordings/
├── screenshots/
├── logs/
├── models/
├── requirements.txt
├── .vscode/tasks.json
└── .github/copilot-instructions.md
```

## Features

- Interaction recording: capture clicks/inputs/navigation with screenshots and metadata
- Test generation: emit Playwright (async) or Selenium tests from recordings
- CV-based UI drift detection: highlight modified regions and produce heatmaps
- Selector self-heal: propose replacements via ML model (stubbed training hook)
- Failure triage: categorize failures (DOM change, timeout, network, assertion)
- Flakiness scoring: rank unstable tests from historical runs

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Optional: browser automation stacks (only if you plan to run Playwright/Selenium)
# pip install playwright==1.40.0 selenium==4.15.2 webdriver-manager==4.0.1
# python -m playwright install
```

## Quick Start

### 1) Record interactions (Playwright)

```python
import asyncio
from src.interaction_recorder import InteractionRecorder

async def main():
    recorder = InteractionRecorder(browser="chromium")
    await recorder.start_recording("https://example.com")
    # interact with the page manually while it is open
    await recorder.stop_recording()
    recorder.save_recording("recordings/checkout_flow.json")

asyncio.run(main())
```

### 2) Generate a test from the recording

```python
from src.test_generator import TestGenerator

gen = TestGenerator(framework="playwright")
code = gen.generate_from_recording("recordings/checkout_flow.json")
gen.save_test("tests/test_checkout_flow.py")
```

### 3) Detect UI changes

```python
from src.ui_change_detector import UIChangeDetector

detector = UIChangeDetector()
result = detector.detect_changes(
    "screenshots/login_page_baseline.png",
    "screenshots/login_page_current.png",
    output_heatmap="screenshots/login_drift_heatmap.png",
)
print(result.to_dict())
```

### 4) Auto-update selectors (stubbed model)

```python
from src.selector_updater import SelectorUpdater

updater = SelectorUpdater(model_path="models/selector_model.pkl")
update = updater.find_updated_selector("#login-btn", "screenshots/login_page_current.png")
print(update)
```

### 5) Analyze failures (stubbed model)

```python
from src.failure_analyzer import FailureAnalyzer

analyzer = FailureAnalyzer(model_path="models/failure_classifier.pkl")
analysis = analyzer.analyze({"error_message": "Element not found"})
print(analysis)
```

## Development

```bash
# Run tests
pytest -q

# Optional ML extras (add scikit-learn / tensorflow when compatible with your Python version)
# python -m pip install scikit-learn tensorflow scikit-image
# python src/failure_analyzer.py --train
# python src/selector_updater.py --train

# Lint/format
flake8 src
black src
```

## Notes

- Selector updater and failure analyzer ship with stubbed training pipelines; provide real training data and validation against a live page.
- Interaction recorder event hooks may need adjustments per target app (additional events, richer metadata).

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd sdet-project

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install

# Install Selenium (optional)
pip install selenium
```

## Quick Start

### 1. Record User Interactions

```python
from src.interaction_recorder import InteractionRecorder

recorder = InteractionRecorder(browser="chrome")
recorder.start_recording("https://example.com")
# Manually interact with the page
# ... user actions ...
interactions = recorder.stop_recording()
recorder.save_recording("recordings/checkout_flow.json")
```

### 2. Generate Tests from Recording

```python
from src.test_generator import TestGenerator

generator = TestGenerator()
test_code = generator.generate_from_recording("recordings/checkout_flow.json")
generator.save_test("tests/test_checkout_flow.py")
```

### 3. Detect UI Changes

```python
from src.ui_change_detector import UIChangeDetector

detector = UIChangeDetector()
baseline_screenshot = "screenshots/login_page_baseline.png"
current_screenshot = "screenshots/login_page_current.png"

changes = detector.detect_changes(baseline_screenshot, current_screenshot)
print(f"UI changes detected: {changes}")
```

### 4. Auto-Update Selectors

```python
from src.selector_updater import SelectorUpdater

updater = SelectorUpdater()
old_selector = "#login-btn"
updated_selector = updater.find_updated_selector(old_selector, "screenshots/current.png")
print(f"Updated selector: {updated_selector}")
```

### 5. Analyze Test Failures

```python
from src.failure_analyzer import FailureAnalyzer

analyzer = FailureAnalyzer()
failure_data = {
    "test_name": "test_checkout",
    "error_message": "Element not found",
    "screenshot": "failures/test_1.png",
    "logs": "browser.log"
}

root_cause = analyzer.analyze(failure_data)
print(f"Root cause: {root_cause['category']} - {root_cause['description']}")
```

## Technology Stack

- **Recording & Automation**: Playwright, Selenium
- **Computer Vision**: OpenCV, scikit-image
- **Machine Learning**: scikit-learn, TensorFlow/Keras
- **Data Processing**: Pandas, NumPy
- **Testing Framework**: pytest
- **CI/CD**: GitHub Actions

## Key Components

### InteractionRecorder
- Captures DOM events (clicks, inputs, submissions)
- Records screenshots at key moments
- Tracks network requests and responses
- Stores metadata (timestamps, page URLs, window size)

### TestGenerator
- Converts recorded interactions into Playwright test code
- Supports both synchronous and asynchronous test patterns
- Generates readable, maintainable test code
- Adds appropriate waits and assertions

### UIChangeDetector
- Uses SIFT/SURF feature matching to detect UI changes
- Identifies changed regions in screenshots
- Generates heatmaps of changes
- Handles dynamic content (ads, timestamps)

### SelectorUpdater
- Analyzes DOM changes and predicts new selectors
- Uses ML model trained on selector transformation patterns
- Validates new selectors before applying
- Maintains selector mapping history

### FailureAnalyzer
- Categorizes failures: DOM changes, timing issues, network errors, assertions
- Uses ML classifier trained on historical failure data
- Provides actionable recommendations
- Tracks failure patterns across test runs

## Usage Examples

See [examples/](examples/) directory for:
- Sample recorded interactions
- Generated test code
- UI change detection results

## Development

```bash
# Run tests
pytest tests/ -v

# Train failure classifier
python src/failure_analyzer.py --train

# Train selector model
python src/selector_updater.py --train

# Run linting
flake8 src/

# Format code
black src/
```

## Real-World Scenarios

1. **E-Commerce Testing**: Auto-generate tests for user flows (login → browse → checkout)
2. **SaaS Application Testing**: Detect UI changes from design updates and auto-fix tests
3. **Mobile App Testing**: Adapt tests across different device resolutions
4. **Regression Testing**: Analyze failures and categorize by severity

## Contributing

See CONTRIBUTING.md for guidelines.

## License

MIT
