"""
Twitter scraper using Playwright for browser automation.
Handles authentication and session management.
"""
import json
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TwitterScraper:
    """Scrapes tweets from Twitter timeline using browser automation."""

    def __init__(self):
        self.session_file = Config.SESSION_FILE
        self.max_tweets = Config.MAX_TWEETS
        self.lookback_hours = Config.LOOKBACK_HOURS

    def setup_authentication(self):
        """
        Interactive setup to authenticate with Twitter.
        Opens a browser and waits for user to log in manually.
        """
        logger.info("Starting authentication setup...")

        # Use a persistent browser profile directory
        user_data_dir = Config.DATA_DIR / "browser_profile"
        user_data_dir.mkdir(exist_ok=True)

        with sync_playwright() as p:
            # Launch with persistent context (looks like a real user's browser)
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-first-run',
                    '--no-default-browser-check',
                ],
            )
            page = context.new_page()

            # Navigate to Twitter login
            logger.info("Opening Twitter login page...")
            page.goto("https://twitter.com/login", timeout=90000, wait_until="domcontentloaded")

            # Wait for user to complete login
            print("\n" + "="*60)
            print("Please log in to Twitter in the browser window that just opened.")
            print("After logging in successfully, press Enter here to continue...")
            print("="*60 + "\n")
            input()

            # Save the session/cookies
            logger.info("Saving session...")
            storage_state = context.storage_state()

            with open(self.session_file, 'w') as f:
                json.dump(storage_state, f, indent=2)

            logger.info(f"Session saved to {self.session_file}")

            context.close()
            logger.info("Authentication setup complete!")

    def scrape_timeline(self, headless=True):
        """
        Scrape tweets from the Twitter timeline.

        Args:
            headless: Whether to run browser in headless mode

        Returns:
            List of tweet dictionaries with structure:
            [{
                'author': str,
                'username': str,
                'text': str,
                'timestamp': str,
                'url': str,
                'likes': int,
                'retweets': int,
                'tweet_id': str
            }]
        """
        # Check if browser profile exists (created during setup)
        user_data_dir = Config.DATA_DIR / "browser_profile"
        if not user_data_dir.exists():
            raise FileNotFoundError(
                "Browser profile not found. "
                "Please run setup first: python twitter_scraper.py --setup"
            )

        logger.info("Starting Twitter scraping...")
        tweets = []
        cutoff_time = datetime.now() - timedelta(hours=self.lookback_hours)

        with sync_playwright() as p:
            # Launch with persistent context (same as setup)
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-first-run',
                    '--no-default-browser-check',
                ],
            )
            page = context.new_page()

            try:
                # Navigate to home and switch to "Following" tab
                logger.info("Loading Twitter Following timeline...")
                page.goto("https://twitter.com/home", timeout=90000, wait_until="domcontentloaded")
                time.sleep(2)

                # Click on "Following" tab to see only tweets from people you follow
                following_tab = page.locator('text="Following"').first
                following_tab.click()
                time.sleep(2)

                # Wait for tweets to load
                time.sleep(3)

                # Scroll and collect tweets
                logger.info(f"Collecting up to {self.max_tweets} tweets from the past {self.lookback_hours} hours...")
                scroll_attempts = 0
                max_scroll_attempts = 20

                while len(tweets) < self.max_tweets and scroll_attempts < max_scroll_attempts:
                    # Get all tweet articles on the page
                    tweet_elements = page.query_selector_all('article[data-testid="tweet"]')

                    for element in tweet_elements:
                        try:
                            tweet_data = self._extract_tweet_data(element)

                            if tweet_data and tweet_data['tweet_id'] not in [t['tweet_id'] for t in tweets]:
                                tweets.append(tweet_data)

                                if len(tweets) >= self.max_tweets:
                                    break

                        except Exception as e:
                            logger.debug(f"Error extracting tweet: {e}")
                            continue

                    # Scroll down to load more tweets
                    page.evaluate("window.scrollBy(0, 1000)")
                    time.sleep(1.5)
                    scroll_attempts += 1

                    logger.info(f"Collected {len(tweets)} tweets so far...")

            except PlaywrightTimeout:
                logger.error("Timeout while loading Twitter. Session may have expired.")
                raise
            except Exception as e:
                logger.error(f"Error during scraping: {e}")
                raise
            finally:
                context.close()

        logger.info(f"Scraping complete. Collected {len(tweets)} tweets.")
        return tweets

    def _extract_tweet_data(self, element):
        """
        Extract data from a tweet element.

        Args:
            element: Playwright ElementHandle for a tweet article

        Returns:
            Dictionary with tweet data or None if extraction fails
        """
        try:
            # Extract author name
            author_element = element.query_selector('[data-testid="User-Name"]')
            if not author_element:
                return None

            author_text = author_element.inner_text()
            lines = author_text.strip().split('\n')
            author = lines[0] if lines else "Unknown"
            username = lines[1] if len(lines) > 1 else "unknown"

            # Extract tweet text
            text_element = element.query_selector('[data-testid="tweetText"]')
            text = text_element.inner_text() if text_element else ""

            # Extract timestamp and URL
            time_element = element.query_selector('time')
            timestamp = time_element.get_attribute('datetime') if time_element else None

            link_element = element.query_selector('a[href*="/status/"]')
            url = "https://twitter.com" + link_element.get_attribute('href') if link_element else ""

            # Extract tweet ID from URL
            tweet_id = url.split('/status/')[-1].split('?')[0] if '/status/' in url else ""

            # Extract engagement metrics
            likes = self._extract_metric(element, 'like')
            retweets = self._extract_metric(element, 'retweet')

            return {
                'author': author,
                'username': username,
                'text': text,
                'timestamp': timestamp,
                'url': url,
                'likes': likes,
                'retweets': retweets,
                'tweet_id': tweet_id
            }

        except Exception as e:
            logger.debug(f"Failed to extract tweet data: {e}")
            return None

    def _extract_metric(self, element, metric_type):
        """Extract engagement metrics (likes, retweets) from tweet element."""
        try:
            selector = f'[data-testid="{metric_type}"]'
            metric_element = element.query_selector(selector)
            if metric_element:
                text = metric_element.inner_text().strip()
                if text:
                    # Handle K (thousands) and M (millions) notation
                    if 'K' in text:
                        return int(float(text.replace('K', '')) * 1000)
                    elif 'M' in text:
                        return int(float(text.replace('M', '')) * 1000000)
                    else:
                        return int(text)
            return 0
        except:
            return 0


def main():
    """Command-line interface for the scraper."""
    if len(sys.argv) > 1 and sys.argv[1] == '--setup':
        # Run authentication setup
        scraper = TwitterScraper()
        scraper.setup_authentication()
    elif len(sys.argv) > 1 and sys.argv[1] == '--test':
        # Test scraping with visible browser
        scraper = TwitterScraper()
        tweets = scraper.scrape_timeline(headless=False)
        print(f"\nScraped {len(tweets)} tweets:")
        for i, tweet in enumerate(tweets[:5], 1):
            print(f"\n{i}. {tweet['author']} (@{tweet['username']})")
            print(f"   {tweet['text'][:100]}...")
            print(f"   {tweet['likes']} likes, {tweet['retweets']} retweets")
    else:
        print("Usage:")
        print("  python twitter_scraper.py --setup    # First-time authentication")
        print("  python twitter_scraper.py --test     # Test scraping with visible browser")


if __name__ == "__main__":
    main()
