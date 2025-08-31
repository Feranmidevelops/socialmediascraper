from flask import Flask, render_template, request, redirect, url_for
import time
from utils.driver_setup import create_driver
from x_scraper.scrape_followers_x import scrape_x_followers
from insta_scraper.scrape_followers_insta import scrape_insta_followers

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        platform = request.form.get("platform")
        username = request.form.get("username")
        return redirect(url_for("results", platform=platform, username=username, page=1))
    return render_template("home.html")

@app.route("/results")
def results():
    platform = request.args.get("platform")
    username = request.args.get("username")
    page = int(request.args.get("page", 1))  # default page = 1
    per_page = 20  # number of followers per page

    driver = create_driver(headless=False)

    try:
        print(f"🚀 Starting to scrape {platform} followers for @{username}")
        
        if platform == "x":
            followers = scrape_x_followers(driver, username, limit=50)  # Reduced for testing
        elif platform == "instagram":
            followers = scrape_insta_followers(driver, username, limit=50)  # Reduced for testing
        else:
            followers = []
            print(f"❌ Unknown platform: {platform}")
        
        print(f"📊 Scraping completed! Found {len(followers)} followers")
        print(f"👥 Followers list: {followers[:10]}")  # Show first 10 for debugging
        
    except Exception as e:
        print(f"❌ Error scraping {platform}: {e}")
        import traceback
        traceback.print_exc()
        followers = []
    finally:
        try:
            print("🔄 Keeping browser open for 10 seconds for debugging...")
            time.sleep(10)  # Keep browser open longer to see what's happening
            driver.quit()
            print("✅ Browser closed successfully")
        except Exception as e:
            print(f"⚠️ Error closing browser: {e}")

    total_followers = len(followers)

    # Pagination slicing
    start = (page - 1) * per_page
    end = start + per_page
    followers_page = followers[start:end]

    # Calculate total pages
    total_pages = (total_followers // per_page) + (1 if total_followers % per_page != 0 else 0)

    return render_template(
        "results.html",  # Fixed template name
        platform=platform,
        username=username,
        total_followers=total_followers,
        followers=followers_page,
        page=page,
        total_pages=total_pages
    )

if __name__ == "__main__":
    app.run(debug=True)