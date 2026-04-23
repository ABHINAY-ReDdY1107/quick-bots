#!/usr/bin/env python3
"""
Real-Time QuickCommerce Price Scraper
Scrapes actual prices from Blinkit, Zepto, and Swiggy Instamart
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from playwright.sync_api import sync_playwright
import time
import re
from datetime import datetime
import json

app = Flask(__name__)
CORS(app)

# Simple in-memory cache
price_cache = {}
CACHE_DURATION = 1800  # 30 minutes

def clean_price(price_text):
    """Extract numeric price from text like '₹31' or 'Rs. 31.00'"""
    if not price_text:
        return None
    
    # Remove all non-numeric characters except decimal point
    cleaned = re.sub(r'[^\d.]', '', price_text)
    
    try:
        return float(cleaned)
    except:
        return None

def get_cache_key(product, platform):
    """Generate cache key"""
    return f"{platform}:{product.lower()}"

def get_from_cache(product, platform):
    """Get from cache if exists and not expired"""
    key = get_cache_key(product, platform)
    if key in price_cache:
        data, timestamp = price_cache[key]
        # Check if cache is still valid (30 mins)
        if (datetime.now() - timestamp).seconds < CACHE_DURATION:
            print(f"[Cache Hit] {platform} - {product}")
            return data
    return None

def save_to_cache(product, platform, data):
    """Save to cache"""
    key = get_cache_key(product, platform)
    price_cache[key] = (data, datetime.now())

def scrape_blinkit(product_name):
    """Scrape Blinkit for real-time prices"""
    print(f"\n{'='*60}")
    print(f"[Blinkit] Scraping for: {product_name}")
    print(f"{'='*60}")
    
    # Check cache first
    cached = get_from_cache(product_name, 'blinkit')
    if cached:
        return cached
    
    results = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = context.new_page()
            
            # Go to Blinkit
            print(f"[Blinkit] Loading homepage...")
            page.goto('https://blinkit.com/', timeout=30000, wait_until='domcontentloaded')
            time.sleep(2)
            
            # Try to set location to Hyderabad if modal appears
            try:
                # Look for location input
                location_button = page.query_selector('button:has-text("Detect my location")')
                if location_button:
                    print(f"[Blinkit] Setting location...")
                    # You might need to manually set Hyderabad here
            except:
                pass
            
            # Search for product
            print(f"[Blinkit] Searching for '{product_name}'...")
            
            # Wait for search box
            page.wait_for_selector('input[placeholder*="Search"]', timeout=10000)
            
            # Type and search
            search_box = page.query_selector('input[placeholder*="Search"]')
            if search_box:
                search_box.fill(product_name)
                time.sleep(1)
                search_box.press('Enter')
                
                # Wait for results
                print(f"[Blinkit] Waiting for results...")
                time.sleep(3)
                
                # Try multiple selectors for products
                selectors = [
                    'div[class*="Product__"]',
                    'div[data-testid*="product"]',
                    'div[class*="product-card"]',
                    'div[class*="ProductCard"]'
                ]
                
                products = []
                for selector in selectors:
                    products = page.query_selector_all(selector)
                    if len(products) > 0:
                        print(f"[Blinkit] Found {len(products)} products with selector: {selector}")
                        break
                
                if not products:
                    print(f"[Blinkit] No products found, trying page content...")
                    page_content = page.content()
                    # Save for debugging
                    with open('/tmp/blinkit_page.html', 'w') as f:
                        f.write(page_content)
                    print(f"[Blinkit] Page saved to /tmp/blinkit_page.html")
                
                # Extract top 5 products
                for i, product in enumerate(products[:5]):
                    try:
                        # Get all text content from the product card
                        product_html = product.inner_html()
                        product_text = product.inner_text()
                        
                        # Try to find name and price
                        name_elem = product.query_selector('div, span, h2, h3, p')
                        price_elem = product.query_selector('div:has-text("₹"), span:has-text("₹")')
                        
                        if name_elem and price_elem:
                            name = name_elem.inner_text().strip()[:80]
                            price_text = price_elem.inner_text().strip()
                            
                            # Clean the price
                            price_num = clean_price(price_text)
                            
                            if name and price_num:
                                results.append({
                                    'name': name,
                                    'price': f'₹{int(price_num)}',
                                    'price_numeric': price_num,
                                    'platform': 'Blinkit',
                                    'available': True
                                })
                                print(f"[Blinkit] Found: {name} - ₹{int(price_num)}")
                    
                    except Exception as e:
                        print(f"[Blinkit] Error parsing product {i}: {e}")
                        continue
            
            browser.close()
            
            if results:
                save_to_cache(product_name, 'blinkit', results)
                print(f"[Blinkit] ✓ Found {len(results)} products")
            else:
                print(f"[Blinkit] ✗ No products found")
            
    except Exception as e:
        print(f"[Blinkit] ✗ Error: {e}")
    
    return results

def scrape_zepto(product_name):
    """Scrape Zepto for real-time prices"""
    print(f"\n{'='*60}")
    print(f"[Zepto] Scraping for: {product_name}")
    print(f"{'='*60}")
    
    # Check cache first
    cached = get_from_cache(product_name, 'zepto')
    if cached:
        return cached
    
    results = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = context.new_page()
            
            print(f"[Zepto] Loading homepage...")
            page.goto('https://www.zepto.com/', timeout=30000, wait_until='domcontentloaded')
            time.sleep(2)
            
            # Search
            print(f"[Zepto] Searching for '{product_name}'...")
            page.wait_for_selector('input[placeholder*="Search"]', timeout=10000)
            
            search_box = page.query_selector('input[placeholder*="Search"]')
            if search_box:
                search_box.fill(product_name)
                time.sleep(1)
                search_box.press('Enter')
                
                print(f"[Zepto] Waiting for results...")
                time.sleep(3)
                
                # Try multiple selectors
                selectors = [
                    'div[data-testid="product-card"]',
                    'div[class*="product"]',
                    'div[class*="ProductCard"]'
                ]
                
                products = []
                for selector in selectors:
                    products = page.query_selector_all(selector)
                    if len(products) > 0:
                        print(f"[Zepto] Found {len(products)} products")
                        break
                
                for i, product in enumerate(products[:5]):
                    try:
                        product_text = product.inner_text()
                        
                        # Find name and price
                        lines = product_text.split('\n')
                        name = lines[0] if lines else ''
                        
                        # Find price in text
                        price_match = re.search(r'₹\s*(\d+)', product_text)
                        if price_match and name:
                            price_num = float(price_match.group(1))
                            
                            results.append({
                                'name': name[:80],
                                'price': f'₹{int(price_num)}',
                                'price_numeric': price_num,
                                'platform': 'Zepto',
                                'available': True
                            })
                            print(f"[Zepto] Found: {name} - ₹{int(price_num)}")
                    
                    except Exception as e:
                        print(f"[Zepto] Error parsing product {i}: {e}")
                        continue
            
            browser.close()
            
            if results:
                save_to_cache(product_name, 'zepto', results)
                print(f"[Zepto] ✓ Found {len(results)} products")
            else:
                print(f"[Zepto] ✗ No products found")
            
    except Exception as e:
        print(f"[Zepto] ✗ Error: {e}")
    
    return results

def scrape_instamart(product_name):
    """Scrape Swiggy Instamart for real-time prices"""
    print(f"\n{'='*60}")
    print(f"[Instamart] Scraping for: {product_name}")
    print(f"{'='*60}")
    
    # Check cache first
    cached = get_from_cache(product_name, 'instamart')
    if cached:
        return cached
    
    results = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = context.new_page()
            
            print(f"[Instamart] Loading homepage...")
            page.goto('https://www.swiggy.com/instamart', timeout=30000, wait_until='domcontentloaded')
            time.sleep(3)
            
            # Search
            print(f"[Instamart] Searching for '{product_name}'...")
            
            search_input = page.wait_for_selector('input[placeholder*="Search"]', timeout=10000)
            if search_input:
                search_input.fill(product_name)
                time.sleep(1)
                search_input.press('Enter')
                
                print(f"[Instamart] Waiting for results...")
                time.sleep(4)
                
                # Try selectors
                selectors = [
                    'div[class*="styles_itemContainer"]',
                    'div[class*="product"]',
                    'a[href*="/product"]'
                ]
                
                products = []
                for selector in selectors:
                    products = page.query_selector_all(selector)
                    if len(products) > 0:
                        print(f"[Instamart] Found {len(products)} products")
                        break
                
                for i, product in enumerate(products[:5]):
                    try:
                        product_text = product.inner_text()
                        
                        lines = product_text.split('\n')
                        name = lines[0] if lines else ''
                        
                        # Find price
                        price_match = re.search(r'₹\s*(\d+)', product_text)
                        if price_match and name:
                            price_num = float(price_match.group(1))
                            
                            results.append({
                                'name': name[:80],
                                'price': f'₹{int(price_num)}',
                                'price_numeric': price_num,
                                'platform': 'Swiggy Instamart',
                                'available': True
                            })
                            print(f"[Instamart] Found: {name} - ₹{int(price_num)}")
                    
                    except Exception as e:
                        print(f"[Instamart] Error parsing product {i}: {e}")
                        continue
            
            browser.close()
            
            if results:
                save_to_cache(product_name, 'instamart', results)
                print(f"[Instamart] ✓ Found {len(results)} products")
            else:
                print(f"[Instamart] ✗ No products found")
            
    except Exception as e:
        print(f"[Instamart] ✗ Error: {e}")
    
    return results

@app.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        "status": "ok",
        "service": "QuickCommerce Real-Time Scraper",
        "cache_size": len(price_cache)
    })

@app.route('/search', methods=['POST'])
def search_all():
    """Search all platforms"""
    data = request.get_json() or {}
    product = data.get('product', '').strip()
    
    if not product or len(product) < 2:
        return jsonify({"error": "Product name required (min 2 chars)"}), 400
    
    print(f"\n{'#'*80}")
    print(f"# NEW SEARCH REQUEST: {product}")
    print(f"{'#'*80}")
    
    # Scrape all platforms
    blinkit_results = scrape_blinkit(product)
    zepto_results = scrape_zepto(product)
    instamart_results = scrape_instamart(product)
    
    response = {
        "product": product,
        "timestamp": datetime.now().isoformat(),
        "results": {
            "blinkit": blinkit_results,
            "zepto": zepto_results,
            "instamart": instamart_results
        },
        "total_found": len(blinkit_results) + len(zepto_results) + len(instamart_results)
    }
    
    print(f"\n{'='*60}")
    print(f"SUMMARY:")
    print(f"  Blinkit: {len(blinkit_results)} products")
    print(f"  Zepto: {len(zepto_results)} products")
    print(f"  Instamart: {len(instamart_results)} products")
    print(f"  Total: {response['total_found']} products")
    print(f"{'='*60}\n")
    
    return jsonify(response)

@app.route('/search/<platform>', methods=['POST'])
def search_single(platform):
    """Search single platform"""
    data = request.get_json() or {}
    product = data.get('product', '').strip()
    
    if not product:
        return jsonify({"error": "Product name required"}), 400
    
    platform = platform.lower()
    
    if platform == 'blinkit':
        results = scrape_blinkit(product)
    elif platform == 'zepto':
        results = scrape_zepto(product)
    elif platform == 'instamart':
        results = scrape_instamart(product)
    else:
        return jsonify({"error": "Invalid platform"}), 400
    
    return jsonify({
        "product": product,
        "platform": platform,
        "results": results,
        "count": len(results)
    })

@app.route('/clear-cache', methods=['POST'])
def clear_cache():
    """Clear cache"""
    price_cache.clear()
    return jsonify({"message": "Cache cleared", "status": "ok"})

if __name__ == '__main__':
    print("\n" + "="*80)
    print(" QuickCommerce Real-Time Price Scraper API ".center(80, "="))
    print("="*80)
    print("\nEndpoints:")
    print("  GET  /health              - Check if API is running")
    print("  POST /search              - Search all platforms")
    print("  POST /search/<platform>   - Search single platform (blinkit/zepto/instamart)")
    print("  POST /clear-cache         - Clear price cache")
    print("\nExample:")
    print("  curl -X POST http://localhost:5001/search \\")
    print("       -H 'Content-Type: application/json' \\")
    print("       -d '{\"product\": \"milk\"}'")
    print("\n" + "="*80)
    print(f"Starting server on http://0.0.0.0:5001...")
    print("="*80 + "\n")
    
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
