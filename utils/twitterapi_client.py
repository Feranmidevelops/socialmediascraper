import os
import requests
import time
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class TwitterAPIClient:
    """
    TwitterAPI.io client for accessing Twitter follower data
    Updated to use correct TwitterAPI.io endpoints
    """
    
    def __init__(self):
        # TwitterAPI.io uses your API Key as the token
        self.api_token = os.getenv("TWITTERAPI_TOKEN") or os.getenv("TWITTERAPI_KEY")
        if not self.api_token:
            raise ValueError("TWITTERAPI_TOKEN (or TWITTERAPI_KEY) not found in environment variables")
        
        self.base_url = "https://api.twitterapi.io/twitter"
        # TwitterAPI.io uses x-api-key header
        self.headers = {
            "x-api-key": self.api_token,
            "Content-Type": "application/json"
        }
    
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """
        Get user information by username using TwitterAPI.io format
        Note: TwitterAPI.io might not have a direct user lookup endpoint
        This method tests connectivity with a followers request
        """
        username = username.lstrip('@')
        # Test with followers endpoint since that's what we know exists
        url = f"{self.base_url}/user/followings"
        params = {"userName": username, "limit": 1}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            # If successful, create a mock user data structure
            if data and not data.get('error'):
                return {
                    'data': {
                        'id': f'user_{username}',  # Mock ID
                        'username': username,
                        'public_metrics': {
                            'followers_count': data.get('total_count', 0)
                        }
                    }
                }
            return None
        except requests.exceptions.RequestException as e:
            print(f"Error fetching user data for @{username}: {e}")
            return None
    
    def get_followers(self, username: str, limit: int = 100, cursor: Optional[str] = None) -> Dict:
        """
        Get followers using TwitterAPI.io format
        TwitterAPI.io uses userName parameter, not user_id
        """
        url = f"{self.base_url}/user/followers"
        params = {
            "userName": username,
            "limit": min(limit, 1000)
        }
        
        # Add cursor if provided for pagination
        if cursor:
            params["cursor"] = cursor
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching followers: {e}")
            return {}
    
    def get_followers_by_username(self, username: str, limit: int = None) -> List[str]:
        """
        Get followers for a username using TwitterAPI.io endpoints
        
        Args:
            username: Twitter username (without @)
            limit: Maximum number of followers to fetch
        
        Returns:
            List of follower usernames (with @ prefix to match existing format)
        """
        username = username.lstrip('@')
        print(f"Starting to scrape X followers for @{username} via TwitterAPI.io")
        
        # Set reasonable default limit
        if limit is None:
            limit = 200
        
        all_followers = []
        cursor = None
        fetched_count = 0
        
        while fetched_count < limit:
            # Calculate how many to fetch in this batch
            batch_limit = min(1000, limit - fetched_count)
            
            followers_data = self.get_followers(username, batch_limit, cursor)
            
            if not followers_data:
                print(f"Could not fetch followers for @{username}")
                break
            
            # Handle different possible response formats
            if followers_data.get('code') == 0:
                # TwitterAPI.io format with code: 0 for success
                users = followers_data.get('data', {}).get('users', []) or followers_data.get('users', [])
            elif followers_data.get('error'):
                # Error response
                print(f"API Error: {followers_data.get('error')}")
                break
            else:
                # Try to find users in different possible locations
                users = followers_data.get('users', []) or followers_data.get('data', [])
            
            if not users:
                print("No more followers found")
                break
            
            print(f"Fetched {len(users)} followers in this batch")
            
            # Convert to username format matching your existing code
            for user in users:
                # Try different username fields based on the actual API response
                username_field = (user.get('userName') or 
                                user.get('screen_name') or 
                                user.get('username') or 
                                user.get('name', ''))
                
                if username_field:
                    # Clean the username and add @ prefix
                    clean_username = username_field.replace('@', '').strip()
                    if clean_username and clean_username not in [f.lstrip('@') for f in all_followers]:
                        all_followers.append(f"@{clean_username}")
                        fetched_count += 1
                        
                        if fetched_count >= limit:
                            break
            
            # Check for pagination - try different cursor field names
            if not followers_data.get('has_next_page', False) and not followers_data.get('hasMore', False):
                print("No more pages available")
                break
            
            cursor = (followers_data.get('next_cursor') or 
                     followers_data.get('nextCursor') or
                     followers_data.get('cursor'))
            
            if not cursor:
                print("No next cursor found")
                break
            
            # Rate limiting - be respectful
            time.sleep(0.5)
        
        print(f"Scraping completed! Found {len(all_followers)} followers")
        return all_followers
    
    def check_api_status(self) -> Dict:
        """
        Check if API is working by testing with a simple request
        """
        try:
            # Test with a small followers request for a known account
            test_data = self.get_followers("elonmusk", limit=1)
            
            if test_data and not test_data.get('error'):
                return {
                    'status': 'connected',
                    'message': 'TwitterAPI.io connection successful',
                    'credits_remaining': 'Check dashboard for usage'
                }
            elif test_data.get('error'):
                return {
                    'status': 'error',
                    'message': f'API error: {test_data["error"]}'
                }
            else:
                return {
                    'status': 'error',
                    'message': 'API request failed - check your token'
                }
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Connection failed: {str(e)}'
            }