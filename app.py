from flask import Flask, render_template, request, redirect, url_for, jsonify
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# First, let's create a simple test to check if your API key is even loaded
@app.route("/api/test")
def test_api():
    """Test endpoint to verify TwitterAPI.io connection with detailed debugging"""
    try:
        # Check if environment variables are loaded
        api_token = os.getenv("TWITTERAPI_TOKEN") or os.getenv("TWITTERAPI_KEY")
        
        if not api_token:
            return jsonify({
                'status': 'error',
                'message': 'No API token found in environment variables',
                'debug': {
                    'TWITTERAPI_TOKEN': bool(os.getenv("TWITTERAPI_TOKEN")),
                    'TWITTERAPI_KEY': bool(os.getenv("TWITTERAPI_KEY")),
                    'available_env_vars': [key for key in os.environ.keys() if 'TWITTER' in key.upper()]
                }
            })
        
        # Show first/last few characters of token for verification (not the full token for security)
        token_preview = f"{api_token[:4]}...{api_token[-4:]}" if len(api_token) > 8 else "token_too_short"
        
        # Try to import and use the TwitterAPI client
        try:
            from utils.twitterapi_client import TwitterAPIClient
            client = TwitterAPIClient()
            status = client.check_api_status()
            return jsonify(status)
        except ImportError as e:
            return jsonify({
                'status': 'error',
                'message': f'Failed to import TwitterAPI client: {str(e)}',
                'debug': {
                    'token_found': True,
                    'token_preview': token_preview,
                    'import_error': str(e)
                }
            })
        except Exception as e:
            return jsonify({
                'status': 'error',
                'message': f'TwitterAPI client error: {str(e)}',
                'debug': {
                    'token_found': True,
                    'token_preview': token_preview,
                    'client_error': str(e)
                }
            })
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Unexpected error: {str(e)}',
            'debug': {
                'error_type': type(e).__name__,
                'error_details': str(e)
            }
        })

# Simple environment check endpoint
@app.route("/api/env-check")
def env_check():
    """Check environment variables"""
    return jsonify({
        'env_file_exists': os.path.exists('.env'),
        'has_twitterapi_token': bool(os.getenv("TWITTERAPI_TOKEN")),
        'has_twitterapi_key': bool(os.getenv("TWITTERAPI_KEY")),
        'python_dotenv_loaded': 'dotenv' in globals(),
        'current_directory': os.getcwd(),
        'twitter_env_vars': {key: 'SET' for key in os.environ.keys() if 'TWITTER' in key.upper()}
    })

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        platform = request.form.get("platform")
        username = request.form.get("username")
        scraping_method = request.form.get("scraping_method", "webscraping")  # Default to webscraping now
        return redirect(url_for("results", platform=platform, username=username, page=1, method=scraping_method))
    return render_template("home.html")

