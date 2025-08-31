import time
import random
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from selenium.webdriver.common.action_chains import ActionChains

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

def scrape_x_followers(driver, username, limit=50):
    """
    Scrape followers of a given X (Twitter) username.
    """
    followers = []
    username = username.lstrip('@')
    
    try:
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
        if login_indicators:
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
            time.sleep(random.uniform(3, 5))  # Longer delays to avoid detection
            
            current_batch = []
            
            # Strategy 1: Look for UserCell elements (primary method)
            try:
                user_cells = driver.find_elements(By.XPATH, "//div[@data-testid='UserCell']")
                print(f"Found {len(user_cells)} UserCell elements")
                
                for cell in user_cells:
                    try:
                        # Look for the main profile link in the cell
                        # This should be the user's display name link
                        profile_links = cell.find_elements(By.XPATH, ".//a[contains(@href, '/') and not(contains(@href, '/status')) and not(contains(@href, '/photo')) and not(contains(@href, '/followers')) and not(contains(@href, '/following'))]")
                        
                        for link in profile_links:
                            href = link.get_attribute("href")
                            if href:
                                # Extract username from URL
                                if href.startswith('/'):
                                    handle = href.strip('/').split('/')[0]
                                elif 'x.com/' in href:
                                    parts = href.rstrip('/').split('/')
                                    handle = parts[-1]
                                else:
                                    continue
                                
                                # Validate username
                                if (handle and 
                                    handle != username and 
                                    is_valid_x_username(handle) and
                                    handle not in followers):
                                    
                                    current_batch.append(handle)
                                    break  # Only take first valid username per cell
                                    
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"UserCell strategy failed: {e}")
            
            # Strategy 2: Look for user links using data attributes (backup method)
            if not current_batch:
                try:
                    # Look for elements with user-related data attributes
                    user_elements = driver.find_elements(By.XPATH, "//div[contains(@data-testid, 'User') or contains(@aria-label, 'Follow')]")
                    
                    for element in user_elements:
                        try:
                            links = element.find_elements(By.TAG_NAME, "a")
                            for link in links:
                                href = link.get_attribute("href")
                                if href and 'x.com/' in href:
                                    parts = href.split('/')
                                    if len(parts) >= 4:
                                        handle = parts[-1] or parts[-2]
                                        
                                        if (handle and 
                                            handle != username and 
                                            is_valid_x_username(handle) and
                                            handle not in followers):
                                            
                                            current_batch.append(handle)
                                            break
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"Backup strategy failed: {e}")
            
            # Strategy 3: Look for @username patterns in text (last resort)
            if not current_batch:
                try:
                    # Find elements containing @username patterns
                    at_mentions = driver.find_elements(By.XPATH, "//span[starts-with(text(), '@')]")
                    
                    for mention in at_mentions:
                        try:
                            text = mention.text.strip()
                            if text.startswith('@') and len(text) > 1:
                                handle = text[1:]
                                if (handle and 
                                    handle != username and 
                                    is_valid_x_username(handle) and
                                    handle not in followers):
                                    
                                    current_batch.append(handle)
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"@mention strategy failed: {e}")
            
            # Add new unique followers
            new_followers_this_round = 0
            for handle in list(dict.fromkeys(current_batch)):  # Remove duplicates
                if handle not in followers:
                    followers.append(handle)
                    new_followers_this_round += 1
                    print(f"Found follower {len(followers)}: @{handle}")
                    
                    if len(followers) >= limit:
                        break
            
            # Check progress
            if new_followers_this_round == 0:
                no_progress_count += 1
                print(f"No new followers this round (attempt {no_progress_count}/3)")
                if no_progress_count >= 3:
                    print("No progress after 3 attempts, checking if we need login...")
                    
                    # Check if we've hit a login wall
                    if driver.find_elements(By.XPATH, "//span[contains(text(), 'Sign up')]") or driver.find_elements(By.XPATH, "//span[contains(text(), 'Log in')]"):
                        print("Hit login requirement, stopping...")
                        break
                    
                    # If still no progress, try one more aggressive scroll
                    try:
                        driver.execute_script("window.scrollTo(0, document.body.scrollHeight * 2);")
                        time.sleep(3)
                        continue
                    except:
                        break
            else:
                no_progress_count = 0
                last_follower_count = len(followers)
            
            # Scroll down with improved method
            try:
                # Get current scroll position
                current_scroll = driver.execute_script("return window.pageYOffset;")
                
                # Scroll down
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                
                # Check if actually scrolled
                new_scroll = driver.execute_script("return window.pageYOffset;")
                if new_scroll == current_scroll:
                    print("Page appears to be at bottom")
                    # Try alternative scroll method
                    ActionChains(driver).send_keys(" ").perform()
                    time.sleep(1)
                
            except Exception as e:
                print(f"Scroll error: {e}")
            
            scroll_attempts += 1
            print(f"Scroll {scroll_attempts}/{max_scrolls}, Followers found: {len(followers)}")
        
        print(f"Final result: Found {len(followers)} followers for @{username}")
        
        # If no real followers found, it might require login
        if len(followers) == 0:
            print("No followers found - this might require login to view followers list")
        
    except WebDriverException as e:
        print(f"WebDriver error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    return followers