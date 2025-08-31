import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from utils.driver_setup import create_driver
from dotenv import load_dotenv

load_dotenv()

def login_instagram():
    driver = create_driver(headless=False)
    driver.get("https://www.instagram.com/accounts/login/")

    wait = WebDriverWait(driver, 20)

    try:
        # Username input
        username_input = wait.until(
            EC.presence_of_element_located((By.NAME, "username"))
        )
        username_input.send_keys(os.getenv("INSTA_USERNAME"))

        # Password input
        password_input = wait.until(
            EC.presence_of_element_located((By.NAME, "password"))
        )
        password_input.send_keys(os.getenv("INSTA_PASSWORD"))
        password_input.submit()

        # Confirm login succeeded (profile icon or search bar visible)
        wait.until(
            EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Search']"))
        )
        print("✅ Successfully logged into Instagram")
        return driver

    except TimeoutException:
        print("❌ Login failed: Timeout (Instagram may have blocked the bot or asked for verification).")
        driver.quit()
        return None
    except NoSuchElementException:
        print("❌ Login failed: Username or password input not found (page structure may have changed).")
        driver.quit()
        return None
    except Exception as e:
        print(f"❌ Unexpected error while logging into Instagram: {e}")
        driver.quit()
        return None