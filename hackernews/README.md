# AI Browse

An AI-powered web browsing and summarization tool built for learning. This project demonstrates how to combine browser automation, HTML parsing, and LLM integration with clean, swappable abstractions.

## Features

- 🌐 **Browser Automation**: Playwright-based web scraping with easy-to-swap interface
- 🔍 **HTML Parsing**: BeautifulSoup for structured data extraction
- 🤖 **AI Summarization**: LLM integration (Ollama by default, Gemini supported)
- 🎯 **Hacker News Support**: Built-in parser for HN top stories
- � **Smart Storage**: SQLite database with AI-extracted metadata (categories, technologies)
- �🔧 **Extensible**: Clean abstractions make it easy to add new sites and providers

## Architecture

The project is built with **abstraction layers** that make components easily swappable:

```
┌─────────────────────────────────────────────────┐
│                  CLI Interface                   │
│                  (cli.py)                        │
└───────────────────┬─────────────────────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
┌───────▼──────┐        ┌──────▼──────┐
│   Browser    │        │     AI      │
│  (browser.py)│        │   (ai.py)   │
│              │        │             │
│ - Playwright │        │ - Ollama    │
│ - Selenium   │        │ - Gemini    │
│ - Browserbase│        │ - OpenAI    │
│              │        │ - Claude    │
└──────┬───────┘        └─────────────┘
       │
┌──────▼────────┐
│    Parser     │
│  (parser.py)  │
│               │
│ - HackerNews  │
│ - Reddit      │
│ - More...     │
└───────────────┘
```

### Key Design Principles

1. **Abstract Interfaces**: Each component (browser, parser, AI) has an abstract base class
2. **Factory Functions**: Use `create_browser()`, `create_parser()`, `create_llm()` to instantiate
3. **Easy Swapping**: Change providers without touching dependent code
4. **Learning-Focused**: Code is readable and well-commented for educational purposes

## Installation

### Prerequisites

