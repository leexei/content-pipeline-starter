# Content Pipeline Starter

A starter template for building automated content generation and publishing pipelines using Claude Code.

## Architecture

```
                    Content Pipeline Architecture

  +-----------+     +-------------+     +--------------+     +------------+
  |           |     |             |     |              |     |            |
  |   Input   +---->+ Processing  +---->+ Quality Gate +---->+ Publishing |
  |           |     |             |     |              |     |            |
  +-----------+     +-------------+     +--------------+     +------------+
       |                  |                   |                    |
  - Raw content      - Transform         - Caption length    - YouTube
  - Metadata         - Generate visuals   - Image dimensions  - Instagram
  - Platform config  - Apply templates    - Hashtag rules     - TikTok
                                          - Content policy    - Google Biz
                                          - GO / NO-GO
```

## Supported Platforms

| Platform                | Content Types        | API                          |
|-------------------------|----------------------|------------------------------|
| YouTube                 | Video, Shorts        | YouTube Data API v3          |
| Instagram               | Feed, Stories, Reels | Instagram Graph API          |
| TikTok                  | Video                | TikTok Content Posting API   |
| Google Business Profile | Posts, Photos        | Google My Business API       |

## Features

- **Multi-phase pipeline** - Modular phases (ingest, transform, generate, check, publish) that can be customized independently
- **Quality gates** - Automated validation against platform-specific rules before publishing
- **Retry logic** - Configurable retry with exponential backoff for transient failures
- **API integration** - Plug-and-play publisher modules for each platform
- **Platform config** - Centralized platform rules in `config/platforms.json`

## Project Structure

```
content-pipeline-starter/
├── src/
│   ├── pipeline.py          # Pipeline orchestrator
│   ├── quality_gate.py      # Quality gate checks
│   └── publishers/
│       ├── __init__.py
│       ├── youtube.py       # YouTube Data API publisher
│       ├── instagram.py     # Instagram Graph API publisher
│       └── tiktok.py        # TikTok Content Posting API publisher
├── config/
│   └── platforms.json       # Platform-specific rules
├── requirements.txt
└── LICENSE
```

## Getting Started

### Prerequisites

- Python 3.10+
- API credentials for your target platforms

### Installation

```bash
git clone https://github.com/leexei/content-pipeline-starter.git
cd content-pipeline-starter
pip install -r requirements.txt
```

### Configuration

1. Copy `config/platforms.json` and adjust rules for your use case.
2. Set up API credentials as environment variables:

```bash
export YOUTUBE_CLIENT_ID="your-client-id"
export YOUTUBE_CLIENT_SECRET="your-client-secret"
export INSTAGRAM_ACCESS_TOKEN="your-access-token"
export TIKTOK_CLIENT_KEY="your-client-key"
export TIKTOK_CLIENT_SECRET="your-client-secret"
```

### Usage

```python
from src.pipeline import Pipeline

pipeline = Pipeline()

content = {
    "title": "My First Post",
    "body": "Hello, world!",
    "media_path": "/path/to/image.jpg",
    "platforms": ["instagram", "tiktok"],
    "hashtags": ["#automation", "#contentcreation"],
}

result = pipeline.run(content)
print(result)
```

### Extending the Pipeline

Add a custom phase:

```python
from src.pipeline import Pipeline, Phase

class WatermarkPhase(Phase):
    def execute(self, content: dict) -> dict:
        # Add watermark to media
        content["media_path"] = add_watermark(content["media_path"])
        return content

pipeline = Pipeline()
pipeline.add_phase("watermark", WatermarkPhase(), after="generate_visuals")
pipeline.run(content)
```

Add a custom publisher:

```python
from src.publishers import BasePublisher

class ThreadsPublisher(BasePublisher):
    def publish(self, content: dict) -> dict:
        # Implement Threads API integration
        ...
```

## License

MIT License. See [LICENSE](LICENSE) for details.
