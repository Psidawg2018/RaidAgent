import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.agent_brain import RaidAgent

def main():
    print("--- Raid_Agent_v2 Initializing ---")
    
    try:
        agent = RaidAgent()
        
        # Initial Quota Check
        quota_status = agent.router.quota_tracker.get_status()
        print(f"System Initialized. Quota Status: {quota_status if quota_status else '[Checked - All models available]'}")
        
        print("\nStarting automation...")
        agent.run_campaign_loop(max_battles=1)
        
    except KeyboardInterrupt:
        print("\nSystem shut down.")
    except Exception as e:
        print(f"Initialization Error: {e}")

if __name__ == "__main__":
    main()
