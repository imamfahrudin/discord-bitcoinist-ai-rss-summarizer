"""
Discord RSS Feed Summarizer Bot
Fetches articles from an RSS feed, generates AI summaries, and posts them to Discord.
"""

# Standard library imports
import feedparser  # For parsing RSS/Atom feeds
import requests    # For making HTTP requests to APIs
import json        # For JSON data handling
from datetime import datetime, timezone, timedelta  # For timestamp management
import os          # For environment variables and file operations
import time        # For sleep delays between operations
from dotenv import load_dotenv  # For loading environment variables from .env file
import ssl         # For SSL context configuration
import urllib.request  # For custom URL handling

# Load environment variables from .env file
load_dotenv()

# RSS feed URL to monitor for new articles
feed_url = 'https://bitcoinist.com/feed/'

# Discord webhook URL for posting messages (loaded from environment variable)
webhook_url = os.environ.get('DISCORD_WEBHOOK_URL', '')

# Pollinations AI API endpoint for generating article summaries
api_url = 'https://text.pollinations.ai/openai'

# File to store the timestamp of the last processed article
last_time_file = 'last_processed.txt'

# Discord message configuration (customizable via environment variables)
discord_content = os.environ.get('DISCORD_CONTENT', 'New article alert! 📢 Check out the summary below 👇')  # Message content above the embed
footer_text = os.environ.get('FOOTER_TEXT', '© 2025 RSS Summarizer Bot. All rights reserved.')  # Footer text in the embed
footer_icon_url = os.environ.get('FOOTER_ICON_URL', '')  # Optional footer icon URL
content_postfix = os.environ.get('CONTENT_POSTFIX', '')  # Optional text to append after the AI summary

# AI prompt configuration files - allows customization without code changes
system_prompt_file = 'system_prompt.txt'  # System prompt defines AI behavior
user_prompt_file = 'user_prompt.txt'      # User prompt template for article summarization

def load_prompt_from_file(filename, default_text):
    """
    Load prompt configuration from a text file.
    
    Args:
        filename: Name of the prompt file to load
        default_text: Fallback text if file doesn't exist or can't be read
        
    Returns:
        Content of the file (stripped of whitespace) or default text
    """
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return f.read().strip()
        else:
            print(f"[WARNING] {filename} not found. Using default prompt.")
            return default_text
    except Exception as e:
        print(f"[ERROR] Failed to read {filename}: {e}. Using default prompt.")
        return default_text

# Default prompts as fallback if external files are not found
default_system_prompt = 'You are a helpful assistant that summarizes news articles strictly in the specified format with bolded subheadings, without extra text or a title.'
default_user_prompt_template = '''Summarize this news article in English with the following exact format:

**Summary:**
> A brief one-paragraph summary that captures the essence of the news.

**Key Points:**
- First main point
- Second main point
- And so on (at least 3-5 key points)

Do not add a title or any other extra text. Just provide the summary and key points. Article content: {content}'''

# Load prompts from files (or use defaults if files don't exist)
system_prompt = load_prompt_from_file(system_prompt_file, default_system_prompt)
user_prompt_template = load_prompt_from_file(user_prompt_file, default_user_prompt_template)

def truncate_content(content, max_length=6000):
    """
    Truncate content to fit within API character limits.
    Tries to cut at the last complete sentence to maintain readability.
    
    Args:
        content: The text content to truncate
        max_length: Maximum character length (default: 6000, leaving buffer below 7000 limit)
        
    Returns:
        Truncated content string
    """
    if len(content) <= max_length:
        return content
    
    # Truncate to max_length
    truncated = content[:max_length]
    
    # Try to find the last complete sentence (ending with . ! or ?)
    last_sentence_end = max(
        truncated.rfind('.'),
        truncated.rfind('!'),
        truncated.rfind('?')
    )
    
    # If we found a sentence ending and it's at least 80% of max_length, use it
    if last_sentence_end > max_length * 0.8:
        return truncated[:last_sentence_end + 1]
    
    # Otherwise, just return the truncated content
    return truncated

def create_ssl_context():
    """
    Create a custom SSL context that handles connection issues more gracefully.
    
    Returns:
        SSL context with relaxed verification for problematic connections
    """
    # Create an SSL context that doesn't verify certificates (use with caution)
    # This helps with SSL connection issues but reduces security
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context

