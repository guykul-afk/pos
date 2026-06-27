import os
import sys
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from dotenv import load_dotenv

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def dump_buttons():
    opts = ChromeOptions()
    profile_path = Path("./chrome_profile_notebooklm").absolute()
    opts.add_argument(f"--user-data-dir={profile_path}")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--headless=new")
    
    driver = webdriver.Chrome(options=opts)
    try:
        notebook_id = "07063ce3-a4ac-40a4-8e0f-9b02aba3d7eb"
        url = f"https://notebooklm.google.com/notebook/{notebook_id}"
        driver.get(url)
        time.sleep(10)
        
        print("--- Listing all Button Elements on Page ---")
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for i, el in enumerate(buttons):
            if el.is_displayed():
                print(f"[{i}] Tag: button")
                print(f"    Class: {el.get_attribute('class')}")
                print(f"    Aria-Label: {el.get_attribute('aria-label')}")
                print(f"    Text: {el.text.strip()}")
                # Print inner HTML or inner icons
                try:
                    icons = el.find_elements(By.TAG_NAME, "mat-icon")
                    for ic in icons:
                        print(f"        Icon: {ic.text.strip()} (Class: {ic.get_attribute('class')})")
                except Exception:
                    pass
    finally:
        driver.quit()

if __name__ == "__main__":
    dump_buttons()
