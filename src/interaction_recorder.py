"""
Interaction recorder: Captures user interactions with web applications.
Records clicks, inputs, navigations, and converts them to structured test scenarios.
"""

import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional, TYPE_CHECKING
from datetime import datetime
from dataclasses import dataclass, field, asdict
from enum import Enum
from loguru import logger

if TYPE_CHECKING:
    from playwright.async_api import async_playwright, Browser, Page, BrowserContext
else:
    async_playwright = None
    Browser = None
    Page = None
    BrowserContext = None

from .config import config

class ActionType(Enum):
    """Types of user interactions that can be recorded."""
    CLICK = "click"
    INPUT = "input"
    SUBMIT = "submit"
    NAVIGATE = "navigate"
    WAIT = "wait"
    SCROLL = "scroll"
    SELECT = "select"
    HOVER = "hover"
    TAKE_SCREENSHOT = "screenshot"

@dataclass
class Selector:
    """Represents a DOM selector with multiple strategies."""
    element_id: Optional[str] = None
    css: Optional[str] = None
    xpath: Optional[str] = None
    text: Optional[str] = None
    role: Optional[str] = None
    placeholder: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, excluding None values."""
        return {k: v for k, v in asdict(self).items() if v is not None}

@dataclass
class RecordedAction:
    """Represents a recorded user interaction."""
    action_type: ActionType
    timestamp: float
    selector: Optional[Selector] = None
    value: Optional[str] = None
    text: Optional[str] = None
    url: Optional[str] = None
    x: Optional[int] = None
    y: Optional[int] = None
    screenshot_path: Optional[str] = None
    page_title: Optional[str] = None
    page_url: Optional[str] = None
    wait_time: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with ActionType as string."""
        data = asdict(self)
        data['action_type'] = self.action_type.value
        if data['selector']:
            data['selector'] = self.selector.to_dict()
        return data

@dataclass
class Recording:
    """Complete recording session."""
    recording_id: str
    start_url: str
    start_time: datetime
    actions: List[RecordedAction] = field(default_factory=list)
    browser_name: str = "chromium"
    viewport_width: int = 1280
    viewport_height: int = 720
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'recording_id': self.recording_id,
            'start_url': self.start_url,
            'start_time': self.start_time.isoformat(),
            'browser_name': self.browser_name,
            'viewport_width': self.viewport_width,
            'viewport_height': self.viewport_height,
            'actions': [action.to_dict() for action in self.actions],
            'metadata': self.metadata,
        }

