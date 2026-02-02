# Twitter Daily Digest

Automatically scrape tweets from your Twitter timeline, analyze trending themes with AI, and receive a beautifully formatted daily digest in your inbox.

## Features

- **Browser Automation**: Uses Playwright to scrape your Twitter timeline (no official API required)
- **AI-Powered Analysis**: Leverages Google Gemini AI to identify themes and trends from tweets
- **Beautiful Email Digests**: Sends formatted HTML emails with grouped themes and key insights
- **Automated Scheduling**: Runs daily via launchd/cron
- **Smart Deduplication**: Tracks processed tweets to avoid duplicates

## Prerequisites

- Python 3.8 or higher
- macOS (for launchd scheduling) or any OS (for cron)
- Gmail account (for sending emails)
- Google API key (for Gemini AI - free tier available)
- Twitter/X account

## Setup Instructions

### 1. Install Dependencies

**Note**: This project requires Python 3.8 or higher.

```bash
cd /Users/mirandazhao/twitter-digest

# Create a virtual environment (requires Python 3.8+)
python3 -m venv venv

# Activate the environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
playwright install chromium
```

**If your system Python is older than 3.8**, install a newer version first:
```bash
# macOS with Homebrew
brew install python@3.11
/usr/local/bin/python3.11 -m venv venv
```

**Important**: Always activate the virtual environment (`source venv/bin/activate`) before running any scripts.

### 2. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` and add:

```bash
# Get from: https://aistudio.google.com/apikey
GOOGLE_API_KEY=your-api-key-here

# Your Gmail address
GMAIL_ADDRESS=your.email@gmail.com

# Generate from: https://myaccount.google.com/apppasswords
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx

# Where to receive the digest
RECIPIENT_EMAIL=your.email@gmail.com

# When to send (24-hour format)
DIGEST_TIME=08:00
```

#### Getting Required Credentials:

**Google Gemini API Key (Free):**
1. Go to https://aistudio.google.com/apikey
2. Sign in with your Google account
3. Click "Create API Key"

**Gmail App Password:**
1. Go to https://myaccount.google.com/apppasswords
2. Select "Mail" and "Mac" (or "Other")
3. Generate a 16-character app password
4. Use this password in your `.env` file (include spaces as shown)

### 3. Authenticate with Twitter

Run the setup script to authenticate with Twitter:

```bash
python twitter_scraper.py --setup
```

This will:
- Open a browser window
- Navigate to Twitter login
- Wait for you to log in manually
- Save your session for future use

**Important**: You only need to do this once. The session is saved and reused for automated runs.

### 4. Test the System

Test the scraper:

```bash
python twitter_scraper.py --test
```

Test the full workflow manually:

```bash
python daily_digest.py
```

This should:
1. Scrape tweets from your "Following" timeline
2. Analyze themes with Gemini AI
3. Send you an email digest
4. Log results to `logs/digest.log`

Check your inbox for the digest email!

### 5. Set Up Automated Scheduling

#### Option A: macOS launchd (Recommended for Mac)

Create a launchd plist file:

```bash
# The plist file will be created in the next step
```

See the "Scheduler Setup" section below for the complete plist configuration.

#### Option B: Cron (Cross-platform)

Add to your crontab:

```bash
crontab -e
```

Add this line (runs daily at 8:00 AM):

```
0 8 * * * /Users/mirandazhao/twitter-digest/venv/bin/python /Users/mirandazhao/twitter-digest/daily_digest.py >> /Users/mirandazhao/twitter-digest/logs/cron.log 2>&1
```

## Project Structure

```
twitter-digest/
├── config.py              # Configuration management
├── twitter_scraper.py     # Playwright-based Twitter scraper
├── theme_analyzer.py      # Gemini AI theme analysis
├── email_sender.py        # Gmail SMTP email sender
├── daily_digest.py        # Main orchestrator (entry point)
├── requirements.txt       # Python dependencies
├── .env                   # Your credentials (git-ignored)
├── .env.example          # Template for credentials
├── README.md             # This file
├── data/
│   ├── session.json      # Saved Twitter session
│   └── last_run.json     # Metadata from last run
└── logs/
    └── digest.log        # Execution logs
```

## Usage

### Manual Run

```bash
python daily_digest.py
```

### Re-authenticate Twitter

If your session expires:

```bash
python twitter_scraper.py --setup
```

### Test Components Individually

```bash
# Test scraper
python twitter_scraper.py --test

# Test theme analyzer
python theme_analyzer.py

# Test email sender
python email_sender.py
```

