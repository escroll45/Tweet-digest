#!/usr/bin/env python3
"""
Tweet Digest - AI-powered Twitter/X post summarization tool
Uses Claude to analyze tweets and generate insightful digests.
"""

import anthropic
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def load_tweets(source: str) -> list[dict]:
    """Load tweets from a JSON file or stdin."""
    if source == "-":
        data = json.load(sys.stdin)
    else:
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {source}")
        with open(path) as f:
            data = json.load(f)

    # Support both {"tweets": [...]} and bare [...] formats
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "tweets" in data:
        return data["tweets"]
    raise ValueError("Invalid format: expected a list of tweets or {'tweets': [...]}")


def format_tweets_for_prompt(tweets: list[dict]) -> str:
    """Format tweets into a readable block for Claude."""
    lines = []
    for i, tweet in enumerate(tweets, 1):
        author = tweet.get("author", "Unknown")
        handle = tweet.get("handle", "")
        text = tweet.get("text", "")
        date = tweet.get("date", "")
        likes = tweet.get("likes", 0)
        retweets = tweet.get("retweets", 0)

        handle_str = f" (@{handle})" if handle else ""
        date_str = f" · {date}" if date else ""
        engagement_str = f" [❤ {likes}  🔁 {retweets}]" if (likes or retweets) else ""

        lines.append(f"[{i}] {author}{handle_str}{date_str}{engagement_str}")
        lines.append(f"    {text}")
        lines.append("")
    return "\n".join(lines)


def generate_digest(tweets: list[dict], client: anthropic.Anthropic, style: str = "markdown") -> str:
    """Use Claude to generate an intelligent digest of tweets."""
    tweet_block = format_tweets_for_prompt(tweets)
    total = len(tweets)
    today = datetime.now().strftime("%B %d, %Y")

    system_prompt = f"""You are an expert social media analyst who creates insightful, well-structured digests from collections of tweets/posts. Your digests are concise, readable, and highlight the most important signals from the content.

Today's date is {today}. You are generating a digest of {total} tweets."""

    user_prompt = f"""Analyze these {total} tweets and generate a comprehensive digest.

TWEETS:
{tweet_block}

Generate a digest in {style} format that includes:

1. **Executive Summary** (2–3 sentences capturing the overall pulse)
2. **Key Themes** (3–5 major topics/themes found in the tweets, with brief explanations)
3. **Notable Highlights** (the 3–5 most interesting, insightful, or impactful individual tweets — quote them directly using their number like "[1]")
4. **Sentiment Overview** (overall tone: positive/negative/mixed/neutral, and why)
5. **Trending Topics & Hashtags** (if any appear frequently)
6. **Key Takeaways** (3 bullet points of actionable or interesting insights)

Keep the digest readable and scannable. Use clear headers. Be specific — reference actual content from the tweets rather than being generic."""

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        result = stream.get_final_message()

    # Extract text content from the response
    text_blocks = [block.text for block in result.content if block.type == "text"]
    return "\n".join(text_blocks)


def generate_topic_clusters(tweets: list[dict], client: anthropic.Anthropic) -> dict:
    """Group tweets into topic clusters using Claude."""
    tweet_block = format_tweets_for_prompt(tweets)

    prompt = f"""Analyze these tweets and group them by topic.

TWEETS:
{tweet_block}

Return a JSON object where:
- Each key is a topic name (short, descriptive, title-case)
- Each value is a list of tweet numbers (integers) that belong to that topic

Example: {{"AI & Technology": [1, 3, 7], "Politics": [2, 4], "Sports": [5, 6]}}

Return ONLY the JSON object, no other text."""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = "\n".join(text.split("\n")[1:])
    if text.endswith("```"):
        text = "\n".join(text.split("\n")[:-1])

    return json.loads(text)


def print_digest(digest: str, output_file: str | None = None):
    """Print digest to stdout or write to a file."""
    if output_file:
        path = Path(output_file)
        path.write_text(digest, encoding="utf-8")
        print(f"Digest written to: {path.resolve()}")
    else:
        print(digest)


def main():
    parser = argparse.ArgumentParser(
        description="Tweet Digest — AI-powered tweet summarization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s sample_tweets.json
  %(prog)s sample_tweets.json --output digest.md
  %(prog)s sample_tweets.json --style plain
  %(prog)s sample_tweets.json --clusters
  cat tweets.json | %(prog)s -
        """,
    )
    parser.add_argument(
        "input",
        help="Path to JSON file with tweets, or '-' to read from stdin",
    )
    parser.add_argument(
        "--output", "-o",
        help="Write digest to this file (default: stdout)",
    )
    parser.add_argument(
        "--style",
        choices=["markdown", "plain"],
        default="markdown",
        help="Output format style (default: markdown)",
    )
    parser.add_argument(
        "--clusters",
        action="store_true",
        help="Also generate topic clusters and show tweet groupings",
    )
    parser.add_argument(
        "--api-key",
        help="Anthropic API key (overrides ANTHROPIC_API_KEY env var)",
    )

    args = parser.parse_args()

    # Initialize client
    client_kwargs = {}
    if args.api_key:
        client_kwargs["api_key"] = args.api_key
    client = anthropic.Anthropic(**client_kwargs)

    # Load tweets
    try:
        tweets = load_tweets(args.input)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
        print(f"Error loading tweets: {e}", file=sys.stderr)
        sys.exit(1)

    if not tweets:
        print("No tweets found in input.", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded {len(tweets)} tweets. Generating digest...", file=sys.stderr)

    # Generate digest
    digest_parts = []

    if args.style == "markdown":
        digest_parts.append(f"# Tweet Digest — {datetime.now().strftime('%B %d, %Y')}")
        digest_parts.append(f"*{len(tweets)} tweets analyzed*\n")

    digest = generate_digest(tweets, client, style=args.style)
    digest_parts.append(digest)

    # Optionally generate topic clusters
    if args.clusters:
        print("Generating topic clusters...", file=sys.stderr)
        clusters = generate_topic_clusters(tweets, client)

        if args.style == "markdown":
            digest_parts.append("\n---\n")
            digest_parts.append("## Topic Clusters\n")
            for topic, tweet_nums in sorted(clusters.items()):
                digest_parts.append(f"### {topic}")
                for num in tweet_nums:
                    if 1 <= num <= len(tweets):
                        t = tweets[num - 1]
                        author = t.get("author", "Unknown")
                        text = t.get("text", "")
                        preview = text[:100] + ("..." if len(text) > 100 else "")
                        digest_parts.append(f"- **[{num}]** {author}: {preview}")
                digest_parts.append("")
        else:
            digest_parts.append("\n\nTOPIC CLUSTERS:")
            for topic, tweet_nums in sorted(clusters.items()):
                digest_parts.append(f"\n{topic}: tweets {tweet_nums}")

    full_digest = "\n".join(digest_parts)
    print_digest(full_digest, args.output)


if __name__ == "__main__":
    main()
