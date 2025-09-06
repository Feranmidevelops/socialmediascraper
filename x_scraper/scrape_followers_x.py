import time
import random
import re
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

def login_to_x(driver, username=None, password=None):
    """
    Login to X (Twitter) using credentials from .env or parameters
    """
    if not username:
        username = os.getenv("X_USERNAME")
    if not password:
        password = os.getenv("X_PASSWORD")
    
    if not username or not password:
        print("No X login credentials found in environment variables")
        return False
    
    try:
        print("Attempting to login to X...")
        driver.get("https://x.com/login")
        
        wait = WebDriverWait(driver, 15)
        
        # Wait for and fill username
        username_input = wait.until(
            EC.presence_of_element_located((By.XPATH, "//input[@autocomplete='username']"))
        )
        username_input.clear()
        username_input.send_keys(username)
        
        # Click Next button
        next_button = driver.find_element(By.XPATH, "//span[text()='Next']")
        next_button.click()
        
        time.sleep(2)
        
        # Wait for and fill password
        password_input = wait.until(
            EC.presence_of_element_located((By.XPATH, "//input[@name='password']"))
        )
        password_input.clear()
        password_input.send_keys(password)
        
        # Click Login button
        login_button = driver.find_element(By.XPATH, "//span[text()='Log in']")
        login_button.click()
        
        # Wait for login to complete - look for home timeline or profile elements
        try:
            wait.until(
                EC.any_of(
                    EC.presence_of_element_located((By.XPATH, "//span[text()='Home']")),
                    EC.presence_of_element_located((By.XPATH, "//a[@aria-label='Profile']")),
                    EC.presence_of_element_located((By.XPATH, "//nav[@role='navigation']"))
                )
            )
            print("Successfully logged into X!")
            time.sleep(3)  # Let the page fully load
            return True
        except TimeoutException:
            print("Login may have failed - timeout waiting for home elements")
            return False
            
    except Exception as e:
        print(f"Login failed: {e}")
        return False

def get_x_follower_count(driver, username):
    """
    Extract follower count from X profile page using the HTML structure.
    """
    username = username.lstrip('@')
    
    try:
        # Navigate to profile page
        profile_url = f"https://x.com/{username}"
        print(f"Getting follower count for: {profile_url}")
        driver.get(profile_url)
        
        time.sleep(5)
        
        # Based on the HTML structure, look for the followers link/count
        follower_count_selectors = [
            # Look for the specific structure provided
            "//a[contains(@href, '/followers')]//span[contains(@class, 'css-1jxf684')]",
            # Alternative: look for spans with numbers followed by "Followers"
            "//a[contains(@href, '/followers')]//span[1]",
            # More general approach
            "//span[contains(text(), 'Followers')]/preceding-sibling::span[1]",
            "//span[contains(text(), 'Followers')]/..//span[1]"
        ]
        
        for selector in follower_count_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for element in elements:
                    text = element.text.strip()
                    # Check if it's a number (could be formatted like "1.2K", "278", etc.)
                    if text and (text.isdigit() or any(char in text for char in ['K', 'M', 'k', 'm', '.', ','])):
                        print(f"Found follower count: {text}")
                        return text
            except Exception as e:
                continue
        
        print("Could not find follower count")
        return None
        
    except Exception as e:
        print(f"Error getting follower count: {e}")
        return None

def parse_follower_count(count_text):
    """
    Convert follower count text like '1.2K', '278', '1M' to actual numbers
    """
    if not count_text:
        return 0
    
    # Remove commas and spaces
    count_text = count_text.replace(',', '').replace(' ', '').upper()
    
    try:
        # Handle K (thousands)
        if 'K' in count_text:
            number = float(count_text.replace('K', ''))
            return int(number * 1000)
        
        # Handle M (millions)
        elif 'M' in count_text:
            number = float(count_text.replace('M', ''))
            return int(number * 1000000)
        
        # Handle B (billions)
        elif 'B' in count_text:
            number = float(count_text.replace('B', ''))
            return int(number * 1000000000)
        
        # Plain number
        else:
            return int(count_text)
            
    except ValueError:
        return 0

def is_valid_x_username(username):
    """Check if a string is a valid X (Twitter) username format"""
    if not username or len(username) < 1 or len(username) > 15:
        return False
    
    # X usernames can only contain letters, numbers, and underscores
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False
    
    # Filter out common X system/navigation pages
    system_pages = {
        'tos', 'privacy', 'help', 'about', 'support', 'business', 'developers',
        'download', 'blog', 'status', 'accessibility', 'embed', 'jobs',
        'settings', 'notifications', 'messages', 'bookmarks', 'lists',
        'moments', 'explore', 'search', 'home', 'profile', 'compose',
        'intent', 'share', 'logout', 'login', 'signup', 'welcome'
    }
    
    if username.lower() in system_pages:
        return False
    
    # Filter out numeric-only usernames that are likely system IDs
    if username.isdigit() and len(username) >= 8:
        return False
    
    return True