@app.route("/results")
def results():
    platform = request.args.get("platform")
    username = request.args.get("username")
    page = int(request.args.get("page", 1))
    scraping_method = request.args.get("method", "webscraping")  # Default to webscraping
    per_page = 20

    followers = []
    error_message = None
    
    try:
        print(f"Starting to scrape {platform} followers for @{username} using {scraping_method}")
        
        if platform == "x":
            if scraping_method == "api":
                try:
                    # Check if we can import the client
                    from utils.twitterapi_client import TwitterAPIClient
                    api_client = TwitterAPIClient()
                    
                    # Test API connection first
                    status = api_client.check_api_status()
                    if status['status'] == 'rate_limited':
                        error_message = "TwitterAPI.io rate limit exceeded. Please wait a few minutes before trying again, or check your account dashboard for quota information."
                    elif status['status'] != 'connected':
                        print(f"API connection failed: {status['message']}")
                        error_message = f"TwitterAPI.io error: {status['message']}"
                        if "Payment Required" in status['message'] or "402" in status['message']:
                            error_message += " Your account needs a payment method or has exceeded free tier."
                    else:
                        # Get followers via API
                        followers = api_client.get_followers_by_username(username, limit=200)
                        
                        if not followers:
                            # Check if it was a rate limiting issue
                            test_response = api_client.get_followers(username, limit=1)
                            if test_response.get('error') == 'rate_limited':
                                error_message = "TwitterAPI.io rate limit exceeded during scraping. Please wait before trying again."
                        
                except ImportError as e:
                    error_message = f"Cannot import TwitterAPI client. Make sure utils/twitterapi_client.py exists. Error: {str(e)}"
                    print(error_message)
                except Exception as api_error:
                    print(f"API method failed: {api_error}")
                    if "429" in str(api_error) or "Too Many Requests" in str(api_error):
                        error_message = "TwitterAPI.io rate limit exceeded. Please wait before making more requests."
                    elif "402" in str(api_error) or "Payment Required" in str(api_error):
                        error_message = "TwitterAPI.io requires payment. Please add a payment method to your account."
                    else:
                        error_message = f"API Error: {str(api_error)}"
            
            elif scraping_method == "webscraping":
                # Enhanced web scraping with auto-login
                try:
                    from utils.driver_setup import create_driver
                    from x_scraper.scrape_followers_x import scrape_x_followers
                    
                    driver = create_driver(headless=False)
                    try:
                        # Check if user wants to login - get from the original form data
                        # Since this is a GET request to /results, we need to check if login was enabled
                        # We'll default to auto-login since X requires it for most accounts now
                        auto_login = True  # Enable by default since X requires login for most followers
                        print(f"Auto-login enabled: {auto_login}")
                        
                        followers = scrape_x_followers(driver, username, limit=100, auto_login=auto_login)
                        
                        if not followers and auto_login:
                            error_message = "No followers found. Account may be private, have no followers, or login failed."
                        elif not followers:
                            error_message = "No followers found. Try enabling login option - X requires login for most accounts."
                            
                    finally:
                        print("Keeping browser open for 10 seconds for debugging...")
                        time.sleep(10)
                        driver.quit()
                        print("Browser closed successfully")
                except Exception as scrape_error:
                    print(f"Web scraping failed: {scrape_error}")
                    error_message = f"Web scraping failed: {str(scrape_error)}"
        
        elif platform == "instagram":
            # Instagram web scraping
            try:
                from utils.driver_setup import create_driver
                from insta_scraper.scrape_followers_insta import scrape_insta_followers
                
                driver = create_driver(headless=False)
                try:
                    followers = scrape_insta_followers(driver, username, limit=50)
                finally:
                    print("Keeping browser open for 10 seconds for debugging...")
                    time.sleep(10)
                    driver.quit()
                    print("Browser closed successfully")
            except Exception as e:
                print(f"Error scraping Instagram: {e}")
                error_message = f"Instagram scraping failed: {str(e)}"
        else:
            error_message = f"Unknown platform: {platform}"
            
    except Exception as e:
        print(f"Error in results route: {e}")
        error_message = str(e)
        import traceback
        traceback.print_exc()

    total_followers = len(followers)
    start = (page - 1) * per_page
    end = start + per_page
    followers_page = followers[start:end]
    total_pages = (total_followers // per_page) + (1 if total_followers % per_page != 0 else 0)

    return render_template(
        "results.html",
        platform=platform,
        username=username,
        total_followers=total_followers,
        followers=followers_page,
        page=page,
        total_pages=total_pages,
        scraping_method=scraping_method,
        error_message=error_message
    )

if __name__ == "__main__":
    # Detailed startup checks
    print("=== STARTUP DIAGNOSTICS ===")
    print(f"Current directory: {os.getcwd()}")
    print(f".env file exists: {os.path.exists('.env')}")
    print(f"TwitterAPI token loaded: {bool(os.getenv('TWITTERAPI_TOKEN') or os.getenv('TWITTERAPI_KEY'))}")
    print(f"X login credentials loaded: {bool(os.getenv('X_USERNAME') and os.getenv('X_PASSWORD'))}")
    
    # Check if utils/twitterapi_client.py exists
    client_file_exists = os.path.exists('utils/twitterapi_client.py')
    print(f"TwitterAPI client file exists: {client_file_exists}")
    
    # Check if x_scraper exists
    scraper_file_exists = os.path.exists('x_scraper/scrape_followers_x.py')
    print(f"X scraper file exists: {scraper_file_exists}")
    
    if not client_file_exists:
        print("WARNING: utils/twitterapi_client.py not found!")
        print("Create this file with the TwitterAPIClient class code")
    
    if not scraper_file_exists:
        print("WARNING: x_scraper/scrape_followers_x.py not found!")
        print("Make sure the X scraper with auto-login is in the correct location")
    
    print("=== STARTING FLASK APP ===")
    app.run(debug=True)