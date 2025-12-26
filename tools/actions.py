import pyautogui
import pygetwindow
import time
from config.settings import SCREEN_RESOLUTION

pyautogui.FAILSAFE = True

class ActionController:
    def __init__(self):
        self.target_res = SCREEN_RESOLUTION

    def bring_window_to_front(self, title_keyword):
        """Finds a window by title, restores if minimized, and brings to front. Returns region (l,t,w,h)."""
        all_windows = pygetwindow.getAllWindows()
        matches = [w for w in all_windows if title_keyword.lower() in w.title.lower()]
        
        if not matches:
            print(f"Window with title '{title_keyword}' not found.")
            return None
        
        # If multiple matches, prioritize one that STARTS with the keyword or is an exact match
        # To avoid things like 'raid_notes - Notepad++'
        best_match = matches[0]
        for w in matches:
            if w.title == title_keyword:
                best_match = w
                break
            if w.title.startswith(title_keyword):
                best_match = w
                # don't break, might find exact match later
        
        window = best_match
        print(f"Targeting window: {window.title}")
        
        if window.isMinimized:
            window.restore()
        
        try:
            window.activate()
            # Allow animation to finish
            time.sleep(1)

            # Enforce Resolution and Position
            from config.settings import WINDOW_SIZE, WINDOW_POSITION
            window.resizeTo(*WINDOW_SIZE)
            window.moveTo(*WINDOW_POSITION)
            print(f"Window forced to {WINDOW_SIZE[0]}x{WINDOW_SIZE[1]} at {WINDOW_POSITION} for consistent vision.")

            return (window.left, window.top, window.width, window.height)
        except Exception as e:
            print(f"Could not activate window '{window.title}': {e}")
            return None

    def scale_coordinates(self, norm_x, norm_y, region=None):
        """
        Scales 0-1000 normalized coordinates to screen pixels.
        If region (l,t,w,h) is provided, scales relative to that region.
        """
        if region:
            left, top, width, height = region
            scaled_x = int(left + (norm_x / 1000.0) * width)
            scaled_y = int(top + (norm_y / 1000.0) * height)
        else:
            scaled_x = int((norm_x / 1000.0) * self.target_res[0])
            scaled_y = int((norm_y / 1000.0) * self.target_res[1])
        return scaled_x, scaled_y

    def execute_model_command(self, command_json_or_text, region=None, context=None):
        """
        Parses function calls or JSON text and executes them.
        """
        import json
        import re

        # If it's already a dict, proceed. If string, try to parse JSON.
        if isinstance(command_json_or_text, str):
            try:
                # Clean markdown if present
                clean_text = command_json_or_text
                if "```" in clean_text:
                    match = re.search(r"```(?:json)?\s*(.*?)\s*```", clean_text, re.DOTALL)
                    if match:
                        clean_text = match.group(1)
                
                command_json = json.loads(clean_text)
            except Exception as e:
                print(f"Could not parse action text: {e}")
                return False
        else:
            command_json = command_json_or_text

        action = command_json.get('action')
        
        if action == 'click' or 'x' in command_json: # Allow x/y directly
            x_val = command_json.get('x')
            y_val = command_json.get('y')

            real_x, real_y = self.scale_coordinates(x_val, y_val, region=region)
            pyautogui.click(real_x, real_y)
            print(f"Executed: Click at ({real_x}, {real_y})")
            return True

        elif action == 'drag':
            sx, sy = self.scale_coordinates(command_json['start_x'], command_json['start_y'], region=region)
            ex, ey = self.scale_coordinates(command_json['end_x'], command_json['end_y'], region=region)
            pyautogui.moveTo(sx, sy)
            pyautogui.dragTo(ex, ey, duration=command_json.get('duration', 0.5), button='left')
            print(f"Executed Drag: ({sx}, {sy}) -> ({ex}, {ey})")
            return True

        elif action == 'type':
            text = command_json.get('text', '')
            pyautogui.write(text)
            print(f"Executed: Type '{text}'")

        else:
            print(f"Unknown action: {action}")

    def get_tool_schema(self):
        """Returns the Gemini tool definitions for computer actions."""
        return [
            {
                "function_declarations": [
                    {
                        "name": "click_element",
                        "description": "Click at the specified normalized (0-1000) coordinates.",
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "x": {"type": "INTEGER", "description": "The x-coordinate (0-1000)"},
                                "y": {"type": "INTEGER", "description": "The y-coordinate (0-1000)"},
                            },
                            "required": ["x", "y"],
                        },
                    },
                    {
                        "name": "type_text",
                        "description": "Type text.",
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "text": {"type": "STRING", "description": "The text to type"},
                            },
                            "required": ["text"],
                        },
                    },
                    {
                        "name": "drag_screen",
                        "description": "Drag from one point to another to scroll or swipe.",
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "start_x": {"type": "INTEGER", "description": "The starting x-coordinate (0-1000)"},
                                "start_y": {"type": "INTEGER", "description": "The starting y-coordinate (0-1000)"},
                                "end_x": {"type": "INTEGER", "description": "The ending x-coordinate (0-1000)"},
                                "end_y": {"type": "INTEGER", "description": "The ending y-coordinate (0-1000)"},
                                "duration": {"type": "NUMBER", "description": "Duration of the drag in seconds (default 0.5)"},
                            },
                            "required": ["start_x", "start_y", "end_x", "end_y"],
                        },
                    }
                ]
            }
        ]
