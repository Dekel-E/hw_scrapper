import time
import random
import json
from playwright.sync_api import sync_playwright
from helper_methods import get_dates, random_delay, simulate_human_mouse
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
import os
from tqdm import tqdm
import pandas as pd
from transformers import pipeline

# Load user agents
with open('user_agents.json') as f:
    USER_AGENTS = json.load(f)

# Initialize sentiment analysis pipeline
sentiment_pipeline = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

def visit_agoda_homepage(p, context=None):
    """Start browser and go to Agoda homepage"""
    # Randomly choose a browser
    browser_name = random.choice(["firefox"])
    print(f"Using browser: {browser_name}")
    # Pick a random user agent for the selected browser
    user_agent = random.choice(USER_AGENTS[browser_name])
    user_agent = USER_AGENTS[browser_name][0]
    print(f"Using user agent: {user_agent}")
    # Launch the chosen browser in headless mode
    browser = getattr(p, browser_name).launch(headless=True, args=["--disable-images", "--disable-css"])
    
    # Reuse context if provided, otherwise create a new one
    if context is None:
        context = browser.new_context(
            user_agent=user_agent,
            viewport={'width': 1280, 'height': 800},
            locale='en-US',
            ignore_https_errors=True
        )
    
    # Disable WebDriver flag to bypass bot detection
    context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    # Open a new page in the context
    page = context.new_page()
    # Navigate to Agoda homepage
    page.goto("https://www.agoda.com/", wait_until="domcontentloaded", timeout=15000)
    random_delay(0.5, 1)
    # Mimic a small scroll to emulate human behavior
    page.evaluate("window.scrollBy(0, window.innerHeight/8)")
    random_delay(0.3, 0.5)
    return page, context, browser

def search_agoda_homepage(page, city_name: str):
    """Search for hotels by city name and dates"""
    # Fill in the search field
    page.type("xpath=//*[@id='textInput']", city_name, delay=random.randint(30, 80))
    random_delay(0.5, 1)
    print(f"Entered city name: {city_name}")
    
    # Click at the top-left corner to dismiss the suggestions dropdown
    page.mouse.click(10, 10)
    random_delay(0.3, 0.5)
    print("Clicked to dismiss suggestions dropdown")
    
    # Get tomorrow and day after tomorrow's dates
    check_in_date, check_out_date = get_dates()
    
    # Click on check-in box to open the date picker
    page.click("xpath=//*[@id='check-in-box']")
    random_delay(0.5, 1)
    print(f"Clicked check-in box, selecting date: {check_in_date}")
    
    # Click on the check-in date
    page.click(f"xpath=//span[@data-selenium-date='{check_in_date}']")
    random_delay(0.5, 1)
    print(f"Selected check-in date: {check_in_date}")
    
    # Automatically selects check-out date after check-in
    page.click(f"xpath=//span[@data-selenium-date='{check_out_date}']")
    random_delay(0.5, 1)
    print(f"Selected check-out date: {check_out_date}")
    
    # Click at the top-left corner to dismiss the date picker
    page.mouse.click(10, 10)
    random_delay(0.3, 0.5)
    print("Clicked to dismiss date picker")
    
    # Simulate human mouse movement before clicking the search button
    simulate_human_mouse(page)
    page.click("xpath=//*[@id='Tabs-Container']/button//span[contains(text(),'SEARCH')]")
    random_delay(1, 2)
    print("Clicked search button...")

def apply_hotel_filter(page, min_price=None, max_price=None):
    """Apply price filters to search results"""
    # Wait for the filter section to be visible
    page.wait_for_selector('//*[@id="SideBarLocationFilters"]', timeout=8000)
    
    # Apply price filters if provided
    if min_price is not None:
        min_price_xpath = '//div[@id="SideBarLocationFilters"]//input[@id="price_box_0"][@aria-label="Minimum price filter"]'
        # Clear the existing value first (select all text and delete)
        page.click(min_price_xpath)
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        
        # Type the new minimum price
        page.type(min_price_xpath, str(min_price), delay=random.randint(30, 80))
        random_delay(0.3, 0.5)
        print(f"Set minimum price filter to {min_price}")
    
    if max_price is not None:
        max_price_xpath = '//div[@id="SideBarLocationFilters"]//input[@id="price_box_1"][@aria-label="Maximum price filter"]'
        # Clear the existing value first (select all text and delete)
        page.click(max_price_xpath)
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        
        # Type the new maximum price
        page.type(max_price_xpath, str(max_price), delay=random.randint(30, 80))
        random_delay(0.3, 0.5)
        print(f"Set maximum price filter to {max_price}")
    
    # Apply price filters by pressing Enter if either min or max was set
    if min_price is not None or max_price is not None:
        page.keyboard.press("Enter")
        random_delay(1, 2)
        print("Applied price filters")
        
        # Check if search results are empty after setting price filters
        no_results_xpath = "//*[@id='contentContainer']//p[contains(text(), \"We couldn't find any results that match your search criteria\")]"
        if page.is_visible(no_results_xpath, timeout=3000):
            print("No results found after setting price filters.")
            return False
    
    page.mouse.click(10, 10)
    random_delay(0.2, 0.3)
    
    return True

