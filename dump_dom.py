import os
import sys
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from dotenv import load_dotenv

# Set UTF-8 encoding
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def dump():
    print("Launching Chrome to inspect NotebookLM DOM...")
    opts = ChromeOptions()
    profile_path = Path("./chrome_profile_notebooklm").absolute()
    opts.add_argument(f"--user-data-dir={profile_path}")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--headless=new")
    
    driver = webdriver.Chrome(options=opts)
    try:
        notebook_id = "07063ce3-a4ac-40a4-8e0f-9b02aba3d7eb"
        url = f"https://notebooklm.google.com/notebook/{notebook_id}"
        print(f"Navigating to {url}...")
        driver.get(url)
        
        print("Waiting 10 seconds for page to load completely...")
        time.sleep(10)
        
        print(f"Current URL: {driver.current_url}")
        
        # Find all inputs, textareas, and contenteditable elements
        print("\n--- Listing Textarea Elements ---")
        textareas = driver.find_elements(By.TAG_NAME, "textarea")
        for i, el in enumerate(textareas):
            print(f"[{i}] Tag: textarea")
            print(f"    ID: {el.get_attribute('id')}")
            print(f"    Class: {el.get_attribute('class')}")
            print(f"    Placeholder: {el.get_attribute('placeholder')}")
            print(f"    Is Displayed: {el.is_displayed()}")
            print(f"    Is Enabled: {el.is_enabled()}")
            
        print("\n--- Listing Contenteditable Elements ---")
        editables = driver.find_elements(By.CSS_SELECTOR, "[contenteditable='true']")
        for i, el in enumerate(editables):
            print(f"[{i}] Tag: {el.tag_name}")
            print(f"    ID: {el.get_attribute('id')}")
            print(f"    Class: {el.get_attribute('class')}")
            print(f"    Role: {el.get_attribute('role')}")
            print(f"    Placeholder: {el.get_attribute('placeholder') or el.get_attribute('aria-placeholder')}")
            print(f"    Is Displayed: {el.is_displayed()}")
            
        print("\n--- Listing Input Elements ---")
        inputs = driver.find_elements(By.TAG_NAME, "input")
        for i, el in enumerate(inputs):
            print(f"[{i}] Tag: input")
            print(f"    Type: {el.get_attribute('type')}")
            print(f"    ID: {el.get_attribute('id')}")
            print(f"    Class: {el.get_attribute('class')}")
            print(f"    Placeholder: {el.get_attribute('placeholder')}")
            print(f"    Is Displayed: {el.is_displayed()}")
            
    except Exception as e:
        print(f"Error occurred: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    dump()
