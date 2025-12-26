import time
import sys
from config.settings import TARGET_WINDOW_TITLE
from core.model_gateway import ModelRouter
from tools.actions import ActionController
from tools.vision import capture_region, save_snapshot
from PIL import Image, ImageDraw
import os
from datetime import datetime

class RaidAgent:
    def __init__(self):
        self.router = ModelRouter()
        self.actions = ActionController()
        self.states = ['BASTION', 'BASTION_POPUP', 'GAME_MODES', 'CAMPAIGN_MAP', 'CHAPTER_STAGES', 'TEAM_SELECTION', 'STAGE_SELECTION', 'DUNGEON_MAP', 'IN_BATTLE', 'VICTORY', 'DEFEAT', 'ENERGY_POPUP', 'UNKNOWN']
        self.last_check_time = 0
        self.navigation_mode = 'CAMPAIGN'
        self.battles_finished = 0
        self.max_battles = 0
        self.previous_state = None

    def _get_game_state(self):
        """Captures window and asks WATCHER for current game state."""
        window_rect = self.actions.bring_window_to_front(TARGET_WINDOW_TITLE)
        if not window_rect:
            print(f"Error: {TARGET_WINDOW_TITLE} window not found!")
            return 'UNKNOWN'

        screenshot, adjusted_rect = capture_region(window_rect)
        
        # Log Watcher View
        snap_path = save_snapshot(screenshot, 'watcher')
        print(f"Watcher vision saved to: {snap_path}")

        prompt = (
            "Analyze the screen. Return ONE word from this list: "
            "[BASTION, BASTION_POPUP, GAME_MODES, CAMPAIGN_MAP, CHAPTER_STAGES, TEAM_SELECTION, STAGE_SELECTION, DUNGEON_MAP, IN_BATTLE, VICTORY, DEFEAT, ENERGY_POPUP].\n"
            "Descriptions:\n"
            "- BASTION_POPUP: A centralized special offer or news popup window blocking the Bastion view.\n"
            "- GAME_MODES: A menu screen titled 'Game Modes' in the top left, displaying large mode cards (Campaign, Dungeons, etc.).\n"
            "- CAMPAIGN_MAP: A map screen with circular location icons (Chapters) connected by a path. Top left says 'Campaign Map'.\n"
            "- CHAPTER_STAGES: A vertical list of stages (Stage 1, Stage 2...). Top left shows the Chapter name.\n"
            "- TEAM_SELECTION: The screen where you pick champions or see text like 'Stage 12-1'.\n"
            "- STAGE_SELECTION: A menu listing numbered stages (1, 2, 3...) on the right side.\n"
            "- DUNGEON_MAP: A map screen showing icons for different dungeons.\n"
            "- ENERGY_POPUP: A centralized popup window with text 'Not enough energy', 'Refill', or 'Shop'.\n"
            "If unsure, return UNKNOWN."
        )
        
        try:
            response = self.router.call_model('LOOK', prompt, image=screenshot)
            state = response.text.strip().upper()
            # Basic validation/cleanup
            for known_state in self.states:
                if known_state in state:
                    return known_state
            return 'UNKNOWN'
        except Exception as e:
            print(f"Error analyzing state: {e}")
            return 'UNKNOWN'

    def _handle_state(self, state, window_rect):
        """Performs actions based on the current state and returns success status."""
        system_instruction = (
            "SYSTEM INSTRUCTION: You are a silent coordination engine. "
            "Do NOT output text, markdown, or explanations. "
            "You MUST strictly output a Function Call to `click_element`."
        )

        # Handling Return to Bastion Mode
        if self.navigation_mode == 'RETURN_TO_BASTION':
            if state == 'BASTION':
                return True
            
            if state in ['DEFEAT', 'TEAM_SELECTION', 'STAGE_SELECTION', 'DUNGEON_MAP', 'CAMPAIGN_MAP', 'CHAPTER_STAGES']:
                print(f"In Return to Bastion mode (Retreating from {state})...")
                
                if state == 'DUNGEON_MAP':
                    prompt = (
                        f"{system_instruction}\n"
                        "Locate the 'Bastion' button (House Icon) in the BOTTOM-LEFT corner. Click it."
                    )
                else:
                    # Generic 'Back' icon logic for menus
                    prompt = (
                        f"{system_instruction}\n"
                        "Locate the 'Close' or 'Back' button (X icon) in the TOP-RIGHT corner. Click it."
                    )
                
                screenshot, adjusted_rect = capture_region(window_rect)
                save_snapshot(screenshot, f'driver_retreat_{state.lower()}')
                return self._execute_driver_action(prompt, screenshot, adjusted_rect)
            
            if state == 'IN_BATTLE':
                print("Wait for battle to end.")
                return False

        # Regular Campaign Mode logic
        if state == 'VICTORY':
            print("Victory detected! Proceeding...")
            if self.max_battles and self.battles_finished >= self.max_battles:
                print("Final Victory limit reached. Exiting to Bastion...")
                prompt = (
                    f"{system_instruction}\n"
                    "Locate the 'Bastion' button (Home icon) in the BOTTOM-LEFT corner (X < 150). Click it."
                )
                self.navigation_mode = 'RETURN_TO_BASTION'
            else:
                prompt = (
                    f"{system_instruction}\n"
                    "Locate the 'Edit Team' button in the bottom right corner (right-most blue button). Click it."
                )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_victory')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect, context="ReturnHome" if self.navigation_mode == 'RETURN_TO_BASTION' else "EditTeam")

        elif state == 'DEFEAT':
            print("Defeat detected. Handling...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Replay' or 'Edit Team' button. "
                "Constraint: Look only in the bottom-right corner."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_defeat')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect, context="Replay")

        elif state == 'TEAM_SELECTION':
            if self.navigation_mode == 'RETURN_TO_BASTION':
                print("Energy depleted or limit reached. Retreating from Team Selection...")
                prompt = (
                    f"{system_instruction}\n"
                    "Locate the 'Close' or 'Back' button (X icon) in the TOP-RIGHT corner. Click it."
                )
            else:
                print("At team selection. Starting battle...")
                prompt = (
                    f"{system_instruction}\n"
                    "Locate the large yellow/gold 'Start' or 'Battle' button in the bottom right. Click it."
                )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_team_selection')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'STAGE_SELECTION':
            print("At stage selection. Handling...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Close' or 'Back' button (X icon) in the TOP-RIGHT corner. Click it."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_stage_selection')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'DUNGEON_MAP':
            print("At dungeon map. Going home...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Bastion' button (House Icon) in the BOTTOM-LEFT corner. Click it."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_dungeon_map')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'ENERGY_POPUP':
            print("Energy limit reached. switching to Return Home mode.")
            self.navigation_mode = 'RETURN_TO_BASTION'
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Close' button (usually an 'X' in the top-right corner of the popup window) or a 'Cancel' button. Click it."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_energy_popup')
            success = self._execute_driver_action(prompt, screenshot, adjusted_rect)
            if success:
                time.sleep(2)  # Wait for popup to fade
            return success

        elif state == 'IN_BATTLE':
            print("Battle in progress... waiting.")
            time.sleep(5)
            return False

        elif state == 'BASTION':
            if self.navigation_mode == 'CAMPAIGN':
                print("At Bastion. Initiating battle run...")
                prompt = (
                    f"{system_instruction}\n"
                    "Locate the large 'Battle' button (usually bottom-right or center-right). Click it."
                )
                screenshot, adjusted_rect = capture_region(window_rect)
                save_snapshot(screenshot, 'driver_bastion_start')
                return self._execute_driver_action(prompt, screenshot, adjusted_rect)
            else:
                print("Safely arrived at Bastion. Automation complete.")
                return True

        elif state == 'GAME_MODES':
            print("At Game Modes menu. Targeting 'Campaign'...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Campaign' card (First card on the far left). Look for the **Large White Crown Icon** located near the bottom of the card's artwork. Click strictly on the **Center of the White Crown**. Do NOT click the text header."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_game_modes')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'CAMPAIGN_MAP':
            print("At Campaign Map. Searching for 'Brimstone Path'...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the **Brimstone Path** level (Chapter 12). It is a **Vertical Rectangular Banner** with a gold frame. Target the **Face of the Red Demon** inside the banner image. Click strictly on the **Demon's Face**. Do NOT click the empty map space to the right."
                "If not visible, you must scroll RIGHT (drag mouse from Right 900,500 to Left 200,500) to reveal it. Use `drag_screen`."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_campaign_map')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'CHAPTER_STAGES':
            print("At Chapter Stages. Selecting Stage 1...")
            prompt = (
                f"{system_instruction}\n"
                "Search for **Stage 1** (scroll DOWN if needed). Look for the large yellow 'Battle' button on the right side of the Stage 1 row. Target the **Yellow Lightning Bolt Icon** *inside* that button. Click strictly on the **Center of the Lightning Bolt**. Do NOT click the button edges."
                "If NOT found, you must scroll the list UP to see the top. "
                "Call `drag_screen` with strictly these args: `{'start_x': 900, 'start_y': 250, 'end_x': 900, 'end_y': 650}`. (This drags the mouse DOWN to pull the content DOWN)."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_chapter_stages')
            return self._execute_driver_action(prompt, screenshot, adjusted_rect)

        elif state == 'BASTION_POPUP':
            print("Closing Bastion popup/ad...")
            prompt = (
                f"{system_instruction}\n"
                "Locate the 'Close' button (X icon) for this popup. It is usually in the TOP-RIGHT corner. Click it."
            )
            screenshot, adjusted_rect = capture_region(window_rect)
            save_snapshot(screenshot, 'driver_bastion_popup')
            success = self._execute_driver_action(prompt, screenshot, adjusted_rect)
            if success:
                time.sleep(2)
            return success

        else:
            print(f"State '{state}' is unknown or no action required. Waiting...")
            time.sleep(2)
            return False

    def _execute_driver_action(self, prompt, screenshot, adjusted_rect, context=None):
        """Uses DRIVER model to find and click elements via tools. Returns success bool."""
        try:
            tools = self.actions.get_tool_schema()
            response = self.router.call_model('ACT', prompt, image=screenshot, tools=tools)
            
            # Check for function calls first
            if response.function_calls:
                for fc in response.function_calls:
                    if fc.name == 'click_element':
                        command_json = {
                            'action': 'click',
                            'x': fc.args['x'],
                            'y': fc.args['y']
                        }
                        self.save_debug_click(screenshot, fc.args['x'], fc.args['y'])
                        return self.actions.execute_model_command(command_json, region=adjusted_rect, context=context)
                    elif fc.name == 'drag_screen':
                        command_json = {
                            'action': 'drag',
                            'start_x': fc.args['start_x'],
                            'start_y': fc.args['start_y'],
                            'end_x': fc.args['end_x'],
                            'end_y': fc.args['end_y'],
                            'duration': fc.args.get('duration', 0.5)
                        }
                        print(f"Driver initiated Drag: ({fc.args['start_x']}, {fc.args['start_y']}) -> ({fc.args['end_x']}, {fc.args['end_y']})")
                        return self.actions.execute_model_command(command_json, region=adjusted_rect, context=context)
            else:
                # Robust fallback to raw text parsing
                print(f"Warning: No function call found. Attempting to parse response text.")
                return self.actions.execute_model_command(response.text, region=adjusted_rect, context=context)
                
        except Exception as e:
            print(f"Error executing action: {e}")
            return False

    def save_debug_click(self, image, norm_x, norm_y):
        """Draws a circle on the screenshot and saves it with a timestamp."""
        try:
            draw = ImageDraw.Draw(image)
            w, h = image.size
            rel_x = int((norm_x / 1000.0) * w)
            rel_y = int((norm_y / 1000.0) * h)
            
            radius = 15
            draw.ellipse((rel_x - radius, rel_y - radius, rel_x + radius, rel_y + radius), outline="red", width=3)
            
            os.makedirs("logs", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            log_path = os.path.join("logs", f"click_debug_{timestamp}.png")
            image.save(log_path)
            print(f"Debug: Saved click visualization to {log_path}")
        except Exception as e:
            print(f"Error saving debug click: {e}")

    def run_campaign_loop(self, max_battles=None):
        """Main automation loop with battle limit and dynamic state-based intervals."""
        from config.settings import BATTLE_CHECK_INTERVAL, MENU_CHECK_INTERVAL
        print(f"--- Starting Raid_Agent_v2 Campaign Loop (Target: {TARGET_WINDOW_TITLE}) ---")
        self.battles_finished = 0
        self.max_battles = max_battles
        
        try:
            while True:
                # 1. Bring window to front and get rect
                window_rect = self.actions.bring_window_to_front(TARGET_WINDOW_TITLE)
                if not window_rect:
                    print("Waiting for game window...")
                    time.sleep(5)
                    continue

                # 2. Analyze state
                state = self._get_game_state()
                print(f"Current State: {state}")

                # 3. Handle state transitions and counters
                if state == 'VICTORY' and self.previous_state == 'IN_BATTLE':
                    self.battles_finished += 1
                    print(f"Battle Result: Victory confirmed. Total Wins: {self.battles_finished}/{self.max_battles if self.max_battles else '∞'}")

                # 4. Handle state action
                success = self._handle_state(state, window_rect)
                
                # Update previous state for next cycle
                self.previous_state = state
                
                # Check for completion of return mission
                if self.navigation_mode == 'RETURN_TO_BASTION' and state == 'BASTION':
                    print("Arrived at Bastion. Automation complete.")
                    break

                # 5. Dynamic Sleep Cycle
                if state == 'IN_BATTLE':
                    print(f"Battle in progress. Waiting {BATTLE_CHECK_INTERVAL} seconds...")
                    time.sleep(BATTLE_CHECK_INTERVAL)
                elif state == 'VICTORY' or state == 'TEAM_SELECTION' or state == 'STAGE_SELECTION' or state == 'DUNGEON_MAP' or state == 'GAME_MODES' or state == 'CAMPAIGN_MAP' or state == 'CHAPTER_STAGES':
                    # Snappy transition for menus
                    time.sleep(MENU_CHECK_INTERVAL)
                else:
                    # Default safety wait
                    time.sleep(10)

        except KeyboardInterrupt:
            print("\nCampaign loop stopped by user.")
