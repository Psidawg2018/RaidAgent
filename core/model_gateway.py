from config.settings import MODEL_IDS
from core.quota_manager import QuotaTracker
try:
    from config.secrets import GEMINI_API_KEY
except ImportError:
    GEMINI_API_KEY = None

from google import genai
from google.genai import types

class ModelRouter:
    def __init__(self):
        self.quota_tracker = QuotaTracker()
        if not GEMINI_API_KEY or GEMINI_API_KEY == "your_api_key_here":
            print("WARNING: Missing or default API Key in config/secrets.py")
            self.client = None
        else:
            self.client = genai.Client(api_key=GEMINI_API_KEY)

    def get_model(self, task_type):
        """
        Picks the best model based on task type and quota.
        task_type can be 'LOOK' (observation) or 'ACT' (action).
        """
        if task_type == 'LOOK':
            for key in ['WATCHER', 'BACKUP', 'DRIVER']:
                if self.quota_tracker.check_allowance(key):
                    return MODEL_IDS[key], key
            raise Exception("No available models for 'LOOK' task (all out of quota).")
            
        elif task_type == 'ACT':
            if self.quota_tracker.check_allowance('DRIVER'):
                return MODEL_IDS['DRIVER'], 'DRIVER'
            raise Exception("DRIVER model is out of quota for 'ACT' task.")
        
        else:
            raise ValueError(f"Unknown task type: {task_type}")

    def call_model(self, task_type, prompt, image=None, tools=None):
        """
        Selects a model and makes an actual API call.
        """
        if not self.client:
            raise Exception("Missing API Key in config/secrets.py. Cannot make API calls.")

        model_id, model_key = self.get_model(task_type)
        
        content = [prompt]
        if image:
            content.append(image)

        # Build generate_content arguments
        gen_config = None
        if tools:
            gen_config = types.GenerateContentConfig(
                tools=tools,
                tool_config=types.ToolConfig(
                    function_calling_config=types.FunctionCallingConfig(
                        mode='AUTO'
                    )
                )
            )

        try:
            print(f"Calling model {model_key} ({model_id})...")
            response = self.client.models.generate_content(
                model=model_id,
                contents=content,
                config=gen_config
            )
            self.increment_usage(model_key)
            return response
        except Exception as e:
            print(f"API Error with {model_key}: {e}")
            raise e

    def increment_usage(self, model_key):
        self.quota_tracker.increment_usage(model_key)
