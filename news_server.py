#!/usr/bin/env python3
import json
import os
import sys
import time
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import feedparser
import urllib.request
import ssl
import socket

PORT = int(os.environ.get("NEWS_PORT", "9093"))

NEWS_FEEDS = [
    {"url": "http://feeds.bbci.co.uk/news/rss.xml", "name": "BBC News"},
    {"url": "http://rss.cnn.com/rss/edition.rss", "name": "CNN"},
    {"url": "https://feeds.a.dj.com/rss/RSSWorldNews.xml", "name": "Dow Jones"},
    {"url": "https://www.npr.org/rss/rss.php?id=1001", "name": "NPR"},
]

# Global variables for news data and threading
news_items = []
news_lock = threading.Lock()
last_update = None
UPDATE_INTERVAL = 300  # 5 minutes

def create_ssl_context():
    """Create SSL context that handles certificate issues"""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx

def fetch_and_parse_feed(feed_info):
    """Fetch and parse a single RSS feed with robust error handling"""
    url = feed_info["url"]
    source_name = feed_info["name"]
    items = []
    
    try:
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        ctx = create_ssl_context()
        
        with urllib.request.urlopen(req, timeout=15, context=ctx) as response:
            # Handle encoding issues
            content = response.read().decode('utf-8', errors='replace')
            
        # Parse with feedparser (more robust than manual parsing)
        feed = feedparser.parse(content)
        
        if feed.bozo:
            # Handle poorly formed feeds
            print(f"Warning: Feed {source_name} may be malformed: {feed.bozo_exception}")
        
        for entry in feed.entries[:10]:  # Get more entries per feed
            # Safely extract fields with fallbacks
            title = getattr(entry, 'title', 'No title').strip()
            link = getattr(entry, 'link', '#')
            published = getattr(entry, 'published', getattr(entry, 'updated', ''))
            
            # Clean HTML tags from title if present
            import re
            title = re.sub(r'<[^>]+>', '', title)
            
            items.append({
                "title": title,
                "link": link,
                "published": published,
                "source": source_name,
            })
        
        print(f"Successfully loaded {len(items)} items from {source_name}")
        return items
        
    except Exception as e:
        print(f"Failed to load {source_name}: {str(e)}")
        return []

def refresh_all_news():
    """Refresh news from all feeds with rate limiting"""
    global news_items, last_update
    
    all_items = []
    successful_feeds = 0
    
    for i, feed in enumerate(NEWS_FEEDS):
        items = fetch_and_parse_feed(feed)
        all_items.extend(items)
        if items:
            successful_feeds += 1
        
        # Rate limiting between feeds (except for the last one)
        if i < len(NEWS_FEEDS) - 1:
            time.sleep(0.5)
    
    # Sort by publication date (newest first)
    def get_sort_key(item):
        try:
            # Try to parse the date, fallback to current time if parsing fails
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(item['published']).timestamp()
        except:
            return time.time()
    
    all_items.sort(key=get_sort_key, reverse=True)
    
    with news_lock:
        news_items = all_items[:50]  # Keep top 50 items
        last_update = datetime.now()
    
    print(f"News refresh complete: {successful_feeds}/{len(NEWS_FEEDS)} feeds successful, {len(news_items)} items total")

def news_refresh_loop():
    """Background thread to periodically refresh news"""
    while True:
        try:
            refresh_all_news()
            time.sleep(UPDATE_INTERVAL)
        except Exception as e:
            print(f"Error in news refresh loop: {e}")
            time.sleep(60)  # Wait a minute before retrying on error

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress log messages for cleaner output
        pass
    
    def do_GET(self):
        path = self.path
        
        if path == "/api/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "ok", 
                "service": "news-dashboard",
                "port": PORT, 
                "time": datetime.now().isoformat(),
                "news_count": len(news_items) if 'news_items' in globals() else 0,
                "last_update": last_update.isoformat() if last_update else None
            }).encode())
            return
        
        if path == "/api/news":
            with news_lock:
                items_copy = list(news_items) if 'news_items' in globals() else []
            
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "items": items_copy, 
                "count": len(items_copy),
                "time": datetime.now().isoformat()
            }).encode())
            return
        
        if path in ("/", "/news-aggregator.html"):
            try:
                # Get the directory of this script
                script_dir = os.path.dirname(os.path.abspath(__file__))
                html_path = os.path.join(script_dir, "news-dashboard.html")
                with open(html_path, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(f"Error: {e}".encode())
            return
        
        self.send_response(404)
        self.end_headers()
    
    def address_string(self):
        # Override to suppress client IP in logs (optional)
        return self.client_address[0]

class ReuseAddrServer(HTTPServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()

def run():
    global news_items, last_update
    
    # Initial load of news
    print("Loading initial news...")
    refresh_all_news()
    
    # Start background refresh thread
    refresh_thread = threading.Thread(target=news_refresh_loop, daemon=True)
    refresh_thread.start()
    print("Background news refresh thread started")
    
    # Start HTTP server with address reuse
    server = ReuseAddrServer(("", PORT), Handler)
    print(f"News dashboard server running on port {PORT}")
    print(f"Initial load: {len(news_items)} news items available")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down news dashboard...")
        server.shutdown()

if __name__ == "__main__":
    run()