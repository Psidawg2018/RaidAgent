import os
import subprocess

def setup_git():
    # 1. Create .gitignore
    gitignore_content = """# RSL Helper Data (Sensitive)
*.db
*.ini

# Logs and Python artifacts
*.log
__pycache__/
.env

# Temp directories
temp/
"""
    with open(".gitignore", "w") as f:
        f.write(gitignore_content)
    print("Created .gitignore with safety rules.")

    # 2. Run Git commands
    commands = [
        ["git", "init"],
        ["git", "add", "."],
        ["git", "commit", "-m", "Initial commit: RaidAgent core with State Reader"],
        ["git", "branch", "-M", "main"]
    ]

    for cmd in commands:
        try:
            print(f"Executing: {' '.join(cmd)}")
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error executing commit/init (likely no git config or files already committed): {e}")
            break

    # 3. Final instructions
    print("\n" + "="*50)
    print("Repository initialized.")
    print("To push to GitHub, create a new Empty Repo on GitHub and run:")
    print("git remote add origin <URL> && git push -u origin main")
    print("="*50)

if __name__ == "__main__":
    setup_git()
