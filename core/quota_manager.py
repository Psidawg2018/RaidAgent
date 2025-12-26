import json
import os
from datetime import datetime
from config.settings import MAX_DAILY_REQUESTS

QUOTA_FILE = os.path.join("logs", "quota.json")

class QuotaTracker:
    def __init__(self):
        self.data = self._load_data()
        self._reset_if_new_day()

    def _load_data(self):
        if os.path.exists(QUOTA_FILE):
            with open(QUOTA_FILE, 'r') as f:
                return json.load(f)
        return {"date": datetime.now().strftime("%Y-%m-%d"), "usage": {}}

    def _save_data(self):
        os.makedirs(os.path.dirname(QUOTA_FILE), exist_ok=True)
        with open(QUOTA_FILE, 'w') as f:
            json.dump(self.data, f, indent=4)

    def _reset_if_new_day(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if self.data.get("date") != today:
            self.data = {"date": today, "usage": {}}
            self._save_data()

    def check_allowance(self, model_key):
        usage = self.data["usage"].get(model_key, 0)
        return usage < MAX_DAILY_REQUESTS

    def increment_usage(self, model_key):
        if model_key not in self.data["usage"]:
            self.data["usage"][model_key] = 0
        self.data["usage"][model_key] += 1
        self._save_data()

    def get_status(self):
        return self.data["usage"]
