import sys
import os
import re
from PIL import Image, ImageDraw

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import TARGET_WINDOW_TITLE
from core.model_gateway import ModelRouter
from tools.actions import ActionController
from tools.vision import capture_region

def main():
    print("--- Vision & Action Diagnostic Tool (Real API) ---")
    
    router = ModelRouter()
    actions = ActionController()
    
    # Step 1: The Eye Test
    print("\n[Step 1: The Eye Test]")
    
    window_rect = actions.bring_window_to_front(TARGET_WINDOW_TITLE)
    if not window_rect:
        print(f"Error: {TARGET_WINDOW_TITLE} window not found! Please ensure Raid Shadow Legends is running.")
        sys.exit(1)
        
    print(f"Window found at: {window_rect}")
    screenshot, adjusted_rect = capture_region(window_rect)
    
    try:
        prompt = "Describe the current screen state. Is a Raid Shadow Legends window visible? Answer concisely."
        response = router.call_model('LOOK', prompt, image=screenshot)
        print(f"\nModel Response:\n{response.text}")
    except Exception as e:
        print(f"Error in Step 1: {e}")
        # If Step 1 fails due to API issues, we might want to exit
        if "Missing API Key" in str(e):
            sys.exit(1)

    # Step 2: The Hand Test
    print("\n[Step 2: The Hand Test]")
    target_button = input("Name a button you see on screen (e.g., 'Battle', 'Index', 'Inbox'): ")
    
    print(f"Instruction: Find the '{target_button}' button and click it.")
    
    try:
        prompt = f"Find and click the '{target_button}' button."
        tool_definitions = actions.get_tool_schema()
        
        # We use ACT model for coordinate finding
        response = router.call_model('ACT', prompt, image=screenshot, tools=tool_definitions)
        
        # Check for function calls
        if response.function_calls:
            fc = response.function_calls[0]
            print(f"\nModel wants to call: {fc.name} with args {fc.args}")
            
            if fc.name == "click_element":
                norm_x = fc.args["x"]
                norm_y = fc.args["y"]
                
                print(f"Extracted normalized coordinates: ({norm_x}, {norm_y})")
                
                # Scale coordinates relative to adjusted window area
                real_x, real_y = actions.scale_coordinates(norm_x, norm_y, region=adjusted_rect)
                print(f"Scaled pixel coordinates (Global): ({real_x}, {real_y})")
                
                # Step 3: The Proof
                print("\n[Step 3: The Proof]")
                # Calculate relative coordinates for drawing on the cropped screenshot
                w, h = screenshot.size
                rel_x = int((norm_x / 1000.0) * w)
                rel_y = int((norm_y / 1000.0) * h)
                
                draw = ImageDraw.Draw(screenshot)
                radius = 20
                draw.ellipse((rel_x - radius, rel_y - radius, rel_x + radius, rel_y + radius), outline="red", width=5)
                
                log_path = os.path.join("logs", "debug_target.png")
                os.makedirs("logs", exist_ok=True)
                screenshot.save(log_path)
                
                print(f"Target acquired. Check {log_path} to verify accuracy.")
            else:
                print(f"Model called unexpected function: {fc.name}")
        else:
            print(f"\nModel response (no function call):\n{response.text}")
            
    except Exception as e:
        print(f"Error in Step 2: {e}")

if __name__ == "__main__":
    main()