- Python 3.11 or higher
- [Ollama](https://ollama.ai) installed and running (for local AI)
- `uv` package manager (recommended) or `pip`

### Install with uv (recommended)

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install the project
cd ai-browse
uv sync

# Install Playwright browsers
uv run playwright install chromium
```

### Install with pip

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Install Playwright browsers
playwright install chromium
```

### Setup Ollama

```bash
# Install Ollama (if not already installed)
# Visit: https://ollama.ai

# Pull a model
ollama pull gemma3:4b

# Or try other models
ollama pull qwen2.5
ollama pull mistral
```

### Setup Gemini (Optional)

1. Get an API key from [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create a `.env` file in the project root:
   ```bash
   cp .env.example .env
   ```
3. Add your API key to `.env`:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

## Usage

### Basic Usage

```bash
# Fetch and summarize top 10 stories from Hacker News (saves to database by default)
ai-browse hackernews

# Fetch top 5 stories
ai-browse hackernews -n 5

# Use a different model
ai-browse hackernews -m qwen2.5

# Just list stories without AI summary
ai-browse hackernews --no-summary

# Don't save to database
ai-browse hackernews --no-save

# Use Gemini (requires GEMINI_API_KEY in .env)
ai-browse hackernews --provider gemini

# Use a specific Gemini model
ai-browse hackernews --provider gemini --model gemini-2.5-pro

# List available Ollama models
ai-browse list-models
```

### Database Query Commands

```bash
# List all categories in database
ai-browse categories

# Show stories from a specific category
ai-browse by-category "AI/ML"
ai-browse by-category "Web Development"

# List all technologies in database
ai-browse technologies

# Show stories mentioning a technology
ai-browse by-tech Python
ai-browse by-tech React

# View recently fetched stories
ai-browse recent
ai-browse recent -n 20
```

See [DATABASE_EXAMPLE.md](DATABASE_EXAMPLE.md) for detailed examples and learning guide.

### Example Output

```
🌐 Fetching top 5 stories from Hacker News...
✅ Found 5 stories

#1 Show HN: I built an AI tool that browses the web
   🔗 https://example.com/ai-browse
   ⬆️  342pts | 💬 87 comments

#2 Ask HN: What are you working on?
   🔗 https://news.ycombinator.com/item?id=123456
   ⬆️  156pts | 💬 234 comments

...

🤖 Generating AI summary...

============================================================
📝 AI SUMMARY
============================================================
The top stories on Hacker News today include...
[AI-generated summary of the stories]
============================================================
```

## Development

### Project Structure

```
ai-browse/
├── src/
│   └── ai_browse/
│       ├── __init__.py
│       ├── browser.py      # Browser automation abstraction
│       ├── parser.py       # HTML parsing & data extraction
│       ├── ai.py           # LLM provider abstraction
│       ├── db.py           # SQLite database for storage
│       └── cli.py          # Command-line interface
├── tests/                  # Tests (to be added)
├── pyproject.toml          # Project config & dependencies
├── DATABASE_EXAMPLE.md     # Database feature tutorial
└── README.md
```

### Adding a New LLM Provider

```python
# In ai.py
class MyProvider(LLMInterface):
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        # Your implementation
        pass
    
    def chat(self, messages: List[Dict[str, str]]) -> str:
        # Your implementation
        pass

# Update factory function
def create_llm(provider: str = "ollama", **kwargs):
    if provider == "myprovider":
        return MyProvider(**kwargs)
    # ... existing code
```

### Adding a New Site Parser

```python
# In parser.py
class RedditParser:
    @staticmethod
    def parse(html: str, max_posts: Optional[int] = None):
        # Parse Reddit HTML structure
        pass

# Update factory function
def create_parser(site: str = "hackernews"):
    if site == "reddit":
        return RedditParser()
    # ... existing code
```

### Adding a New Browser Provider

```python
# In browser.py
class SeleniumBrowser(BrowserInterface):
    def navigate(self, url: str) -> str:
        # Selenium implementation
        pass
    
    def close(self) -> None:
        # Cleanup
        pass

# Update factory function
def create_browser(browser_type: str = "playwright", **kwargs):
    if browser_type == "selenium":
        return SeleniumBrowser(**kwargs)
    # ... existing code
```

## Roadmap

### Phase 1 (Current)
- [x] Basic browser automation with Playwright
- [x] HackerNews parser
- [x] Ollama integration
- [x] CLI interface

### Phase 2 (Next Steps)
- [x] Add SQLite storage with metadata
- [x] AI-powered category extraction
- [x] Technology detection in articles
- [ ] Add tests
- [ ] Add more site parsers (Reddit, Product Hunt, etc.)
- [x] Implement Gemini provider
- [ ] Implement OpenAI provider
- [ ] Add response streaming
- [ ] Track favorites/reading list

### Phase 3 (Future)
- [ ] Complex navigation (multi-step browsing)
- [ ] Agent-based interaction (autonomous browsing)
- [ ] Web UI (Streamlit or FastAPI)
- [ ] Browser fingerprinting evasion
- [ ] Proxy support
- [ ] Screenshot analysis with vision models

## Learning Resources

### Browser Automation
- [Playwright Documentation](https://playwright.dev/python/)
- [BeautifulSoup Tutorial](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)

### LLM Integration
- [Ollama Python Library](https://github.com/ollama/ollama-python)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

### Python Best Practices
- [Python Type Hints](https://docs.python.org/3/library/typing.html)
- [Abstract Base Classes](https://docs.python.org/3/library/abc.html)

## Contributing

This is a learning project, but contributions are welcome! Areas for improvement:

- Add more site parsers
- Improve error handling
- Add comprehensive tests
- Better prompt engineering for summarization
- Performance optimizations

## License

MIT License - feel free to use this for learning and projects!

## Acknowledgments

Built for learning AI and web automation. Inspired by projects like:
- [Browser-use](https://github.com/browser-use/browser-use)
- [LangChain](https://github.com/langchain-ai/langchain)
- [Playwright](https://playwright.dev)
