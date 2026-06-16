from playwright.sync_api import sync_playwright
import time

def generate_auth():
    print("="*50)
    print("🔐 LINKEDIN AUTHENTICATION STATE GENERATOR 🔐")
    print("="*50)
    
    with sync_playwright() as p:
        # Launch a normal visible browser
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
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
        
        # Save everything (Cookies, Local Storage, Session State)
        context.storage_state(path="auth_state.json")
        print("[✓] SUCCESS: Authentication saved to 'auth_state.json'")
        
        browser.close()

if __name__ == "__main__":
    generate_auth()