from src.ui_change_detector import UIChangeDetector


def test_detector_instantiates():
    detector = UIChangeDetector()
    assert detector is not None
