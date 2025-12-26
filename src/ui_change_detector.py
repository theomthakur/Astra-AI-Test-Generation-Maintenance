"""
UI change detector: Uses computer vision to detect and identify UI changes.
Implements feature matching, contour detection, and change localization.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from loguru import logger
from .config import config

@dataclass
class UIChange:
    """Represents a detected UI change."""
    change_type: str  # 'added', 'removed', 'modified', 'moved'
    confidence: float
    bounding_box: Tuple[int, int, int, int]  # (x, y, width, height)
    area: float
    center: Tuple[int, int]
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'change_type': self.change_type,
            'confidence': self.confidence,
            'bounding_box': self.bounding_box,
            'area': self.area,
            'center': self.center,
            'description': self.description,
        }

@dataclass
class DetectionResult:
    """Result of UI change detection."""
    has_changes: bool
    changes: List[UIChange] = field(default_factory=list)
    similarity_score: float = 0.0
    matched_features: int = 0
    total_features: int = 0
    heatmap_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'has_changes': self.has_changes,
            'changes': [change.to_dict() for change in self.changes],
            'similarity_score': self.similarity_score,
            'matched_features': self.matched_features,
            'total_features': self.total_features,
            'heatmap_path': self.heatmap_path,
        }

class UIChangeDetector:
    """Detects and localizes UI changes in screenshots."""
    
    def __init__(self):
        """Initialize detector with OpenCV algorithms."""
        self.sift = cv2.SIFT_create()
        self.bf_matcher = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
    
    def detect_changes(
        self,
        baseline_image: str,
        current_image: str,
        output_heatmap: Optional[str] = None
    ) -> DetectionResult:
        """
        Detect changes between baseline and current screenshots.
        
        Args:
            baseline_image: Path to baseline screenshot
            current_image: Path to current screenshot
            output_heatmap: Path to save change heatmap (optional)
            
        Returns:
            DetectionResult containing detected changes
        """
        logger.info(f"Detecting changes between {baseline_image} and {current_image}")
        
        # Load images
        baseline = cv2.imread(baseline_image)
        current = cv2.imread(current_image)
        
        if baseline is None or current is None:
            logger.error("Failed to load images")
            return DetectionResult(has_changes=False)
        
        # Ensure same dimensions for comparison
        baseline = self._resize_to_match(baseline, current)
        
        # Detect features using SIFT
        result = self._detect_feature_changes(baseline, current)
        
        # Detect structural changes using contour analysis
        structural_changes = self._detect_structural_changes(baseline, current)
        result.changes.extend(structural_changes)
        
        # Generate heatmap
        if output_heatmap:
            heatmap_path = self._generate_heatmap(baseline, current, result, output_heatmap)
            result.heatmap_path = heatmap_path
        
        result.has_changes = len(result.changes) > 0
        logger.info(f"Detected {len(result.changes)} UI changes")
        
        return result
    
    def _resize_to_match(self, img1: np.ndarray, img2: np.ndarray) -> np.ndarray:
        """Resize img1 to match img2 dimensions."""
        if img1.shape != img2.shape:
            img1 = cv2.resize(img1, (img2.shape[1], img2.shape[0]))
        return img1
    
    def _detect_feature_changes(self, baseline: np.ndarray, current: np.ndarray) -> DetectionResult:
        """
        Detect changes using feature matching (SIFT).
        
        Args:
            baseline: Baseline image
            current: Current image
            
        Returns:
            DetectionResult with feature-based changes
        """
        # Convert to grayscale
        gray_baseline = cv2.cvtColor(baseline, cv2.COLOR_BGR2GRAY)
        gray_current = cv2.cvtColor(current, cv2.COLOR_BGR2GRAY)
        
        # Find keypoints and descriptors
        kp1, des1 = self.sift.detectAndCompute(gray_baseline, None)
        kp2, des2 = self.sift.detectAndCompute(gray_current, None)
        
        total_features = len(kp1) + len(kp2)
        
        if des1 is None or des2 is None:
            logger.warning("No features detected in one or both images")
            return DetectionResult(
                has_changes=False,
                similarity_score=0.0,
                total_features=total_features
            )
        
        # Match features
        matches = self.bf_matcher.knnMatch(des1, des2, k=2)
        
        # Apply Lowe's ratio test to filter good matches
        good_matches = []
        for match_pair in matches:
            if len(match_pair) == 2:
                m, n = match_pair
                if m.distance < config.cv.feature_match_ratio * n.distance:
                    good_matches.append(m)
        
        # Calculate similarity
        similarity = len(good_matches) / max(total_features, 1)
        
        # Identify areas without matches (likely changed areas)
        changes = []
        if len(good_matches) < len(kp1) * 0.7:  # Less than 70% match = significant change
            unmatched_kps = [kp for i, kp in enumerate(kp1) 
                           if not any(m.queryIdx == i for m in good_matches)]
            
            for kp in unmatched_kps:
                x, y = int(kp.pt[0]), int(kp.pt[1])
                size = int(kp.size)
                
                change = UIChange(
                    change_type='modified',
                    confidence=0.8,
                    bounding_box=(x - size, y - size, size * 2, size * 2),
                    area=size * 2 * size * 2,
                    center=(x, y),
                    description='Feature mismatch detected'
                )
                changes.append(change)
        
        return DetectionResult(
            has_changes=len(changes) > 0,
            changes=changes,
            similarity_score=similarity,
            matched_features=len(good_matches),
            total_features=total_features
        )
    
    def _detect_structural_changes(self, baseline: np.ndarray, current: np.ndarray) -> List[UIChange]:
        """
        Detect structural changes using contour analysis.
        
        Args:
            baseline: Baseline image
            current: Current image
            
        Returns:
            List of detected structural changes
        """
        # Compute difference
        diff = cv2.absdiff(baseline, current)
        
        # Convert to grayscale
        gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        
        # Apply threshold
        _, thresh = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)
        
        # Apply morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        changes = []
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Filter by minimum area
            if area < config.cv.min_contour_area:
                continue
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            
            change = UIChange(
                change_type='modified',
                confidence=0.7,
                bounding_box=(x, y, w, h),
                area=area,
                center=(x + w // 2, y + h // 2),
                description=f'Structural change detected'
            )
            changes.append(change)
        
        return changes
    
    def _generate_heatmap(
        self,
        baseline: np.ndarray,
        current: np.ndarray,
        result: DetectionResult,
        output_path: str
    ) -> str:
        """
        Generate heatmap highlighting detected changes.
        
        Args:
            baseline: Baseline image
            current: Current image
            result: Detection result
            output_path: Path to save heatmap
            
        Returns:
            Path to saved heatmap
        """
        # Create a copy of current image for heatmap
        heatmap = current.copy()
        
        # Draw detected changes
        for change in result.changes:
            x, y, w, h = change.bounding_box
            cv2.rectangle(heatmap, (x, y), (x + w, y + h), config.cv.highlight_color, 2)
            cv2.circle(heatmap, change.center, 5, config.cv.highlight_color, -1)
        
        # Save heatmap
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        cv2.imwrite(str(output_path), heatmap)
        logger.info(f"Heatmap saved to: {output_path}")
        
        return str(output_path)
    
    def detect_element_changes(
        self,
        baseline: str,
        current: str,
        element_selector: str
    ) -> Dict[str, Any]:
        """
        Detect changes in a specific element.
        
        Args:
            baseline: Path to baseline screenshot
            current: Path to current screenshot
            element_selector: CSS/XPath selector of element
            
        Returns:
            Dictionary with change details
        """
        # This would integrate with Playwright/Selenium to:
        # 1. Get element bounding box
        # 2. Crop both images to that region
        # 3. Run detection on cropped images
        
        logger.info(f"Detecting changes for element: {element_selector}")
        
        # Placeholder implementation
        return {
            'selector': element_selector,
            'changed': False,
            'change_type': None,
            'confidence': 0.0
        }
