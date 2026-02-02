"""
AI-powered theme analysis using Google Gemini API.
Identifies trending topics and themes from collected tweets.
"""
import json
import logging
from google import genai
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ThemeAnalyzer:
    """Uses Google Gemini API to analyze tweets and identify themes."""

    def __init__(self):
        self.client = genai.Client(api_key=Config.GOOGLE_API_KEY)

    def analyze_tweets(self, tweets):
        """
        Analyze tweets and identify major themes/topics.

        Args:
            tweets: List of tweet dictionaries

        Returns:
            List of theme dictionaries with structure:
            [{
                'theme_name': str,
                'summary': str,
                'tweets': [tweet_dict, ...],
                'key_points': [str, ...]
            }]
        """
        if not tweets:
            logger.warning("No tweets to analyze")
            return []

        logger.info(f"Analyzing {len(tweets)} tweets for themes...")

        # Prepare tweet data for Gemini
        tweet_texts = []
        for i, tweet in enumerate(tweets):
            tweet_texts.append({
                'index': i,
                'author': tweet['author'],
                'username': tweet['username'],
                'text': tweet['text'],
                'engagement': f"{tweet['likes']} likes, {tweet['retweets']} retweets"
            })

        # Create the prompt for Gemini
        prompt = self._create_analysis_prompt(tweet_texts)

        try:
            # Call Gemini API
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )

            # Parse Gemini's response
            analysis_text = response.text
            themes = self._parse_analysis(analysis_text, tweets)

            logger.info(f"Identified {len(themes)} themes")
            return themes

        except Exception as e:
            logger.error(f"Error calling Gemini API: {e}")
            # Fallback: return ungrouped tweets
            return self._create_fallback_themes(tweets)

    def _create_analysis_prompt(self, tweet_texts):
        """Create the prompt for Gemini to analyze tweets."""
        tweets_json = json.dumps(tweet_texts, indent=2)

        prompt = f"""You are analyzing a collection of tweets from someone's Twitter timeline to identify the main themes and topics being discussed.

Here are the tweets:

{tweets_json}

Please analyze these tweets and:

1. Identify 3-5 major themes or topics that emerge from this collection
2. For each theme:
   - Give it a clear, concise name (2-4 words)
   - Write a 2-3 sentence summary of what's being discussed
   - List 2-4 key points or takeaways
   - Identify which tweet indices belong to this theme (by their index number)
3. Highlight any particularly viral or noteworthy tweets (high engagement)

Please respond in the following JSON format:

{{
  "themes": [
    {{
      "theme_name": "Theme Name",
      "summary": "2-3 sentence summary of this theme",
      "key_points": ["point 1", "point 2", "point 3"],
      "tweet_indices": [0, 1, 5, 8]
    }}
  ],
  "notable_tweets": [2, 7],
  "overall_summary": "One sentence about the overall vibe/topics of the day"
}}

Respond ONLY with valid JSON, no additional text."""

        return prompt

    def _parse_analysis(self, analysis_text, tweets):
        """Parse Gemini's JSON response into structured themes."""
        try:
            # Extract JSON from response (in case there's extra text)
            start = analysis_text.find('{')
            end = analysis_text.rfind('}') + 1
            json_str = analysis_text[start:end]

            data = json.loads(json_str)

            themes = []
            for theme_data in data.get('themes', []):
                # Get the tweets for this theme
                tweet_indices = theme_data.get('tweet_indices', [])
                theme_tweets = [tweets[i] for i in tweet_indices if i < len(tweets)]

                # Mark notable tweets
                notable_indices = data.get('notable_tweets', [])
                for tweet in theme_tweets:
                    tweet['is_notable'] = tweets.index(tweet) in notable_indices

                themes.append({
                    'theme_name': theme_data.get('theme_name', 'Untitled Theme'),
                    'summary': theme_data.get('summary', ''),
                    'key_points': theme_data.get('key_points', []),
                    'tweets': theme_tweets
                })

            # Store overall summary for later use
            self.overall_summary = data.get('overall_summary', '')

            return themes

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini: {e}")
            logger.debug(f"Response text: {analysis_text}")
            return self._create_fallback_themes(tweets)
        except Exception as e:
            logger.error(f"Error parsing analysis: {e}")
            return self._create_fallback_themes(tweets)

    def _create_fallback_themes(self, tweets):
        """Create a simple fallback theme when analysis fails."""
        logger.info("Using fallback theme grouping")
        return [{
            'theme_name': 'Twitter Timeline',
            'summary': f'A collection of {len(tweets)} tweets from your timeline.',
            'key_points': ['Unable to analyze themes automatically'],
            'tweets': tweets
        }]


def main():
    """Test the theme analyzer."""
    # Sample tweets for testing
    sample_tweets = [
        {
            'author': 'John Doe',
            'username': 'johndoe',
            'text': 'Just finished reading about the latest AI developments. Mind-blowing stuff!',
            'timestamp': '2024-01-15T10:30:00Z',
            'url': 'https://twitter.com/johndoe/status/123',
            'likes': 42,
            'retweets': 8,
            'tweet_id': '123'
        },
        {
            'author': 'Jane Smith',
            'username': 'janesmith',
            'text': 'New Python release is here! Lots of performance improvements.',
            'timestamp': '2024-01-15T11:00:00Z',
            'url': 'https://twitter.com/janesmith/status/124',
            'likes': 156,
            'retweets': 34,
            'tweet_id': '124'
        }
    ]

    analyzer = ThemeAnalyzer()
    themes = analyzer.analyze_tweets(sample_tweets)

    print("\nIdentified Themes:")
    print("=" * 60)
    for theme in themes:
        print(f"\nTheme: {theme['theme_name']}")
        print(f"Summary: {theme['summary']}")
        print(f"Tweets: {len(theme['tweets'])}")


if __name__ == "__main__":
    main()
