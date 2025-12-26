import pyautogui
from PIL import Image
from datetime import datetime
import os

WINDOWS_BORDER_OFFSET = 8

def save_snapshot(image, prefix):
    """Saves a timestamped snapshot to the logs directory."""
    os.makedirs("logs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"logs/{prefix}_{timestamp}.png"
    image.save(filename)
    return filename

def capture_region(region=None):
    """
    Captures a specific region of the screen and returns a PIL Image object
    and the adjusted region coordinates.
    region: tuple (left, top, width, height) or None for full screen.
    Returns: (PIL.Image, adjusted_region_tuple)
    """
    if region:
        x, y, w, h = region
        # Apply crop for Windows invisible borders
        new_x = x + WINDOWS_BORDER_OFFSET
        new_y = y  # Top usually has no invisible border
        new_w = w - (WINDOWS_BORDER_OFFSET * 2)
        new_h = h - WINDOWS_BORDER_OFFSET
        
        adjusted_region = (new_x, new_y, new_w, new_h)
        print(f"Capturing adjusted region: {adjusted_region}")
        screenshot = pyautogui.screenshot(region=adjusted_region)
        return screenshot, adjusted_region
    else:
        print("Capturing full screen...")
        screenshot = pyautogui.screenshot()
        # For full screen, adjusted_region is the screen size
        width, height = screenshot.size
        return screenshot, (0, 0, width, height)