def fetch_feed_with_ssl_handling(feed_url):
    """
    Fetch RSS feed with custom SSL handling to avoid connection errors.
    
    Args:
        feed_url: URL of the RSS feed to fetch
        
    Returns:
        Parsed feed object or None if fetching fails
    """
    try:
        # First attempt with normal SSL
        print("[LOG] Attempting to fetch feed with standard SSL...")
        feed = feedparser.parse(feed_url)
        
        # Check if the feed was parsed successfully
        if not feed.bozo:
            return feed
            
        print(f"[WARNING] Standard SSL failed: {feed.bozo_exception}")
        
        # Second attempt with custom SSL context
        print("[LOG] Retrying with custom SSL context...")
        ssl_context = create_ssl_context()
        
        # Create a custom opener with our SSL context
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))
        urllib.request.install_opener(opener)
        
        # Try parsing again with the custom SSL context
        feed = feedparser.parse(feed_url)
        
        if not feed.bozo:
            print("[LOG] Successfully fetched feed with custom SSL context")
            return feed
        else:
            print(f"[ERROR] Custom SSL also failed: {feed.bozo_exception}")
            
        # Third attempt: Use requests to fetch the RSS content, then parse it
        print("[LOG] Attempting fallback method using requests...")
        try:
            response = requests.get(
                feed_url,
                headers={'User-Agent': 'Mozilla/5.0 (compatible; RSS-Bot/1.0)'},
                verify=False,  # Disable SSL verification
                timeout=30
            )
            
            if response.status_code == 200:
                print("[LOG] Successfully fetched RSS content with requests")
                # Parse the fetched content with feedparser
                feed = feedparser.parse(response.content)
                return feed
            else:
                print(f"[ERROR] Requests fallback failed with status: {response.status_code}")
                
        except Exception as req_error:
            print(f"[ERROR] Requests fallback exception: {req_error}")
            
        return None
            
    except Exception as e:
        print(f"[ERROR] Exception while fetching feed: {e}")
        return None

