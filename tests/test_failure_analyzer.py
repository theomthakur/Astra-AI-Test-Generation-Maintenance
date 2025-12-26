from src.failure_analyzer import FailureAnalyzer


def test_failure_analyzer_no_model():
    analyzer = FailureAnalyzer(model_path="models/nonexistent.pkl")
    result = analyzer.analyze({"error_message": "Element not found"})
    assert result.category == "unknown"