def analyze_sentiment(review_text):
    """Analyze sentiment of review text (POSITIVE or NEGATIVE)"""
    if review_text == "N/A":
        return "N/A"
    
    try:
        # Truncate review to 512 tokens (model limitation)
        truncated_review = review_text[:512]
        result = sentiment_pipeline(truncated_review)
        sentiment = result[0]['label']  # Returns 'POSITIVE' or 'NEGATIVE'
        return sentiment
    except Exception as e:
        return "N/A"
    
def fetch_latest_review(page, booking_url):
    """Fetch the latest user review from hotel detail page"""
    try:
        page.goto('https://www.agoda.com' + booking_url, wait_until="domcontentloaded", timeout=15000)
        random_delay(0.5, 1)
        
        # Wait for JavaScript to fully render
        page.wait_for_load_state("networkidle", timeout=10000)
        random_delay(0.5, 1)
        
        # Scroll down to make reviews visible
        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        random_delay(1, 2)
        
        # Find the first review comment body
        review_body = page.query_selector("div.Review-comment-body")
        
        if review_body:
            # Get the review title
            review_title = review_body.query_selector("h4[data-testid='review-title']")
            title_text = review_title.text_content().strip() if review_title else ""
            
            # Get the review content (it's in a p tag, not a div)
            review_content = review_body.query_selector("p.Review-comment-bodyText")
            content_text = review_content.text_content().strip() if review_content else ""
            
            # Combine title and content
            full_review = f"{title_text} {content_text}".strip()
            return full_review if full_review else "N/A"
        
        return "N/A"
    except Exception as e:
        return "N/A"
    
def extract_hotel_info(item, min_price=None, max_price=None):
    """Extract hotel data from page element"""
    try:
        # Extract hotel name
        hotel_name_element = item.query_selector("a[data-selenium='hotel-name'] span")
        hotel_name = hotel_name_element.text_content() if hotel_name_element else "N/A"

        if hotel_name == "N/A":
            hotel_name_element = item.query_selector("h3[data-selenium='hotel-name']")
            hotel_name = hotel_name_element.text_content() if hotel_name_element else "N/A"
        
        # Extract hotel rating
        rating_elements = item.query_selector_all("span")
        rating_text = "N/A"
        for element in rating_elements:
            if "stars out of 5" in element.text_content():
                rating_text = element.inner_text()
                break
        
        hotel_rating = "N/A"
        if rating_text != "N/A":
            try:
                hotel_rating = rating_text.split(" ")[0]
            except Exception:
                pass
        
        # Extract hotel price
        price_element = item.query_selector("div[data-element-name='final-price'] span[data-selenium='display-price']")
        price_text = price_element.inner_text() if price_element else "N/A"
        hotel_price = "N/A"
        if price_text != "N/A":
            try:
                hotel_price = float(''.join(c for c in price_text if c.isdigit() or c == '.'))
            except Exception:
                pass
        
        # Extract booking URL
        booking_url_element = item.query_selector("a[data-selenium='hotel-name']")
        booking_url = booking_url_element.get_attribute("href") if booking_url_element else "N/A"
        if booking_url == "N/A":
            booking_url_element = item.query_selector("a[class='PropertyCard__Link']")
            booking_url = booking_url_element.get_attribute("href") if booking_url_element else "N/A"
        
        # Validate against the provided criteria
        if hotel_rating != "N/A" and hotel_price != "N/A":
            price_in_range = True
            if min_price is not None and hotel_price < min_price:
                price_in_range = False
            if max_price is not None and hotel_price > max_price:
                price_in_range = False
            if price_in_range:
                return {
                    'hotel_name': hotel_name,
                    'hotel_price': hotel_price,
                    'hotel_rating': hotel_rating,
                    'booking_url': 'https://www.agoda.com'+ booking_url,
                    'latest_review': 'N/A'  # Will be fetched separately
                }
    except Exception as e:
        pass
    
    return None