def process_feed():
    """
    Main function to fetch, process, and post new articles from the RSS feed.
    
    Process flow:
    1. Load the timestamp of the last processed article
    2. Fetch and parse the RSS feed with SSL handling
    3. Filter for new articles published after the last timestamp
    4. For each new article:
       - Extract content and metadata
       - Generate AI summary
       - Post to Discord with embedded content
    5. Update the last processed timestamp
    """
    print("--- Starting Feed Process Cycle ---")
    
    # Initialize last_time to minimum datetime (will process all articles if no previous timestamp exists)
    last_time = datetime.min.replace(tzinfo=timezone.utc)
    
    # Try to load the timestamp of the last processed article from file
    if os.path.exists(last_time_file):
        try:
            with open(last_time_file, 'r') as f:
                last_time_str = f.read().strip()
                if last_time_str:
                    last_time = datetime.fromisoformat(last_time_str)
            print(f"[LOG] Last process time successfully read: {last_time}")
        except (IOError, ValueError) as e:
            print(f"[ERROR] Failed to read {last_time_file}: {e}. Will process from the beginning.")
            
    print(f"[LOG] Checking for new articles since: {last_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # Fetch and parse the RSS feed with SSL handling
    print(f"[LOG] Fetching data from feed: {feed_url}")
    feed = fetch_feed_with_ssl_handling(feed_url)
    
    # Check if feed parsing encountered errors
    if feed is None or (hasattr(feed, 'bozo') and feed.bozo):
        print("[ERROR] Failed to parse feed after all retry attempts")
        return
    
    print(f"[LOG] Feed successfully parsed. Found a total of {len(feed.entries)} articles.")

    # Sort entries by publication date (oldest first) to process in chronological order
    entries = sorted(feed.entries, key=lambda e: e.published_parsed if hasattr(e, 'published_parsed') else (0,), reverse=False)

    # Track the newest article timestamp for updating the checkpoint
    new_last_time = last_time
    
    # Filter for articles published after the last processed timestamp
    articles_to_process = [e for e in entries if hasattr(e, 'published_parsed') and e.published_parsed and datetime(*e.published_parsed[:6]).replace(tzinfo=timezone.utc) > last_time]
    
    # Exit early if no new articles to process
    if not articles_to_process:
        print("[LOG] No new articles found.")
        print("--- Cycle Complete ---")
        return

    print(f"[LOG] Found {len(articles_to_process)} new articles to process.")
    
    # Process each new article
    for i, entry in enumerate(articles_to_process):
        # Extract publication timestamp
        pub_time = datetime(*entry.published_parsed[:6]).replace(tzinfo=timezone.utc)
        print(f"\n[PROCESSING {i+1}/{len(articles_to_process)}] '{entry.title}'")
        print(f"  > Publication Time: {pub_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        
        # Extract article metadata
        title = entry.title
        # Try to get full content, fallback to description if content is not available
        content = entry.get('content', [{'value': entry.description}])[0].get('value', entry.description)
        article_link = entry.link
        
        # Extract featured image URL if available (for Discord embed)
        image_url = None
        if hasattr(entry, 'media_content') and entry.media_content:
            image_url = entry.media_content[0].get('url')

        # Truncate content to avoid exceeding API limits
        original_length = len(content)
        content = truncate_content(content)
        if original_length > len(content):
            print(f"  > Content truncated from {original_length} to {len(content)} characters")

        # Prepare the AI prompt by inserting article content into the template
        user_prompt = user_prompt_template.format(content=content)
        
        # Build the message array for the AI API (system prompt + user prompt)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Prepare API request payload (seed=42 for consistent results)
        data = {"model": "openai", "messages": messages, "seed": 42}
        
        try:
            # Call the Pollinations AI API to generate the article summary
            print("  > Contacting Pollination API for summary...")
            response = requests.post(api_url, headers={"Content-Type": "application/json"}, data=json.dumps(data), timeout=60)
            
            if response.status_code == 200:
                print("  > API response successfully received.")
                result = response.json()
                # Extract the summary text from the API response
                summary_from_ai = result.get('choices', [{}])[0].get('message', {}).get('content', 'Failed to get summary.')
                
                # Clean up summary if it contains separators (sometimes AI adds extra content after ---)
                if '---' in summary_from_ai:
                    print("  > '---' character found. Cleaning summary...")
                    summary_from_ai = summary_from_ai.split('---')[0].strip()

                # Add optional postfix content if configured
                final_description = summary_from_ai
                if content_postfix:
                    final_description = f"{summary_from_ai}\n\n{content_postfix}"

                # Build Discord embed structure
                embed = {
                    "title": title,
                    "url": article_link,
                    "description": final_description,
                    "color": 9442302,
                    "timestamp": pub_time.isoformat(),
                    "footer": {
                        "text": footer_text
                    },
                }
                
                # Add footer icon if configured
                if footer_icon_url:
                    embed["footer"]["icon_url"] = footer_icon_url
                
                # Add featured image to embed if available
                if image_url:
                    embed["image"] = {"url": image_url}
                    print(f"  > Image found: {image_url}")
                else:
                    print("  > No image found for this article.")

                # Prepare the complete Discord webhook payload
                discord_data = {
                    "content": discord_content,  # Message content above the embed
                    "embeds": [embed]            # Array of embeds (we send one per message)
                }

                # Send the message to Discord via webhook
                print("  > Sending summary (as embed) to Discord...")
                discord_response = requests.post(webhook_url, json=discord_data, timeout=30)
                print(f"  > Successfully sent to Discord! Status: {discord_response.status_code}")
            else:
                print(f"  > [ERROR] Failed to get summary from API. Status: {response.status_code}, Response: {response.text}")

        except requests.exceptions.RequestException as e:
            print(f"  > [ERROR] An error occurred while contacting the API or Discord: {e}")

        # Update the checkpoint timestamp to the latest article processed
        if pub_time > new_last_time:
            new_last_time = pub_time
        
        # Wait 2 seconds between articles to avoid rate limiting
        time.sleep(2)

    # Save the timestamp of the newest processed article for next run
    print(f"\n[LOG] Updating last process time to: {new_last_time.isoformat()}")
    try:
        with open(last_time_file, 'w') as f:
            f.write(new_last_time.isoformat())
        print(f"[LOG] Successfully saved time to {last_time_file}.")
    except IOError as e:
        print(f"[ERROR] Failed to save time to {last_time_file}: {e}")
    
    print("--- Cycle Complete ---")


# Main execution block
if __name__ == "__main__":
    # Validate that Discord webhook URL is configured before starting
    if not webhook_url:
        print("[FATAL] Discord webhook URL not set. Please set the DISCORD_WEBHOOK_URL environment variable.")
        print("[FATAL] Example: export DISCORD_WEBHOOK_URL='https://discord.com/api/webhooks/YOUR_WEBHOOK_ID/YOUR_WEBHOOK_TOKEN'")
        exit(1)
    else:
        # Bot startup
        print("="*50)
        print("🚀 RSS FEED SUMMARY BOT TO DISCORD - STARTED 🚀")
        print("="*50)
        print("[LOG] Running initial check...")
        process_feed()
        
        # Infinite loop: check for new articles every 5 minutes
        while True:
            print(f"\n[LOG] Check complete. Entering sleep mode for 5 minutes...")
            print(f"[LOG] Next check approximately at: {(datetime.now() + timedelta(minutes=5)).strftime('%H:%M:%S')}")
            time.sleep(300)  # Sleep for 300 seconds (5 minutes)
            print(f"\n\n{'='*50}\n[LOG] Time to Check! Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{'='*50}")
            process_feed()