### View Logs

```bash
tail -f logs/digest.log
```

## Scheduler Setup (macOS launchd)

Create the launchd plist file at `~/Library/LaunchAgents/com.user.twitter-digest.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.twitter-digest</string>

    <key>ProgramArguments</key>
    <array>
        <string>/Users/mirandazhao/twitter-digest/venv/bin/python</string>
        <string>/Users/mirandazhao/twitter-digest/daily_digest.py</string>
    </array>

    <key>WorkingDirectory</key>
    <string>/Users/mirandazhao/twitter-digest</string>

    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>8</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>

    <key>StandardOutPath</key>
    <string>/Users/mirandazhao/twitter-digest/logs/launchd.log</string>

    <key>StandardErrorPath</key>
    <string>/Users/mirandazhao/twitter-digest/logs/launchd-error.log</string>

    <key>RunAtLoad</key>
    <false/>
</dict>
</plist>
```

Load the job:

```bash
launchctl load ~/Library/LaunchAgents/com.user.twitter-digest.plist
```

Verify it's loaded:

```bash
launchctl list | grep twitter-digest
```

## Troubleshooting

### Session Expired

If you get authentication errors:
```bash
python twitter_scraper.py --setup
```

### Email Not Sending

- Verify Gmail app password is correct
- Check that 2FA is enabled on your Gmail account
- Review logs: `tail -f logs/digest.log`

### No Tweets Found

- Check that you're logged in to Twitter (run `--setup` again)
- Verify your Twitter timeline has recent tweets
- Check `LOOKBACK_HOURS` in `.env` (default is 24 hours)

### Gemini API Errors

- Verify `GOOGLE_API_KEY` is correct
- Check your API usage at https://aistudio.google.com/
- Review error in `logs/digest.log`

### Scheduler Not Running

For launchd:
```bash
# Check job status
launchctl list | grep twitter-digest

# View logs
tail -f logs/launchd.log
tail -f logs/launchd-error.log

# Restart job
launchctl unload ~/Library/LaunchAgents/com.user.twitter-digest.plist
launchctl load ~/Library/LaunchAgents/com.user.twitter-digest.plist
```

For cron:
```bash
# View cron logs
tail -f logs/cron.log

# Verify crontab
crontab -l
```

## Customization

### Change Digest Time

Edit `.env`:
```bash
DIGEST_TIME=09:30
```

And update the launchd plist or crontab accordingly.

### Adjust Tweet Collection

Edit `.env`:
```bash
# Collect more tweets
MAX_TWEETS=200

# Look back further
LOOKBACK_HOURS=48
```

### Modify Email Template

Edit the HTML template in `email_sender.py` (search for the `_create_html_content` method).

## Security Notes

- Never commit your `.env` file to version control
- Use Gmail app passwords, not your main password
- Keep your Google API key secure
- The browser profile (`data/browser_profile/`) contains authentication data - keep it private

## Cost Estimates

- **Google Gemini API**: Free tier available (sufficient for daily digest use)
- **Gmail**: Free
- **Playwright/Hosting**: Free if running locally

## Future Enhancements

- Web dashboard to view past digests
- Configurable filters (exclude users, keywords)
- Multiple digest formats (Slack, Discord)
- Sentiment analysis
- Database storage for historical search

## License

MIT

## Support

For issues or questions, check the logs first:
```bash
tail -f logs/digest.log
```

Happy digesting!

---

## Development Journey

This project was built iteratively with AI assistance (Claude). See [CASE_STUDY.md](CASE_STUDY.md) for a detailed walkthrough of the development process, including:

- **Planning phase**: Choosing between Docker vs local, selecting AI providers, architecture decisions
- **Implementation challenges**: Browser automation detection, API migrations, rate limits
- **Key lessons learned**: Persistent browser contexts, testing in isolation, handling deprecations

### Major Pivots During Development

| Original Plan | Final Implementation | Reason |
|--------------|---------------------|--------|
| Conda environment | Python venv | Simpler, fewer issues |
| Anthropic Claude API | Google Gemini API | Free tier available |
| Default Twitter feed | "Following" tab only | User wanted only followed accounts |
| Standard Playwright | Persistent browser context | Bypass automation detection |

### Tech Stack Evolution

```
Planning → Anthropic + Conda + Chromium
   ↓
Final    → Gemini + venv + Persistent Chrome Context
```

The modular design made these pivots straightforward - each component is independent and swappable.
