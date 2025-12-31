import os
import re

FRONTEND_DIR = "myapp/templates"

# The new code to insert
NEW_CODE = """// Automatically detects environment
const API_BASE_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8000/myapp'
    : 'https://your-app-name.onrender.com/myapp';  // UPDATE THIS AFTER DEPLOYMENT"""

# Pattern to find old API_BASE_URL
OLD_PATTERN = r"const API_BASE_URL = ['\"].*?['\"];"

def update_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'API_BASE_URL' in content:
        # Replace old pattern with new code
        updated_content = re.sub(OLD_PATTERN, NEW_CODE, content)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        print(f"✅ Updated: {filepath}")
    else:
        print(f"⏭️  Skipped (no API_BASE_URL): {filepath}")

def update_all_files():
    if not os.path.exists(FRONTEND_DIR):
        print(f"❌ Directory not found: {FRONTEND_DIR}")
        return
    
    for filename in os.listdir(FRONTEND_DIR):
        if filename.endswith('.html'):
            filepath = os.path.join(FRONTEND_DIR, filename)
            update_file(filepath)

if __name__ == "__main__":
    print("🔄 Updating API URLs in all HTML files...")
    update_all_files()
    print("\n✅ All files updated!")
    print("\n⚠️  REMINDER: Update production URL after deploying to Render!")