class InteractionRecorder:
    """Records user interactions with web pages."""
    
    def __init__(self, browser: str = "chromium"):
        self.browser_type = browser
        self.page: Optional[Page] = None
        self.context: Optional[BrowserContext] = None
        self.browser: Optional[Browser] = None
        self.recording: Optional[Recording] = None
        self.screenshot_counter = 0

    def _ensure_playwright(self):
        """Ensure Playwright is available at runtime."""
        if async_playwright is None:
            raise ImportError("playwright is not installed. Install it to record interactions.")
        
    async def start_recording(self, start_url: str, recording_id: Optional[str] = None):
        """Start recording user interactions."""
        if recording_id is None:
            recording_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        logger.info(f"Starting recording: {recording_id} at {start_url}")
        
        self.recording = Recording(
            recording_id=recording_id,
            start_url=start_url,
            start_time=datetime.now(),
            browser_name=self.browser_type
        )
        
        # Initialize Playwright (lazy import to avoid hard dependency during tests)
        self._ensure_playwright()
        from playwright.async_api import async_playwright as _async_playwright  # type: ignore

        playwright = await _async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=config.browser.headless)
        
        # Create context with video/HAR recording if configured
        context_options = {}
        if config.recorder.record_video:
            context_options['record_video_dir'] = str(config.paths.recordings_dir)
        
        self.context = await self.browser.new_context(**context_options)
        self.page = await self.context.new_page()
        
        # Set viewport
        await self.page.set_viewport_size({
            'width': config.browser.viewport_width,
            'height': config.browser.viewport_height
        })
        
        # Register event listeners
        await self._register_listeners()
        
        # Navigate to start URL
        await self.page.goto(start_url, wait_until='networkidle')
        
        if config.recorder.screenshot_on_action:
            await self._take_screenshot("page_load")
    
    async def _register_listeners(self):
        """Register event listeners on the page."""
        # Log clicks
        self.page.on('click', lambda target: asyncio.create_task(self._on_click(target)))
        
        # Log inputs
        self.page.on('input', lambda target: asyncio.create_task(self._on_input(target)))
        
    async def _on_click(self, target):
        """Handle click events."""
        try:
            selector = await self._get_selector(target)
            action = RecordedAction(
                action_type=ActionType.CLICK,
                timestamp=datetime.now().timestamp(),
                selector=selector,
                page_title=await self.page.title(),
                page_url=self.page.url,
            )
            self.recording.actions.append(action)
            logger.debug(f"Recorded click: {selector}")
            
            if config.recorder.screenshot_on_action:
                await self._take_screenshot("after_click")
        except Exception as e:
            logger.error(f"Error recording click: {e}")
    
    async def _on_input(self, target):
        """Handle input events."""
        try:
            selector = await self._get_selector(target)
            value = await target.input_value()
            action = RecordedAction(
                action_type=ActionType.INPUT,
                timestamp=datetime.now().timestamp(),
                selector=selector,
                value=value,
                page_title=await self.page.title(),
                page_url=self.page.url,
            )
            self.recording.actions.append(action)
            logger.debug(f"Recorded input: {selector} = {value}")
        except Exception as e:
            logger.error(f"Error recording input: {e}")
    
    async def _get_selector(self, element) -> Selector:
        """Extract selector information from an element."""
        try:
            element_id = await element.evaluate('el => el.id')
            xpath = await element.evaluate('''el => {
                let path = [];
                let node = el;
                while (node && node.nodeType !== Node.DOCUMENT_NODE) {
                    let index = 0;
                    let sibling = node.previousSibling;
                    while (sibling) {
                        if (sibling.nodeType === Node.ELEMENT_NODE &&
                            sibling.nodeName === node.nodeName) {
                            index++;
                        }
                        sibling = sibling.previousSibling;
                    }
                    let tagName = node.nodeName.toLowerCase();
                    path.unshift(tagName + '[' + (index + 1) + ']');
                    node = node.parentNode;
                }
                return '/' + path.join('/');
            }''')
            
            text = await element.text_content()
            placeholder = await element.get_attribute('placeholder')
            
            return Selector(
                element_id=element_id,
                xpath=xpath,
                text=text[:50] if text else None,
                placeholder=placeholder
            )
        except Exception as e:
            logger.error(f"Error extracting selector: {e}")
            return Selector()
    
    async def _take_screenshot(self, name: str):
        """Take a screenshot of the current page."""
        try:
            self.screenshot_counter += 1
            filename = f"{self.recording.recording_id}_{self.screenshot_counter:03d}_{name}.png"
            filepath = config.paths.screenshots_dir / filename
            
            await self.page.screenshot(path=str(filepath))
            logger.debug(f"Screenshot saved: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Error taking screenshot: {e}")
            return None
    
    async def record_action(self, action: RecordedAction):
        """Manually record an action."""
        action.timestamp = datetime.now().timestamp()
        if not action.page_title:
            action.page_title = await self.page.title()
        if not action.page_url:
            action.page_url = self.page.url
        
        self.recording.actions.append(action)
        logger.info(f"Recorded action: {action.action_type.value}")
        
        if config.recorder.screenshot_on_action:
            await self._take_screenshot(action.action_type.value)
    
    async def stop_recording(self) -> Recording:
        """Stop recording and return the recording."""
        logger.info(f"Stopping recording: {self.recording.recording_id}")
        
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        
        return self.recording
    
    def save_recording(self, filepath: Optional[str] = None) -> str:
        """Save recording to JSON file."""
        if filepath is None:
            filepath = config.paths.recordings_dir / f"{self.recording.recording_id}.json"
        else:
            filepath = Path(filepath)
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w') as f:
            json.dump(self.recording.to_dict(), f, indent=2)
        
        logger.info(f"Recording saved to: {filepath}")
        return str(filepath)
    
    @staticmethod
    def load_recording(filepath: str) -> Dict[str, Any]:
        """Load recording from JSON file."""
        with open(filepath, 'r') as f:
            return json.load(f)
