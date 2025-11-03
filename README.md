# Discord Bitcoinist AI RSS Summarizer 🤖📰

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An intelligent RSS feed bot that automatically fetches articles from Bitcoinist, generates AI-powered summaries using Pollinations AI, and posts them to Discord channels via webhooks. Perfect for keeping your community updated with the latest crypto news in a concise, digestible format.

## 🌟 Features

- **Automated RSS Monitoring**: Continuously monitors Bitcoinist RSS feed for new articles
- **AI-Powered Summaries**: Generates intelligent summaries using Pollinations AI API
- **Discord Integration**: Posts formatted embeds to Discord channels via webhooks
- **Customizable Prompts**: Easily customize AI behavior through external prompt files
- **Multi-Language Support**: Default prompts support Indonesian, easily customizable for any language
- **Docker Support**: Ready-to-deploy with Docker and Docker Compose
- **Persistent State**: Tracks processed articles to avoid duplicates
- **Rich Discord Embeds**: Includes article images, timestamps, and formatted content
- **Error Handling**: Robust error handling and logging for reliable operation
- **Rate Limiting**: Built-in delays to respect API limits

## 📋 Prerequisites

- Python 3.9 or higher
- Docker and Docker Compose (optional, for containerized deployment)
- Discord webhook URL
- Internet connection for RSS feed and API access

## 🚀 Quick Start

### Option 1: Docker Deployment (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/imamfahrudin/discord-bitcoinist-ai-rss-summarizer.git
   cd discord-bitcoinist-ai-rss-summarizer
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Configure your `.env` file**
   ```env
   DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_WEBHOOK_ID/YOUR_WEBHOOK_TOKEN
   DISCORD_CONTENT=New article alert! 📢 Check out the summary below 👇
   FOOTER_TEXT=© 2025 RSS Summarizer Bot. All rights reserved.
   FOOTER_ICON_URL=
   CONTENT_POSTFIX=
   ```

4. **Build and run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

5. **View logs**
   ```bash
   docker-compose logs -f
   ```

### Option 2: Local Python Deployment

1. **Clone the repository**
   ```bash
   git clone https://github.com/imamfahrudin/discord-bitcoinist-ai-rss-summarizer.git
   cd discord-bitcoinist-ai-rss-summarizer
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create and configure `.env` file** (see step 3 above)

5. **Run the bot**
   ```bash
   python app.py
   ```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DISCORD_WEBHOOK_URL` | Discord webhook URL for posting messages | - | ✅ Yes |
| `DISCORD_CONTENT` | Message content above the embed | New article alert! 📢... | ❌ No |
| `FOOTER_TEXT` | Footer text in the embed | © 2025 RSS Summarizer Bot... | ❌ No |
| `FOOTER_ICON_URL` | Footer icon URL (optional) | - | ❌ No |
| `CONTENT_POSTFIX` | Text to append after AI summary | - | ❌ No |

### Custom Prompts

The bot uses two customizable prompt files:

#### `system_prompt.txt`
Defines the AI assistant's behavior and output format requirements.

**Default:**
```
You are a helpful assistant that summarizes news articles strictly in the specified Indonesian format with bolded subheadings, without extra text or a title.
```

#### `user_prompt.txt`
Template for the article summarization request. Use `{content}` as placeholder for article content.

**Default:**
```
Summarize this news article in Indonesian with the following exact format:

**Ringkasan:**
> A brief one-paragraph summary that captures the essence of the news.

**Poin utama:**
- First main point
- Second main point
- And so on (at least 3-5 key points)

Do not add a title or any other extra text. Just provide the summary and main points. Article content: {content}
```

**Customization**: Simply edit these files to change the language, format, or style of summaries.

## 📁 Project Structure

```
discord-bitcoinist-ai-rss-summarizer/
├── app.py                  # Main application logic
├── requirements.txt        # Python dependencies
├── Dockerfile             # Docker image configuration
├── docker-compose.yml     # Docker Compose configuration
├── system_prompt.txt      # AI system prompt configuration
├── user_prompt.txt        # AI user prompt template
├── last_processed.txt     # Timestamp of last processed article (auto-generated)
├── .env                   # Environment variables (create from .env.example)
└── README.md             # This file
```

## 🔧 How It Works

1. **Initialization**: Bot loads configuration from environment variables and prompt files
2. **RSS Monitoring**: Fetches and parses the Bitcoinist RSS feed every 5 minutes
3. **New Article Detection**: Compares article timestamps with `last_processed.txt` to identify new articles
4. **AI Summarization**: Sends article content to Pollinations AI API with custom prompts
5. **Discord Posting**: Formats the summary as a rich embed and posts to Discord via webhook
6. **State Persistence**: Updates `last_processed.txt` with the latest article timestamp
7. **Loop**: Waits 5 minutes and repeats the process

## 📊 Discord Embed Format

The bot posts articles as rich Discord embeds with the following features:

- **Title**: Article headline (clickable link to original article)
- **Description**: AI-generated summary with key points
- **Image**: Featured article image (if available)
- **Color**: Custom purple accent (#9442FE)
- **Timestamp**: Article publication date and time
- **Footer**: Customizable footer text and optional icon

## 🛠️ Advanced Usage

### Changing RSS Feed Source

Edit the `feed_url` variable in `app.py`:

```python
feed_url = 'https://your-rss-feed-url.com/feed/'
```

### Adjusting Check Interval

Modify the sleep duration in `app.py` (default: 300 seconds / 5 minutes):

```python
time.sleep(300)  # Change to desired interval in seconds
```

### Custom AI Model Settings

The bot uses Pollinations AI with OpenAI-compatible endpoint. To adjust settings, modify the API payload in `app.py`:

```python
data = {"model": "openai", "messages": messages, "seed": 42}
```

## 📝 Logging

The bot provides detailed console logging:

- **[LOG]**: General information and status updates
- **[WARNING]**: Non-critical issues (e.g., missing prompt files)
- **[ERROR]**: Critical errors that require attention
- **[PROCESSING]**: Article processing status
- **[FATAL]**: Fatal errors that stop the bot

View logs in real-time:
```bash
# Docker
docker-compose logs -f

# Local Python
# Logs appear in the console where you ran python app.py
```

## 🐛 Troubleshooting

### Bot doesn't start
- **Issue**: Missing `DISCORD_WEBHOOK_URL`
- **Solution**: Ensure `.env` file exists with valid Discord webhook URL

### No summaries generated
- **Issue**: API connection failure
- **Solution**: Check internet connection and Pollinations AI API status

### Duplicate articles posted
- **Issue**: `last_processed.txt` not persisted
- **Solution**: Ensure file permissions allow writing to the directory

### Rate limiting errors
- **Issue**: Too many requests to Discord/API
- **Solution**: Increase sleep delays between operations in `app.py`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Bitcoinist](https://bitcoinist.com/) for the RSS feed
- [Pollinations AI](https://pollinations.ai/) for AI summarization
- [Discord](https://discord.com/) for webhook integration
- [feedparser](https://github.com/kurtmckee/feedparser) for RSS parsing

## 📧 Contact

**Repository**: [https://github.com/imamfahrudin/discord-bitcoinist-ai-rss-summarizer](https://github.com/imamfahrudin/discord-bitcoinist-ai-rss-summarizer)

**Issues**: [Report a bug or request a feature](https://github.com/imamfahrudin/discord-bitcoinist-ai-rss-summarizer/issues)

---

Made with ❤️ for the crypto community
