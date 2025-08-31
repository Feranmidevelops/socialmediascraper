import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from utils.driver_setup import create_driver
from dotenv import load_dotenv

load_dotenv()

def login_x():
    driver = create_driver(headless=False)
    driver.get("https://x.com/login")

    wait = WebDriverWait(driver, 20)

    try:
        # Username input
        username_input = wait.until(
            EC.presence_of_element_located((By.NAME, "text"))
        )
        username_input.send_keys(os.getenv("X_USERNAME"))
        username_input.submit()

        # Password input
        password_input = wait.until(
            EC.presence_of_element_located((By.NAME, "password"))
        )
        password_input.send_keys(os.getenv("X_PASSWORD"))
        password_input.submit()

        # Confirm login succeeded
        wait.until(
            EC.presence_of_element_located((By.XPATH, "//a[@href='/home']"))
        )
        print("✅ Successfully logged into X")
        return driver

    except TimeoutException:
        print("❌ Login failed: Timeout waiting for page elements (possible CAPTCHA or rate-limit).")
        driver.quit()
        return None
    except NoSuchElementException:
        print("❌ Login failed: Username or password input not found (page structure may have changed).")
        driver.quit()
        return None
    except Exception as e:
        print(f"❌ Unexpected error while logging into X: {e}")
        driver.quit()
        return None