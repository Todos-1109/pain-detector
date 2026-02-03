# Pain Detector

CLI tool for analyzing Reddit discussions to identify common pain points and unmet needs in specific communities.

## Purpose

This is a **personal research tool** designed to:
- Collect public posts from business/entrepreneurship subreddits
- Identify patterns in user-expressed problems and frustrations
- Generate reports summarizing common pain points

The tool is **read-only** — it only fetches public data and never posts, comments, or interacts with Reddit users.

## How It Works
```
1. COLLECT  → Fetch public posts via Reddit API (read-only)
2. FILTER   → Identify posts containing pain markers
3. EXTRACT  → Structure pain points using NLP
4. GROUP    → Cluster similar problems
5. REPORT   → Generate markdown summary
```

## Responsible Use

- **Read-only access**: No posting, commenting, or voting
- **Rate limited**: Respects Reddit API guidelines
- **Public data only**: Only analyzes publicly available posts
- **No user tracking**: Does not analyze user profiles or behavior
- **Manual execution**: Not automated or scheduled

## Target Subreddits

Business and entrepreneurship communities only:
- r/SaaS
- r/startups
- r/Entrepreneur
- r/smallbusiness

## Installation
```bash
git clone https://github.com/YOUR_USERNAME/pain-detector.git
cd pain-detector
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Configuration

Copy `.env.example` to `.env` and add your API credentials:
```bash
cp .env.example .env
```

## Usage
```bash
# Full analysis pipeline
pain-detector analyze SaaS --limit 500 --top 10

# Step by step
pain-detector collect SaaS --limit 500
pain-detector filter
pain-detector extract
pain-detector group
pain-detector report --top 10
```

## License

MIT