def scroll_and_navigate_all_results(page, city_name, max_hotels=None, min_price=None, max_price=None):
    """Scroll through pages and extract all hotels"""   
    hotel_info = [] 
    page_num = 1
    
    while True:
        # Check if we've reached the max hotels limit
        if max_hotels and len(hotel_info) >= max_hotels:
            print(f"Reached maximum hotel limit ({max_hotels})")
            break
            
        # Wait for the content container to load
        page.wait_for_selector('//div[@id="contentContainer"]', timeout=8000)
        print(f"Page {page_num} loaded. Scrolling through results...")

        # Check if search results are empty
        no_results_xpath = "//*[@id='contentContainer']//p[contains(text(), \"We couldn't find any results that match your search criteria\")]"
        if page.is_visible(no_results_xpath, timeout=3000):
            print("No results found anymore")
            break        
        
        # Scroll down gradually to load all hotels on current page
        last_height = page.evaluate("document.body.scrollHeight")
        current_position = 0
        
        while current_position < last_height:
            # Calculate scroll amount as a percentage of the remaining page
            remaining_height = last_height - current_position
            scroll_percentage = random.uniform(0.15, 0.25)
            scroll_amount = int(remaining_height * scroll_percentage)
            scroll_amount = max(scroll_amount, 200)
            
            # Perform the scroll
            page.evaluate(f"window.scrollBy(0, {scroll_amount})")
            current_position += scroll_amount
            
            random_delay(0.3, 0.8)  # Reduced pause between scrolls
            
            # Check if content has dynamically loaded and increased page height
            new_height = page.evaluate("document.body.scrollHeight")
            if new_height > last_height:
                last_height = new_height
        
        print("Extracting hotel details from current page...")
        hotel_items = page.query_selector_all("//*[@id='contentContainer']//ol[@class='hotel-list-container']//li[@data-selenium='hotel-item']")
        
        for item in tqdm(hotel_items, desc=f"Processing page {page_num}"):
            # Check if we've reached the max hotels limit
            if max_hotels and len(hotel_info) >= max_hotels:
                break
                
            hotel_data = extract_hotel_info(item, min_price, max_price)
            if hotel_data:
                hotel_info.append(hotel_data)
                print(f"Added hotel: {hotel_data['hotel_name']} (${hotel_data['hotel_price']}, {hotel_data['hotel_rating']} stars)")
        
        print(f"Extracted {len(hotel_info)} hotels so far.")
        
        # Check if we've reached the max hotels limit
        if max_hotels and len(hotel_info) >= max_hotels:
            print(f"Reached maximum hotel limit ({max_hotels})")
            break
        
        # Check if "Next" button exists
        next_button_visible = page.is_visible('//*[@id="paginationNext"]')
        if not next_button_visible:
            print("No 'Next' button found. Reached the last page of listings.")
            break
        
        # Click the Next button to go to the next page
        simulate_human_mouse(page)
        print(f"Clicking 'Next' to navigate to page {page_num + 1}...")
        page.click('//*[@id="paginationNext"]')
        
        random_delay(2, 3)  # Reduced wait for the next page to load
        page_num += 1
    
    print(f"Finished navigating through all {page_num} pages of hotel listings.")
    print(f"Total hotels extracted: {len(hotel_info)}")
    
    return hotel_info

def agoda_list_scraping(city_name: str = "", max_hotels: int = None, min_price: int = None, max_price: int = None, output_folder: str = 'excel_output'):
    """Scrape hotels from Agoda and save to Excel"""
    hotel_results = []
    try:
        with sync_playwright() as p:
            # Initialize browser and visit Agoda homepage
            page, context, browser = visit_agoda_homepage(p)
            
            # Perform the search on the homepage
            search_agoda_homepage(page, city_name)
            
            # Wait for the search results to load
            page.wait_for_selector('//div[@id="contentContainer"]', timeout=12000)
            
            # Apply price filters
            results_found = apply_hotel_filter(page, min_price, max_price)
            
            if results_found:
                # Scroll through all pages and navigate using the Next button
                # Also extract hotel information
                hotel_results = scroll_and_navigate_all_results(page, city_name, max_hotels, min_price, max_price)
                
                # After collecting all hotels, fetch reviews for each one
                if hotel_results:
                    print("\nFetching latest reviews for each hotel...")
                    for idx, hotel in enumerate(tqdm(hotel_results, desc="Fetching reviews")):
                        hotel['latest_review'] = fetch_latest_review(page, hotel['booking_url'].replace('https://www.agoda.com', ''))
                        print(f"Review fetched for {hotel['hotel_name']}")
                    
                    print("\nAnalyzing sentiment for each review...")
                    for idx, hotel in enumerate(tqdm(hotel_results, desc="Analyzing sentiment")):
                        hotel['review_sentiment'] = analyze_sentiment(hotel['latest_review'])
                        print(f"Sentiment: {hotel['review_sentiment']} for {hotel['hotel_name']}")
            else:
                hotel_results = []
                print("No results found after applying filters.")
            
            # Close the context and browser
            context.close()
            browser.close()
    except Exception as e:
        print(f"Error during Agoda scraping: {e}")
    
    # Create output folder if it doesn't exist
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # Save results to an Excel file
    output_filename = f"{city_name}_hotels.xlsx"
    output_path = os.path.join(output_folder, output_filename)
    
    if hotel_results:
        df = pd.DataFrame(hotel_results)
        df.to_excel(output_path, index=False, engine='openpyxl')
        print(f"Saved {len(hotel_results)} hotel results to {output_path}")
    else:
        print("No hotel results to save.")
    
    return hotel_results

if __name__ == "__main__":
    hotels = agoda_list_scraping(
        city_name='Amsterdam', 
        max_hotels=2,  # Scrape maximum 80 hotels
        min_price=20,   # Example minimum price
        max_price=10000  # Example maximum price
    )
    
    # Print a summary of the results
    if hotels:
        print(f"\nFound {len(hotels)} hotels matching the criteria:")
        for i, hotel in enumerate(hotels[:5], 1):
            print(f"{i}. {hotel['hotel_name']} - ${hotel['hotel_price']} - {hotel['hotel_rating']} stars")
        
        if len(hotels) > 5:
            print(f"...and {len(hotels) - 5} more hotels")