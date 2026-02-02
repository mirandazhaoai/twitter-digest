# Twitter Daily Digest: A Case Study

## Project Overview

**Goal**: Build an automated system that scrapes tweets from a Twitter timeline, analyzes them for themes using AI, and sends a daily email digest.

**Timeline**: 2 sessions - initial planning/setup + debugging/adaptation

---

## Session 1: Planning & Initial Setup

### Discovery Questions

Before writing any code, I asked clarifying questions to understand requirements and constraints:

1. **Infrastructure**: "Do you want to run this in Docker or directly on your laptop?"
   - *Decision*: Local laptop (simpler, no container overhead)

2. **Scheduling**: "How do you want to schedule the daily runs?"
   - *Decision*: macOS launchd (native, reliable)

3. **AI Provider**: "Which AI service for theme analysis?"
   - *Decision*: Anthropic Claude API (initial choice)

4. **Email Service**: "How do you want to send emails?"
   - *Decision*: Gmail SMTP with app passwords

5. **Browser Automation**: "For scraping Twitter without an API..."
   - *Decision*: Playwright (modern, reliable)

### Initial Architecture

```
twitter-digest/
├── config.py              # Environment variable management
├── twitter_scraper.py     # Playwright browser automation
├── theme_analyzer.py      # AI-powered theme extraction
├── email_sender.py        # Gmail SMTP integration
├── daily_digest.py        # Main orchestrator
├── requirements.txt       # Dependencies
└── .env                   # Credentials (git-ignored)
```

### Why This Design?

- **Modular**: Each component is independent and testable
- **Simple**: No database, no web server, just Python scripts
- **Portable**: Uses environment variables for all secrets
- **Maintainable**: Clear separation of concerns

---

## Session 2: Real-World Debugging

### Issue 1: Python Version Too Old

**Problem**: System Python was 3.7.7, but Playwright requires 3.8+

**Symptoms**:
```
ERROR: No matching distribution found for playwright>=1.40.0
```

**Solution**:
1. Updated Homebrew (had shallow clone issues)
2. Installed Python 3.11 via Homebrew
3. Created venv with new Python: `/usr/local/bin/python3.11 -m venv venv`

**Lesson**: Always check Python version compatibility before installing dependencies.

---

### Issue 2: Switching from Conda to venv

**Problem**: User wanted to stop using Conda due to environment issues

**Discovery**: No conda-specific files existed (no `environment.yml`), only pip-compatible `requirements.txt`

**Changes Required**:
- Update README documentation only
- Create venv instead of conda environment
- Update scheduler paths to use venv Python

**Lesson**: Good dependency management (using `requirements.txt`) makes switching environments easy.

---

### Issue 3: Browser Automation Blocked

**Problem**: Twitter showed "This browser or app may not be secure" during login

**Root Cause**: Playwright's bundled Chromium is detected as automated

**Attempts**:
1. `channel="chrome"` - Use installed Chrome (timed out)
2. Firefox browser - Same detection issue
3. Anti-detection args - Partial improvement

**Final Solution**: Persistent browser context
```python
context = p.chromium.launch_persistent_context(
    user_data_dir=str(user_data_dir),
    headless=False,
    args=[
        '--disable-blink-features=AutomationControlled',
        '--no-first-run',
        '--no-default-browser-check',
    ],
)
```

**Why It Works**: Persistent context stores browser profile like a real user, making it indistinguishable from normal Chrome usage.

**Lesson**: Browser automation detection is sophisticated. Persistent contexts with user data directories are more reliable than fresh browser instances.

---

### Issue 4: Scraper Used Different Browser Settings

**Problem**: Authentication worked, but scraping timed out

**Root Cause**: `setup_authentication()` used persistent context, but `scrape_timeline()` used regular browser launch

**Solution**: Made both methods use the same persistent browser profile

**Lesson**: Consistency matters. If authentication saves state one way, retrieval must use the same method.

---

### Issue 5: API Cost Concerns

**Problem**: User had Claude Pro subscription but learned API is separate billing

**Clarification**:
- Claude Pro ($20/month) = Web interface access
- Anthropic API = Pay-per-token, separate billing

**Solution**: Switched to Google Gemini API (free tier available)

**Changes**:
- `requirements.txt`: `anthropic` → `google-genai`
- `config.py`: `ANTHROPIC_API_KEY` → `GOOGLE_API_KEY`
- `theme_analyzer.py`: Complete rewrite for Gemini SDK

**Lesson**: Subscription products and APIs are often separate. Always clarify billing before implementation.

---

### Issue 6: Deprecated Package

**Problem**: `google-generativeai` package showed deprecation warning

**Symptoms**:
```
FutureWarning: All support for the `google.generativeai` package has ended.
Please switch to the `google.genai` package.
```

**Solution**: Migrated to new `google-genai` package with updated syntax:
```python
# Old
import google.generativeai as genai
genai.configure(api_key=key)
model = genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_content(prompt)

# New
from google import genai
client = genai.Client(api_key=key)
response = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
```

**Lesson**: APIs evolve. Check for deprecation warnings and migrate proactively.

---

### Issue 7: Model Not Found

**Problem**: `gemini-1.5-flash` returned 404 error

**Solution**: Listed available models and found working one:
```python
for model in client.models.list():
    print(model.name)
```

**Result**: Used `gemini-2.5-flash` which was available

**Lesson**: Don't hardcode model names from documentation. Query available models dynamically or check current docs.

---

### Issue 8: Rate Limits

**Problem**: `gemini-2.0-flash` returned 429 quota exceeded

**Symptoms**: `limit: 0` in error (unusual)

**Solution**: Switched to `gemini-2.5-flash` which had available quota

**Lesson**: Free tiers have limits. Have fallback models or implement retry logic.

---

### Issue 9: Wrong Tweet Feed

**Problem**: Digest included tweets from accounts not followed (Elon Musk)

**Root Cause**: Twitter's default "For You" feed is algorithmic, not chronological

**Solution**: Added click on "Following" tab:
```python
page.goto("https://twitter.com/home", timeout=90000, wait_until="domcontentloaded")
time.sleep(2)
following_tab = page.locator('text="Following"').first
following_tab.click()
```

**Lesson**: Understand the product you're scraping. Default views may not match user expectations.

---

## Key Takeaways

### Planning Phase Value
- Asking questions upfront prevented building unwanted features
- Understanding constraints (laptop vs Docker) shaped the architecture
- Identifying dependencies early (Python version, API choices) reduced surprises

### Debugging Strategies
1. **Read error messages carefully** - They often contain the solution
2. **Test components in isolation** - `python -c "..."` for quick API tests
3. **Check versions** - Python, packages, API models all have compatibility requirements
4. **Use persistent state** - Browser profiles, session files maintain context

### Adaptability
- Original plan: Anthropic Claude API
- Final solution: Google Gemini API
- The modular design made this switch straightforward (only 4 files changed)

---

## Final Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11 |
| Environment | venv |
| Browser Automation | Playwright (Chromium) |
| AI Analysis | Google Gemini 2.5 Flash |
| Email | Gmail SMTP |
| Scheduling | macOS launchd |

---

## Time Investment

- **Session 1 (Planning + Setup)**: Initial architecture, file creation, documentation
- **Session 2 (Debugging)**: ~1 hour of iterative problem-solving

Most debugging time was spent on browser automation detection - a common challenge with web scraping that's difficult to anticipate without hands-on testing.
