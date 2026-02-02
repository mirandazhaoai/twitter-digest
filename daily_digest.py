#!/usr/bin/env python3
"""
Twitter Daily Digest - Main Orchestrator

Coordinates the workflow:
1. Scrape tweets from Twitter timeline
2. Analyze themes with Claude AI
3. Send formatted email digest
4. Track processed tweets to avoid duplicates
"""
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from config import Config
from twitter_scraper import TwitterScraper
from theme_analyzer import ThemeAnalyzer
from email_sender import EmailSender

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DailyDigest:
    """Orchestrates the daily Twitter digest workflow."""

    def __init__(self):
        self.scraper = TwitterScraper()
        self.analyzer = ThemeAnalyzer()
        self.sender = EmailSender()
        self.last_run_file = Config.LAST_RUN_FILE

    def run(self):
        """Execute the full digest workflow."""
        logger.info("=" * 60)
        logger.info("Starting Twitter Daily Digest")
        logger.info("=" * 60)

        try:
            # Validate configuration
            Config.validate()

            # Load last run metadata
            last_run_data = self._load_last_run()
            processed_tweet_ids = set(last_run_data.get('processed_tweet_ids', []))

            # Step 1: Scrape tweets
            logger.info("Step 1: Scraping tweets from Twitter...")
            all_tweets = self.scraper.scrape_timeline(headless=True)

            if not all_tweets:
                logger.warning("No tweets found. Exiting.")
                return

            # Filter out already-processed tweets
            new_tweets = [
                tweet for tweet in all_tweets
                if tweet['tweet_id'] not in processed_tweet_ids
            ]

            logger.info(f"Found {len(all_tweets)} total tweets, {len(new_tweets)} new")

            if not new_tweets:
                logger.info("No new tweets to process. Digest not sent.")
                return

            # Step 2: Analyze themes
            logger.info("Step 2: Analyzing themes with Claude AI...")
            themes = self.analyzer.analyze_tweets(new_tweets)

            if not themes:
                logger.warning("No themes identified. Exiting.")
                return

            # Step 3: Send email digest
            logger.info("Step 3: Sending email digest...")
            overall_summary = getattr(self.analyzer, 'overall_summary', '')
            success = self.sender.send_digest(themes, len(new_tweets), overall_summary)

            if not success:
                logger.error("Failed to send email digest")
                return

            # Step 4: Update last run metadata
            logger.info("Step 4: Updating last run metadata...")
            new_processed_ids = processed_tweet_ids.union(
                {tweet['tweet_id'] for tweet in new_tweets}
            )

            # Keep only the last 500 tweet IDs to prevent unbounded growth
            if len(new_processed_ids) > 500:
                new_processed_ids = set(list(new_processed_ids)[-500:])

            self._save_last_run({
                'last_run_time': datetime.now().isoformat(),
                'processed_tweet_ids': list(new_processed_ids),
                'tweets_processed': len(new_tweets),
                'themes_identified': len(themes)
            })

            logger.info("=" * 60)
            logger.info("Daily Digest Complete!")
            logger.info(f"  - Processed {len(new_tweets)} new tweets")
            logger.info(f"  - Identified {len(themes)} themes")
            logger.info(f"  - Email sent to {Config.RECIPIENT_EMAIL}")
            logger.info("=" * 60)

        except FileNotFoundError as e:
            logger.error(f"Setup required: {e}")
            logger.error("Please run: python twitter_scraper.py --setup")
            sys.exit(1)

        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            sys.exit(1)

        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)

            # Try to send error notification email
            try:
                self._send_error_notification(str(e))
            except:
                pass

            sys.exit(1)

    def _load_last_run(self):
        """Load metadata from the last run."""
        if self.last_run_file.exists():
            try:
                with open(self.last_run_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not load last run data: {e}")

        return {}

    def _save_last_run(self, data):
        """Save metadata from this run."""
        try:
            with open(self.last_run_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved run metadata to {self.last_run_file}")
        except Exception as e:
            logger.error(f"Could not save last run data: {e}")

    def _send_error_notification(self, error_message):
        """Send an email notification when an error occurs."""
        logger.info("Sending error notification email...")

        try:
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            import smtplib

            msg = MIMEMultipart()
            msg['Subject'] = 'Twitter Daily Digest - Error'
            msg['From'] = Config.GMAIL_ADDRESS
            msg['To'] = Config.RECIPIENT_EMAIL

            body = f"""
The Twitter Daily Digest encountered an error:

{error_message}

Time: {datetime.now().isoformat()}

Please check the logs at: {Config.LOG_FILE}
"""

            msg.attach(MIMEText(body, 'plain'))

            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(Config.GMAIL_ADDRESS, Config.GMAIL_APP_PASSWORD)
                server.send_message(msg)

            logger.info("Error notification sent")

        except Exception as e:
            logger.error(f"Could not send error notification: {e}")


def main():
    """Main entry point."""
    digest = DailyDigest()
    digest.run()


if __name__ == "__main__":
    main()