def scrape_x_followers(driver, username, limit=50, auto_login=True):
    """
    Scrape followers of a given X (Twitter) username based on inspected HTML structure.
    """
    followers = []
    username = username.lstrip('@')
    
    try:
        # First, attempt login if auto_login is enabled
        if auto_login:
            login_success = login_to_x(driver)
            if not login_success:
                print("Login failed, proceeding without login (results may be limited)")
        
        # First, get the follower count from profile
        follower_count = get_x_follower_count(driver, username)
        if follower_count:
            print(f"Profile shows {follower_count} total followers")
        
        # Go to the followers page
        url = f"https://x.com/{username}/followers"
        print(f"Navigating to followers page: {url}")
        driver.get(url)
        
        wait = WebDriverWait(driver, 20)
        time.sleep(5)
        
        # Check if we need to log in first
        login_indicators = driver.find_elements(By.XPATH, "//span[contains(text(), 'Sign in')]")
        if login_indicators and not auto_login:
            print("Login required to view followers")
            return followers
        
        # Check if account is private or doesn't exist
        error_selectors = [
            "//span[contains(text(), \"This account doesn't exist\")]",
            "//span[contains(text(), 'User not found')]",
            "//span[contains(text(), 'These Tweets are protected')]",
            "//span[contains(text(), 'This account owner limits who can view')]",
            "//span[contains(text(), 'Something went wrong')]"
        ]
        
        for selector in error_selectors:
            if driver.find_elements(By.XPATH, selector):
                print("Account issue detected")
                return followers
        
        print("Profile page loaded, looking for followers...")
        
        scroll_attempts = 0
        max_scrolls = 15
        last_follower_count = 0
        no_progress_count = 0
        
        while len(followers) < limit and scroll_attempts < max_scrolls:
            time.sleep(random.uniform(3, 5))
            
            current_batch = []
            
            # Strategy 1: Use the exact structure you found - look for profile links in follower containers
            try:
                # Based on your HTML: look for links with href="/username" pattern in follower containers
                profile_links = driver.find_elements(By.XPATH, "//a[@role='link'][starts-with(@href, '/') and not(contains(@href, '/status')) and not(contains(@href, '/photo')) and not(contains(@href, '/followers')) and not(contains(@href, '/following'))]")
                
                print(f"Found {len(profile_links)} potential profile links")
                
                for link in profile_links:
                    try:
                        href = link.get_attribute("href")
                        if href and href.startswith('/'):
                            # Extract username from URL like "/gertrude_emch_"
                            handle = href.strip('/').split('/')[0]
                            
                            # Validate username using the improved validation
                            if (handle and 
                                handle != username and 
                                is_valid_x_username(handle) and
                                handle not in followers):
                                
                                current_batch.append(handle)
                                
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"Profile links strategy failed: {e}")
            
            # Strategy 2: Look for @username spans (based on your HTML showing @gertrude_emch_)
            if len(current_batch) < 5:  # If we didn't find many, try this method too
                try:
                    # Look for spans containing @username pattern
                    username_spans = driver.find_elements(By.XPATH, "//span[starts-with(text(), '@')]")
                    
                    for span in username_spans:
                        try:
                            text = span.text.strip()
                            if text.startswith('@') and len(text) > 1:
                                handle = text[1:]  # Remove @ symbol
                                
                                if (handle and 
                                    handle != username and 
                                    is_valid_x_username(handle) and
                                    handle not in followers and
                                    handle not in current_batch):
                                    
                                    current_batch.append(handle)
                                    
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"Username spans strategy failed: {e}")
            
            # Strategy 3: Look for Follow buttons and trace back to username
            if len(current_batch) < 3:  # Last resort method
                try:
                    # Based on your HTML: data-testid contains user ID and "follow"
                    follow_buttons = driver.find_elements(By.XPATH, "//button[contains(@data-testid, 'follow')]")
                    
                    for button in follow_buttons:
                        try:
                            # Get the aria-label which should contain username
                            aria_label = button.get_attribute("aria-label")
                            if aria_label and "Follow @" in aria_label:
                                # Extract username from "Follow @username"
                                handle = aria_label.replace("Follow @", "").strip()
                                
                                if (handle and 
                                    handle != username and 
                                    is_valid_x_username(handle) and
                                    handle not in followers and
                                    handle not in current_batch):
                                    
                                    current_batch.append(handle)
                                    
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"Follow buttons strategy failed: {e}")
            
            # Remove duplicates and add to followers list
            unique_batch = list(dict.fromkeys(current_batch))
            
            new_followers_this_round = 0
            for handle in unique_batch:
                if handle not in followers:
                    followers.append(handle)
                    new_followers_this_round += 1
                    print(f"Found follower {len(followers)}: @{handle}")
                    
                    if len(followers) >= limit:
                        break
            
            # Check progress
            if new_followers_this_round == 0:
                no_progress_count += 1
                print(f"No new followers this round (attempt {no_progress_count}/4)")
                if no_progress_count >= 4:
                    print("No progress after 4 attempts, stopping...")
                    break
            else:
                no_progress_count = 0
                last_follower_count = len(followers)
            
            # Scroll down with improved method
            try:
                # Get current scroll position
                current_scroll = driver.execute_script("return window.pageYOffset;")
                
                # Scroll down in steps
                driver.execute_script("window.scrollBy(0, 800);")
                time.sleep(2)
                
                # Additional scroll to trigger loading
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
                
                # Check if actually scrolled
                new_scroll = driver.execute_script("return window.pageYOffset;")
                if new_scroll == current_scroll:
                    print("Page appears to be at bottom")
                    # Try alternative scroll method
                    ActionChains(driver).send_keys(" ").perform()
                    time.sleep(2)
                
            except Exception as e:
                print(f"Scroll error: {e}")
            
            scroll_attempts += 1
            print(f"Scroll {scroll_attempts}/{max_scrolls}, Followers found: {len(followers)}")
        
        print(f"Final result: Found {len(followers)} followers for @{username}")
        
        # If no real followers found, it might require login
        if len(followers) == 0:
            if auto_login:
                print("No followers found - account may be private or have no followers")
            else:
                print("No followers found - this might require login to view followers list")
        
    except WebDriverException as e:
        print(f"WebDriver error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    return followers