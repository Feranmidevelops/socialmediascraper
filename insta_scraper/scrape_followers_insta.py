import time
import random
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from selenium.webdriver.common.action_chains import ActionChains

def is_valid_instagram_username(username):
    """Check if a string is a valid Instagram username format"""
    if not username or len(username) < 1 or len(username) > 30:
        return False
    
    # Instagram usernames can only contain letters, numbers, periods, and underscores
    if not re.match(r'^[a-zA-Z0-9._]+$', username):
        return False
    
    # Filter out common Instagram system/navigation pages
    system_pages = {
        'about', 'blog', 'careers', 'help', 'terms', 'privacy', 'safety',
        'locations', 'lite', 'developers', 'support', 'press', 'api',
        'reset', 'accounts', 'explore', 'direct', 'stories', 'reels',
        'tv', 'shop', 'create', 'www', 'business', 'creator'
    }
    
    if username.lower() in system_pages:
        return False
    
    # Filter out URLs or domain-like strings
    if '.' in username and any(domain in username.lower() for domain in ['instagram.com', '.com', '.net', '.org']):
        return False
    
    return True

def scrape_insta_followers(driver, username, limit=50):
    """
    Scrape followers of a given Instagram username.
    """
    followers = []
    username = username.lstrip('@')
    
    try:
        # Go to profile page first
        profile_url = f"https://www.instagram.com/{username}/"
        print(f"🔍 Navigating to: {profile_url}")
        driver.get(profile_url)
        
        wait = WebDriverWait(driver, 20)
        time.sleep(5)
        
        # Check if profile exists
        if "Sorry, this page isn't available" in driver.page_source:
            print(f"❌ Profile @{username} doesn't exist")
            return followers
        
        # Check if login is required
        if "Log in" in driver.title or "login" in driver.current_url.lower():
            print("⚠️ Login required to view Instagram content")
            return followers
        
        print("✅ Profile page loaded, looking for followers link...")
        
        # Find followers link with improved selectors
        followers_link = None
        
        # Try to find the followers link using the follower count
        try:
            # Look for elements containing "followers" text
            follower_elements = driver.find_elements(By.XPATH, "//a[contains(@href, '/followers/')]")
            
            for element in follower_elements:
                if element.is_displayed() and element.is_enabled():
                    followers_link = element
                    print("✅ Found followers link")
                    break
                    
        except Exception:
            pass
        
        # Alternative method: look for the followers count and its parent link
        if not followers_link:
            try:
                # Find span containing "followers" and traverse up to find the link
                follower_spans = driver.find_elements(By.XPATH, "//span[contains(text(), 'followers')]")
                for span in follower_spans:
                    parent = span
                    # Traverse up the DOM to find a clickable link
                    for _ in range(5):  # Check up to 5 levels up
                        parent = parent.find_element(By.XPATH, "..")
                        if parent.tag_name == 'a':
                            followers_link = parent
                            print("✅ Found followers link via span traversal")
                            break
                    if followers_link:
                        break
            except Exception:
                pass
        
        if not followers_link:
            print("❌ Could not find followers link - account may be private or page structure changed")
            return followers
        
        # Click followers link
        try:
            driver.execute_script("arguments[0].click();", followers_link)
            print("✅ Clicked followers link")
            time.sleep(5)
        except Exception as e:
            print(f"❌ Could not click followers link: {e}")
            return followers
        
        # Wait for followers modal/page to load
        modal_loaded = False
        modal_selectors = [
            "//div[@role='dialog']",
            "//div[contains(@class, '_aano')]",  # Instagram modal class
            "//div[contains(@style, 'position: fixed')]"
        ]
        
        for selector in modal_selectors:
            try:
                wait.until(EC.presence_of_element_located((By.XPATH, selector)))
                print(f"✅ Followers modal loaded")
                modal_loaded = True
                break
            except TimeoutException:
                continue
        
        if not modal_loaded:
            print("❌ Followers modal did not load")
            return followers
        
        # Find scrollable container in modal
        scroll_container = None
        try:
            scroll_container = driver.find_element(By.XPATH, "//div[@role='dialog']")
        except:
            try:
                scroll_container = driver.find_element(By.XPATH, "//div[contains(@class, '_aano')]")
            except:
                pass
        
        scroll_attempts = 0
        max_scrolls = 15
        last_follower_count = 0
        no_progress_count = 0
        
        while len(followers) < limit and scroll_attempts < max_scrolls:
            time.sleep(random.uniform(2, 4))
            
            # Improved follower detection strategies
            current_batch = []
            
            # Strategy 1: Look for profile links in the modal with better filtering
            try:
                if scroll_container:
                    # Find all links within the modal
                    modal_links = scroll_container.find_elements(By.XPATH, ".//a[contains(@href, '/') and not(contains(@href, '/p/')) and not(contains(@href, '/reel/'))]")
                else:
                    modal_links = driver.find_elements(By.XPATH, "//div[@role='dialog']//a[contains(@href, '/') and not(contains(@href, '/p/')) and not(contains(@href, '/reel/'))]")
                
                print(f"📋 Found {len(modal_links)} potential profile links")
                
                for link in modal_links:
                    try:
                        href = link.get_attribute("href")
                        if href and ("instagram.com/" in href or href.startswith("/")):
                            # Extract username from URL
                            if href.startswith("/"):
                                # Relative URL like "/username/"
                                handle = href.strip("/").split("/")[0]
                            else:
                                # Full URL like "https://instagram.com/username/"
                                parts = href.rstrip("/").split("/")
                                handle = parts[-1]
                            
                            # Use improved validation
                            if (handle and 
                                handle != username and 
                                is_valid_instagram_username(handle) and
                                handle not in followers):
                                
                                current_batch.append(handle)
                                
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"⚠️ Modal link strategy failed: {e}")
            
            # Strategy 2: Look for username text patterns
            if not current_batch:
                try:
                    # Find spans that might contain usernames
                    username_spans = driver.find_elements(By.XPATH, "//div[@role='dialog']//span[contains(@class, '_ap3a') or contains(@class, '_aacl')]")
                    
                    for span in username_spans:
                        try:
                            text = span.text.strip()
                            if text and not text.startswith('@') and is_valid_instagram_username(text):
                                if text != username and text not in followers:
                                    current_batch.append(text)
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"⚠️ Username span strategy failed: {e}")
            
            # Remove duplicates and add to followers list
            unique_batch = list(dict.fromkeys(current_batch))  # Preserve order while removing duplicates
            
            new_followers_this_round = 0
            for handle in unique_batch:
                if handle not in followers:
                    followers.append(handle)
                    new_followers_this_round += 1
                    print(f"✅ Found follower {len(followers)}: @{handle}")
                    
                    if len(followers) >= limit:
                        break
            
            # Check progress
            if new_followers_this_round == 0:
                no_progress_count += 1
                print(f"⏸️ No new followers this round (attempt {no_progress_count}/3)")
                if no_progress_count >= 3:
                    print("⏹️ No progress after 3 attempts, stopping...")
                    break
            else:
                no_progress_count = 0
                last_follower_count = len(followers)
            
            # Scroll within modal
            try:
                if scroll_container:
                    # Scroll within the modal container
                    driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
                    print("📜 Scrolled within modal")
                else:
                    # Fallback: scroll the page
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    print("📜 Scrolled page")
                
                time.sleep(random.uniform(2, 4))
                
            except Exception as e:
                print(f"⚠️ Scroll error: {e}")
            
            scroll_attempts += 1
            print(f"📊 Scroll {scroll_attempts}/{max_scrolls}, Total followers: {len(followers)}")
        
        print(f"🎯 Final result: Found {len(followers)} followers for @{username}")
        
        # If no followers found, try to get follower count from profile stats
        if len(followers) == 0:
            try:
                driver.get(f"https://www.instagram.com/{username}/")
                time.sleep(3)
                
                # Look for follower count in profile
                count_elements = driver.find_elements(By.XPATH, "//span[contains(text(), 'followers')]")
                for elem in count_elements:
                    text = elem.text
                    print(f"📊 Profile shows: {text}")
                    
            except Exception:
                pass
        
    except Exception as e:
        print(f"❌ Error in scrape_insta_followers: {e}")
        import traceback
        traceback.print_exc()
    
    return followers