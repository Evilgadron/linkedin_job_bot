import os
import time
from playwright.sync_api import sync_playwright

from config import get_chrome_browser_context

SESSION_DIR = "./linkedin_session"

def generate_auth():
    print("="*50)
    print("🔐 LINKEDIN AUTHENTICATION STATE GENERATOR 🔐")
    print("="*50)
    
    # 🌟 FIX: Ensure the session directory actually exists before saving
    os.makedirs(SESSION_DIR, exist_ok=True)
    
    with sync_playwright() as p:
        try:
            context = get_chrome_browser_context(
                p,
                headless=False,
                viewport={'width': 1280, 'height': 800},
            )
        except FileNotFoundError as exc:
            print(f"[❌] Chrome profile configuration error: {exc}")
            return

        page = context.new_page()
        
        print("[*] Opening LinkedIn Login...")
        page.goto("https://www.linkedin.com/login")
        
        print("\n👉 ACTION REQUIRED:")
        print("1. Log into your LinkedIn account in the browser window.")
        print("2. Solve any CAPTCHAs or enter verification codes if prompted.")
        print("3. Once you see your main LinkedIn feed/homepage...")
        print("\n👇 RETURN TO THIS TERMINAL AND PRESS ENTER TO SAVE SESSION 👇")
        
        # This completely pauses Python execution right here until you press Enter
        input("Press [ENTER] here when you are completely logged in... ")
        
        print("\n[*] Saving your authenticated session footprint...")
        time.sleep(2)
        
        # 🌟 FIX: Save everything to the exact path main.py is looking for
        auth_path = os.path.join(SESSION_DIR, "auth_state.json")
        context.storage_state(path=auth_path)
        
        print(f"[✓] SUCCESS: Authentication perfectly saved to '{auth_path}'")
        print("[*] You may now close this terminal and run your Dashboard!")

        context.close()

if __name__ == "__main__":
    generate_auth()