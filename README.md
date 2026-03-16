# Tweet Digest

AI-powered Twitter/X post summarization tool using Claude. Feed it a collection of tweets and get back an insightful, structured digest with key themes, highlights, sentiment analysis, and takeaways.

## Features

- **Smart Summarization** — Claude analyzes tweet collections and surfaces what matters
- **Theme Extraction** — Identifies 3–5 major topics across your tweet set
- **Notable Highlights** — Picks the most impactful individual tweets with direct quotes
- **Sentiment Analysis** — Overall tone assessment with reasoning
- **Topic Clustering** — Optionally groups tweets by subject
- **Flexible Input** — JSON file or stdin; works with any tweet/post content
- **Output Options** — Markdown or plain text; stdout or file

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_api_key_here
```

## Usage

```bash
# Basic digest from sample file
python tweet_digest.py sample_tweets.json

# Save to a markdown file
python tweet_digest.py sample_tweets.json --output digest.md

# Include topic clusters
python tweet_digest.py sample_tweets.json --clusters

# Plain text output
python tweet_digest.py sample_tweets.json --style plain

# Read from stdin
cat my_tweets.json | python tweet_digest.py -
```

## Input Format

Provide a JSON file with either a bare array or a `{"tweets": [...]}` wrapper:

```json
{
  "tweets": [
    {
      "author": "Jane Doe",
      "handle": "janedoe",
      "date": "2024-03-15",
      "text": "Your tweet text here",
      "likes": 1200,
      "retweets": 340
    }
  ]
}
```

Required field: `text`
Optional fields: `author`, `handle`, `date`, `likes`, `retweets`

## Example Output

```markdown
# Tweet Digest — March 15, 2024
*12 tweets analyzed*

## Executive Summary
The tweets reflect a tech-focused community deeply engaged in AI development...

## Key Themes
### 1. AI Capabilities & Limitations
...

## Notable Highlights
**[7]** Demis Hassabis on AlphaFold's impact...
```

## Options

| Flag | Description |
|------|-------------|
| `--output FILE` | Write to file instead of stdout |
| `--style markdown\|plain` | Output format (default: markdown) |
| `--clusters` | Add topic clustering section |
| `--api-key KEY` | Anthropic API key (overrides env var) |
