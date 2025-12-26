import os
import glob
import sqlite3
import shutil
import tempfile
from typing import List, Dict

class RSLStateReader:
    def __init__(self):
        self.db_path = self._discover_db_path()
        if not self.db_path:
            raise FileNotFoundError("Could not locate RSL Helper database.")

    def _discover_db_path(self) -> str:
        """Locates the most recently modified RSL Helper database."""
        app_data = os.environ.get('APPDATA')
        if not app_data:
            return None
        
        search_pattern = os.path.join(app_data, "RslHelper", "Config", "um*_RslHelper.db")
        files = glob.glob(search_pattern)
        
        if not files:
            return None
        
        # Sort by modification time, most recent first
        files.sort(key=os.path.getmtime, reverse=True)
        return files[0]

    def _get_connection(self) -> sqlite3.Connection:
        """Creates a shadow copy of the DB to avoid locking and returns a connection."""
        temp_dir = tempfile.gettempdir()
        temp_db_path = os.path.join(temp_dir, os.path.basename(self.db_path))
        
        # Shadow Copy mechanism
        shutil.copy2(self.db_path, temp_db_path)
        
        # Connect to the copy
        conn = sqlite3.connect(temp_db_path)
        conn.row_factory = sqlite3.Row  # This allows us to access columns by name
        return conn

    def get_all_champions(self) -> List[Dict]:
        """Fetches champions from the Champs table, handling schema variations."""
        conn = self._get_connection()
        champions = []
        try:
            cursor = conn.cursor()
            
            # Dynamically check which columns exist
            cursor.execute("PRAGMA table_info(Champs)")
            columns = [col['name'] for col in cursor.fetchall()]
            
            # Mapping requested fields to likely matches in the DB (prioritizing abbreviations)
            mapping = {
                "ID": "ID",
                "Name": "Name",
                "Rarity": "Rarity",
                "Level": "Lvl" if "Lvl" in columns else "Level" if "Level" in columns else None,
                "Speed": "SPD" if "SPD" in columns else "Speed" if "Speed" in columns else None,
                "CritRate": "CritRate" if "CritRate" in columns else None,
                "CritDamage": "CritDamage" if "CritDamage" in columns else None,
                "Attack": "ATK" if "ATK" in columns else "Attack" if "Attack" in columns else None,
                "Defense": "DEF" if "DEF" in columns else "Defense" if "Defense" in columns else None,
                "HP": "HP" if "HP" in columns else None,
                "Accuracy": "ACC" if "ACC" in columns else "Accuracy" if "Accuracy" in columns else None,
                "Resistance": "RES" if "RES" in columns else "Resistance" if "Resistance" in columns else None
            }
            
            # Filter out None values and build query
            select_parts = []
            for alias, real_column in mapping.items():
                if real_column:
                    select_parts.append(f"{real_column} AS {alias}")
            
            if not select_parts:
                return []

            query = f"SELECT {', '.join(select_parts)} FROM Champs"
            cursor.execute(query)
            rows = cursor.fetchall()
            for row in rows:
                d = dict(row)
                # Ensure all expected keys exist for the consumer
                for alias in mapping.keys():
                    if alias not in d:
                        keywords = ['rate', 'damage', 'speed', 'level', 'attack', 'defense', 'hp', 'accuracy', 'resistance']
                        d[alias] = 0 if any(word in alias.lower() for word in keywords) else "N/A"
                champions.append(d)
        finally:
            conn.close()
        
        return champions

if __name__ == "__main__":
    try:
        reader = RSLStateReader()
        print(f"Connected to database at: {reader.db_path}")
        
        champs = reader.get_all_champions()
        print(f"Found {len(champs)} champions.")
        
        if champs:
            # Sort by Speed descending and pick the top 3
            top_speed_champs = sorted(champs, key=lambda x: x['Speed'], reverse=True)[:3]
            
            print("\nTop 3 Highest Speed Champions:")
            for c in top_speed_champs:
                print(f"- {c['Name']} (Level {c['Level']}): Speed {c['Speed']}, Rarity {c['Rarity']}")
    except Exception as e:
        print(f"Error: {e}")
