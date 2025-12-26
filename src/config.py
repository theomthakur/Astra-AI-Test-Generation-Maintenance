"""
Configuration management for AI-powered test generation framework.
Handles environment variables, API keys, and application settings.
"""

import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

@dataclass
class BrowserConfig:
    """Browser configuration settings."""
    browser_type: str = "chromium"  # chromium, firefox, webkit
    headless: bool = False
    timeout: int = 30000  # milliseconds
    viewport_width: int = 1280
    viewport_height: int = 720
    record_video: bool = True
    record_har: bool = True

@dataclass
class RecorderConfig:
    """Interaction recorder settings."""
    screenshot_on_action: bool = True
    capture_network_logs: bool = True
    capture_console_logs: bool = True
    max_interactions: int = 1000
    screenshot_format: str = "png"  # png, jpg
    screenshot_quality: int = 90

@dataclass
class CVConfig:
    """Computer vision settings."""
    sift_threshold: float = 0.7
    feature_match_ratio: float = 0.7
    min_matches: int = 4
    blur_kernel_size: int = 5
    contour_approx_epsilon: float = 0.02
    min_contour_area: int = 100
    highlight_color: tuple = (0, 255, 0)  # BGR format

@dataclass
class MLConfig:
    """Machine learning model settings."""
    selector_model_path: str = "models/selector_model.pkl"
    failure_classifier_path: str = "models/failure_classifier.pkl"
    test_size: float = 0.2
    random_state: int = 42
    cv_folds: int = 5
    
@dataclass
class PathConfig:
    """Path configuration."""
    base_dir: Path = Path(__file__).parent.parent
    recordings_dir: Path = Path("recordings")
    tests_dir: Path = Path("tests")
    screenshots_dir: Path = Path("screenshots")
    logs_dir: Path = Path("logs")
    models_dir: Path = Path("models")
    examples_dir: Path = Path("examples")
    
    def __post_init__(self):
        """Create directories if they don't exist."""
        for dir_path in [
            self.recordings_dir,
            self.tests_dir,
            self.screenshots_dir,
            self.logs_dir,
            self.models_dir,
            self.examples_dir
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)

@dataclass
class Config:
    """Main application configuration."""
    browser: BrowserConfig = None
    recorder: RecorderConfig = None
    cv: CVConfig = None
    ml: MLConfig = None
    paths: PathConfig = None
    
    # Application settings
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # API endpoints (if using cloud services)
    browserstack_key: Optional[str] = os.getenv("BROWSERSTACK_KEY")
    saucelabs_key: Optional[str] = os.getenv("SAUCELABS_KEY")
    
    def __post_init__(self):
        """Initialize default configurations."""
        if self.browser is None:
            self.browser = BrowserConfig()
        if self.recorder is None:
            self.recorder = RecorderConfig()
        if self.cv is None:
            self.cv = CVConfig()
        if self.ml is None:
            self.ml = MLConfig()
        if self.paths is None:
            self.paths = PathConfig()

# Global configuration instance
config = Config()
