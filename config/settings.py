SCREEN_RESOLUTION = (1920, 1080)
MAX_DAILY_REQUESTS = 9500

MODEL_IDS = {
    'WATCHER': 'models/gemini-3-flash-preview',
    'DRIVER': 'models/gemini-3-flash-preview',
    'BACKUP': 'models/gemini-2.0-flash-001'
}

TARGET_WINDOW_TITLE = "Raid: Shadow Legends"

# Performance & Safety
WATCHER_COOLDOWN_SECONDS = 10
BATTLE_CHECK_INTERVAL = 30  # Sleep during combat
MENU_CHECK_INTERVAL = 5     # Sleep in menus
WINDOW_SIZE = (1280, 720)   # Standard HD
WINDOW_POSITION = (0, 0)    # Top-Left corner
