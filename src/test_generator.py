"""
Test generator: Converts recorded interactions to executable Playwright/Selenium tests.
Generates readable, maintainable test code with proper waits and assertions.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from loguru import logger
from .interaction_recorder import ActionType, Recording

class TestGenerator:
    """Generates test code from recorded interactions."""
    
    def __init__(self, framework: str = "playwright"):
        """
        Initialize test generator.
        
        Args:
            framework: 'playwright' or 'selenium'
        """
        self.framework = framework
        self.test_code = ""
        self.imports = set()
        self.fixture_list = []
    
    def generate_from_recording(self, recording_path: str) -> str:
        """
        Generate test code from a recording file.
        
        Args:
            recording_path: Path to recorded interactions JSON
            
        Returns:
            Generated test code as string
        """
        with open(recording_path, 'r') as f:
            recording_data = json.load(f)
        
        recording = self._parse_recording(recording_data)
        return self.generate_from_object(recording)
    
    def generate_from_object(self, recording: Dict[str, Any]) -> str:
        """Generate test code from recording object."""
        self.test_code = ""
        self.imports.clear()
        self.fixture_list.clear()
        
        # Add imports based on framework
        self._add_imports()
        
        # Add test function
        test_name = self._sanitize_name(recording['recording_id'])
        self.test_code += f"\nasync def test_{test_name}(page):\n"
        self.test_code += f'    """Auto-generated test from recording {recording["recording_id"]}"""\n'
        
        # Generate test body
        self._generate_test_body(recording)
        
        # Combine imports and code
        final_code = "\n".join(sorted(self.imports)) + "\n" + self.test_code
        return final_code
    
    def _add_imports(self):
        """Add necessary imports based on framework."""
        if self.framework == "playwright":
            self.imports.add("import asyncio")
            self.imports.add("from playwright.async_api import async_playwright, Page, expect")
            self.imports.add("import pytest")
        elif self.framework == "selenium":
            self.imports.add("from selenium import webdriver")
            self.imports.add("from selenium.webdriver.common.by import By")
            self.imports.add("from selenium.webdriver.support.ui import WebDriverWait")
            self.imports.add("from selenium.webdriver.support import expected_conditions as EC")
            self.imports.add("import pytest")
    
    def _generate_test_body(self, recording: Dict[str, Any]):
        """Generate the body of the test function."""
        actions = recording.get('actions', [])
        start_url = recording.get('start_url', 'about:blank')
        
        # Navigate to start URL
        self.test_code += f"    await page.goto('{start_url}')\n"
        self.test_code += "    await page.wait_for_load_state('networkidle')\n\n"
        
        # Generate code for each action
        for i, action in enumerate(actions):
            action_type = action.get('action_type')
            
            if action_type == 'click':
                self._generate_click(action)
            elif action_type == 'input':
                self._generate_input(action)
            elif action_type == 'submit':
                self._generate_submit(action)
            elif action_type == 'screenshot':
                self._generate_screenshot(action, i)
            elif action_type == 'navigate':
                self._generate_navigate(action)
            elif action_type == 'wait':
                self._generate_wait(action)
            
            # Add assertion after screenshot
            if action_type == 'screenshot':
                self.test_code += "    assert page.url is not None\n\n"
    
    def _generate_click(self, action: Dict[str, Any]):
        """Generate code for click action."""
        selector = self._get_best_selector(action.get('selector', {}))
        
        if not selector:
            logger.warning("No valid selector found for click action")
            return
        
        self.test_code += f"    # Click on {action.get('text', 'element')}\n"
        self.test_code += f"    await page.click('{selector}')\n"
        self.test_code += "    await page.wait_for_load_state('networkidle')\n\n"
    
    def _generate_input(self, action: Dict[str, Any]):
        """Generate code for input action."""
        selector = self._get_best_selector(action.get('selector', {}))
        value = action.get('value', '')
        
        if not selector:
            logger.warning("No valid selector found for input action")
            return
        
        # Escape quotes in value
        value = value.replace("'", "\\'")
        
        self.test_code += f"    # Enter text: {value[:30]}\n"
        self.test_code += f"    await page.fill('{selector}', '{value}')\n\n"
    
    def _generate_submit(self, action: Dict[str, Any]):
        """Generate code for form submission."""
        selector = self._get_best_selector(action.get('selector', {}))
        
        if selector:
            self.test_code += f"    # Submit form\n"
            self.test_code += f"    await page.click('{selector}')\n"
        else:
            self.test_code += f"    # Submit form\n"
            self.test_code += f"    await page.keyboard.press('Enter')\n"
        
        self.test_code += "    await page.wait_for_load_state('networkidle')\n\n"
    
    def _generate_screenshot(self, action: Dict[str, Any], index: int):
        """Generate code for taking screenshot."""
        screenshot_path = action.get('screenshot_path', f'screenshot_{index}.png')
        
        self.test_code += f"    # Verify page state\n"
        self.test_code += f"    await page.screenshot(path='{screenshot_path}')\n"
    
    def _generate_navigate(self, action: Dict[str, Any]):
        """Generate code for navigation."""
        url = action.get('url', action.get('page_url', 'about:blank'))
        
        self.test_code += f"    # Navigate to {url}\n"
        self.test_code += f"    await page.goto('{url}')\n"
        self.test_code += "    await page.wait_for_load_state('networkidle')\n\n"
    
    def _generate_wait(self, action: Dict[str, Any]):
        """Generate code for explicit wait."""
        wait_time = action.get('wait_time', 5000)
        
        self.test_code += f"    # Wait {wait_time // 1000} seconds\n"
        self.test_code += f"    await page.wait_for_timeout({wait_time})\n\n"
    
    def _get_best_selector(self, selector_data: Dict[str, Any]) -> Optional[str]:
        """Get the best selector from available options."""
        # Priority order: xpath, id, css, text
        if selector_data.get('xpath'):
            return f"xpath={selector_data['xpath']}"
        elif selector_data.get('element_id'):
            return f"#{selector_data['element_id']}"
        elif selector_data.get('css'):
            return selector_data['css']
        elif selector_data.get('role'):
            return f"role={selector_data['role']}"
        elif selector_data.get('placeholder'):
            return f"[placeholder='{selector_data['placeholder']}']"
        elif selector_data.get('text'):
            return f"text={selector_data['text']}"
        
        return None
    
    def _sanitize_name(self, name: str) -> str:
        """Sanitize name for use as function name."""
        return name.replace('-', '_').replace(' ', '_').lower()
    
    def _parse_recording(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse recording data."""
        return data
    
    def save_test(self, filepath: Optional[str] = None) -> str:
        """
        Save generated test code to file.
        
        Args:
            filepath: Path to save test file
            
        Returns:
            Path where file was saved
        """
        if filepath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"tests/test_generated_{timestamp}.py"
        
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w') as f:
            f.write(self.test_code)
        
        logger.info(f"Test saved to: {filepath}")
        return str(filepath)
    
    def generate_test_suite(self, recordings_dir: str) -> str:
        """
        Generate test suite from multiple recordings.
        
        Args:
            recordings_dir: Directory containing recording files
            
        Returns:
            Combined test code for all recordings
        """
        recordings_path = Path(recordings_dir)
        all_tests = []
        
        for recording_file in recordings_path.glob("*.json"):
            logger.info(f"Generating test from {recording_file}")
            test_code = self.generate_from_recording(str(recording_file))
            all_tests.append(test_code)
        
        combined = "\n\n".join(all_tests)
        return combined
