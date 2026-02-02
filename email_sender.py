"""
Email sender for Twitter daily digest.
Formats themes into HTML email and sends via Gmail SMTP.
"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EmailSender:
    """Sends formatted digest emails via Gmail SMTP."""

    def __init__(self):
        self.gmail_address = Config.GMAIL_ADDRESS
        self.gmail_password = Config.GMAIL_APP_PASSWORD
        self.recipient = Config.RECIPIENT_EMAIL

    def send_digest(self, themes, total_tweets, overall_summary=""):
        """
        Send the daily digest email.

        Args:
            themes: List of theme dictionaries from ThemeAnalyzer
            total_tweets: Total number of tweets processed
            overall_summary: Optional overall summary from analysis

        Returns:
            True if email sent successfully, False otherwise
        """
        logger.info(f"Preparing to send digest email to {self.recipient}...")

        try:
            # Create email
            msg = MIMEMultipart('alternative')
            msg['Subject'] = self._create_subject()
            msg['From'] = self.gmail_address
            msg['To'] = self.recipient

            # Create HTML content
            html_content = self._create_html_content(themes, total_tweets, overall_summary)

            # Attach HTML
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)

            # Send email via Gmail SMTP
            logger.info("Connecting to Gmail SMTP...")
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(self.gmail_address, self.gmail_password)
                server.send_message(msg)

            logger.info("Digest email sent successfully!")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def _create_subject(self):
        """Create email subject line with today's date."""
        date_str = datetime.now().strftime("%B %d, %Y")
        return f"Your Twitter Digest for {date_str}"

    def _create_html_content(self, themes, total_tweets, overall_summary):
        """Create HTML email content."""
        date_str = datetime.now().strftime("%A, %B %d, %Y")

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f8fa;
        }}
        .header {{
            background: linear-gradient(135deg, #1da1f2 0%, #0d8bd9 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
        }}
        .header p {{
            margin: 10px 0 0 0;
            opacity: 0.9;
        }}
        .summary-box {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 25px;
            border-left: 4px solid #1da1f2;
        }}
        .theme {{
            background: white;
            padding: 25px;
            margin-bottom: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .theme-header {{
            border-bottom: 2px solid #1da1f2;
            padding-bottom: 10px;
            margin-bottom: 15px;
        }}
        .theme-name {{
            color: #1da1f2;
            font-size: 24px;
            font-weight: bold;
            margin: 0 0 10px 0;
        }}
        .theme-summary {{
            color: #555;
            font-size: 16px;
            margin: 10px 0;
        }}
        .key-points {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin: 15px 0;
        }}
        .key-points h4 {{
            margin: 0 0 10px 0;
            color: #333;
        }}
        .key-points ul {{
            margin: 0;
            padding-left: 20px;
        }}
        .key-points li {{
            margin: 5px 0;
        }}
        .tweet {{
            border-left: 3px solid #e1e8ed;
            padding: 15px;
            margin: 15px 0;
            background: #f8f9fa;
            border-radius: 5px;
        }}
        .tweet.notable {{
            border-left-color: #ffd700;
            background: #fffbf0;
        }}
        .tweet-author {{
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
        }}
        .tweet-username {{
            color: #657786;
            font-size: 14px;
        }}
        .tweet-text {{
            margin: 10px 0;
            color: #14171a;
            white-space: pre-wrap;
        }}
        .tweet-meta {{
            color: #657786;
            font-size: 14px;
            margin-top: 10px;
        }}
        .tweet-link {{
            color: #1da1f2;
            text-decoration: none;
            font-size: 14px;
        }}
        .tweet-link:hover {{
            text-decoration: underline;
        }}
        .stats {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            margin-top: 30px;
            color: #657786;
        }}
        .notable-badge {{
            background: #ffd700;
            color: #333;
            padding: 3px 8px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: bold;
            margin-left: 10px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Your Twitter Digest</h1>
        <p>{date_str}</p>
    </div>
"""

        # Add overall summary if available
        if overall_summary:
            html += f"""
    <div class="summary-box">
        <strong>Today's Overview:</strong> {overall_summary}
    </div>
"""

        # Add each theme
        for theme in themes:
            html += f"""
    <div class="theme">
        <div class="theme-header">
            <h2 class="theme-name">{theme['theme_name']}</h2>
        </div>
        <p class="theme-summary">{theme['summary']}</p>
"""

            # Add key points if available
            if theme.get('key_points'):
                html += """
        <div class="key-points">
            <h4>Key Points:</h4>
            <ul>
"""
                for point in theme['key_points']:
                    html += f"                <li>{point}</li>\n"

                html += """
            </ul>
        </div>
"""

            # Add tweets for this theme
            for tweet in theme['tweets']:
                notable_class = ' notable' if tweet.get('is_notable') else ''
                notable_badge = '<span class="notable-badge">TRENDING</span>' if tweet.get('is_notable') else ''

                html += f"""
        <div class="tweet{notable_class}">
            <div class="tweet-author">
                {tweet['author']}{notable_badge}
                <span class="tweet-username">@{tweet['username']}</span>
            </div>
            <div class="tweet-text">{tweet['text']}</div>
            <div class="tweet-meta">
                {tweet['likes']} likes · {tweet['retweets']} retweets
                · <a href="{tweet['url']}" class="tweet-link">View on Twitter</a>
            </div>
        </div>
"""

            html += """
    </div>
"""

        # Add footer stats
        html += f"""
    <div class="stats">
        <p>📊 Digest Statistics</p>
        <p>{len(themes)} themes identified from {total_tweets} tweets</p>
        <p style="margin-top: 20px; font-size: 12px;">
            Generated by Twitter Daily Digest · Powered by Claude
        </p>
    </div>
</body>
</html>
"""

        return html


def main():
    """Test the email sender with sample data."""
    sample_themes = [{
        'theme_name': 'AI Developments',
        'summary': 'Major breakthroughs in artificial intelligence.',
        'key_points': ['New models released', 'Performance improvements'],
        'tweets': [{
            'author': 'John Doe',
            'username': 'johndoe',
            'text': 'Just finished reading about the latest AI developments. Mind-blowing stuff!',
            'url': 'https://twitter.com/johndoe/status/123',
            'likes': 42,
            'retweets': 8,
            'is_notable': True
        }]
    }]

    sender = EmailSender()
    success = sender.send_digest(sample_themes, 10, "A day of exciting tech news!")
    print(f"Email sent: {success}")


if __name__ == "__main__":
    main()
