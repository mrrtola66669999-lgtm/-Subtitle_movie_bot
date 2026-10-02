import urllib.request
import re

def scrape_kuaishou_direct_url(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as response:
            html = response.read().decode('utf-8', errors='replace')
        
        # Look for video URL inside HTML
        match = re.search(r'\"srcNoMark\":\"(https://[^\"]+)\"', html)
        if match:
            return match.group(1).replace('\\u002F', '/')
        
        match_fallback = re.search(r'\"playUrl\":\"(https://[^\"]+)\"', html)
        if match_fallback:
            return match_fallback.group(1).replace('\\u002F', '/')
            
        print("Scrape failed: URLs not found in HTML source.")
        return None
    except Exception as e:
        print(f"Scrape exception: {e}")
        return None

url = "https://v.kuaishou.com/Jo82DMT1"
print(f"Testing scrape for {url}...")
res = scrape_kuaishou_direct_url(url)
print(f"Result: {res}")
