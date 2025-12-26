#!/usr/bin/env python3
"""
Astra Demo: AI-powered test generation & maintenance system.
Showcases recording load, test generation, failure analysis, and flakiness detection.
"""

import json
from src.test_generator import TestGenerator
from src.failure_analyzer import FailureAnalyzer
from src.flakiness_detector import FlakinessDetector
from src.interaction_recorder import InteractionRecorder
from src.ui_change_detector import UIChangeDetector

def demo_test_generation():
    """Demo: Load recording and generate test code."""
    print("\n" + "="*60)
    print("DEMO 1: Test Generation from Recording")
    print("="*60)
    
    # Load example recording
    recording = InteractionRecorder.load_recording("examples/example_recordings.json")
    print(f"✓ Loaded recording: {recording['recording_id']}")
    print(f"  - URL: {recording['start_url']}")
    print(f"  - Actions: {len(recording['actions'])}")
    
    # Generate test code
    gen = TestGenerator(framework="playwright")
    test_code = gen.generate_from_recording("examples/example_recordings.json")
    print(f"\n✓ Generated Playwright test code ({len(test_code)} bytes)")
    print("\nGenerated test preview:")
    print("-" * 60)
    print(test_code[:500] + "..." if len(test_code) > 500 else test_code)
    print("-" * 60)

def demo_failure_analysis():
    """Demo: Analyze test failures and categorize by root cause."""
    print("\n" + "="*60)
    print("DEMO 2: Test Failure Root Cause Analysis")
    print("="*60)
    
    analyzer = FailureAnalyzer(model_path="models/failure_classifier.pkl")
    
    failures = [
        {"error_message": "Element not found: #login-btn"},
        {"error_message": "timeout waiting for navigation"},
        {"error_message": "Connection refused: ERR_CONNECTION_REFUSED"},
        {"error_message": "AssertionError: expected 'Sign In' but got 'Login'"},
    ]
    
    for i, failure in enumerate(failures, 1):
        result = analyzer.analyze(failure)
        print(f"\n{i}. Error: {failure['error_message']}")
        print(f"   Category: {result.category}")
        print(f"   Confidence: {result.confidence:.2%}")
        print(f"   Action: {result.suggested_action}")

def demo_flakiness_detection():
    """Demo: Analyze test run history and identify flaky tests."""
    print("\n" + "="*60)
    print("DEMO 3: Flakiness Detection")
    print("="*60)
    
    detector = FlakinessDetector(threshold=0.2)
    
    # Sample test run history
    history = [
        {"test_name": "test_login", "status": "passed", "duration_ms": 1200},
        {"test_name": "test_login", "status": "passed", "duration_ms": 1150},
        {"test_name": "test_login", "status": "failed", "duration_ms": 5000},
        {"test_name": "test_login", "status": "passed", "duration_ms": 1180},
        {"test_name": "test_checkout", "status": "passed", "duration_ms": 2500},
        {"test_name": "test_checkout", "status": "passed", "duration_ms": 2400},
        {"test_name": "test_checkout", "status": "passed", "duration_ms": 2550},
        {"test_name": "test_api_call", "status": "failed", "duration_ms": 8000},
        {"test_name": "test_api_call", "status": "failed", "duration_ms": 8100},
        {"test_name": "test_api_call", "status": "failed", "duration_ms": 8050},
    ]
    
    results = detector.analyze(history)
    
    print(f"\n✓ Analyzed {len(history)} test runs across {len(results)} unique tests")
    print("\nFlakiness Report (sorted by instability):")
    print("-" * 60)
    for result in results[:5]:
        status = "🔴 FLAKY" if result.intermittent else "✅ STABLE"
        print(f"{status} | {result.test_name}")
        print(f"       Pass Rate: {result.passes}/{result.runs} ({result.passes/result.runs:.1%})")
        print(f"       Flake Score: {result.flake_score:.3f}")

def demo_recording_schema():
    """Demo: Show recorded interaction schema."""
    print("\n" + "="*60)
    print("DEMO 4: Recorded Interaction Schema")
    print("="*60)
    
    recording = InteractionRecorder.load_recording("examples/example_recordings.json")
    
    print(f"\nRecording: {recording['recording_id']}")
    print(f"Browser: {recording['browser_name']} ({recording['viewport_width']}x{recording['viewport_height']})")
    print("\nActions recorded:")
    print("-" * 60)
    
    for i, action in enumerate(recording["actions"], 1):
        action_type = action.get("action_type", "unknown")
        selector = action.get("selector", {})
        value = action.get("value", "")
        
        print(f"\n{i}. {action_type.upper()}")
        if selector:
            print(f"   Selector: {selector}")
        if value:
            print(f"   Value: {value}")
        if action.get("page_url"):
            print(f"   Page: {action['page_url']}")

def main():
    """Run all demos."""
    print("\n" + "="*60)
    print("🚀 ASTRA: AI Test Generation & Maintenance")
    print("="*60)
    print("Demonstrating core capabilities:")
    
    try:
        demo_test_generation()
        demo_failure_analysis()
        demo_flakiness_detection()
        demo_recording_schema()
        
        print("\n" + "="*60)
        print("✅ Demo Complete!")
        print("="*60)
        print("\nNext steps:")
        print("1. Install optional browser deps: pip install playwright selenium")
        print("2. Record real interactions: python -c 'from src.interaction_recorder import InteractionRecorder'")
        print("3. Generate tests: python -c 'from src.test_generator import TestGenerator'")
        print("4. Run: pytest -q")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise

if __name__ == "__main__":
    main()
