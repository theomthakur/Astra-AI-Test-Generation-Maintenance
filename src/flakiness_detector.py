"""
Flakiness detector: Identifies flaky tests using historical run data.
"""

from typing import List, Dict, Any
from dataclasses import dataclass
from loguru import logger
import statistics

@dataclass
class FlakeResult:
    test_name: str
    flake_score: float  # 0-1, higher means more flaky
    runs: int
    passes: int
    failures: int
    intermittent: bool

class FlakinessDetector:
    """Analyzes test history to compute flakiness scores."""
    
    def __init__(self, threshold: float = 0.2):
        self.threshold = threshold
    
    def analyze(self, history: List[Dict[str, Any]]) -> List[FlakeResult]:
        """
        Analyze test run history.
        
        history: list of {test_name, status, duration_ms}
        """
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for run in history:
            grouped.setdefault(run['test_name'], []).append(run)
        
        results: List[FlakeResult] = []
        for test_name, runs in grouped.items():
            passes = sum(1 for r in runs if r['status'] == 'passed')
            failures = sum(1 for r in runs if r['status'] != 'passed')
            runs_count = len(runs)
            pass_rate = passes / runs_count if runs_count else 0
            durations = [r.get('duration_ms', 0) for r in runs]
            variance = statistics.pvariance(durations) if len(durations) > 1 else 0
            
            # Simple heuristic: low pass rate or high variance indicates flakiness
            flake_score = (1 - pass_rate) * 0.6 + min(variance / 10000, 1.0) * 0.4
            intermittent = 0 < pass_rate < 1
            
            results.append(FlakeResult(
                test_name=test_name,
                flake_score=flake_score,
                runs=runs_count,
                passes=passes,
                failures=failures,
                intermittent=intermittent
            ))
        
        # Sort by flakiness descending
        results.sort(key=lambda r: r.flake_score, reverse=True)
        logger.info(f"Analyzed {len(results)} tests for flakiness")
        return results
