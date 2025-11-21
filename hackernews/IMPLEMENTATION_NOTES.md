# Database Feature Implementation Summary

## What We Built

A simple, learning-focused database system that stores HackerNews articles with AI-extracted metadata. The implementation is intentionally straightforward to help you understand:

1. **Database design** - tables and relationships
2. **AI extraction** - using LLMs to extract structured data
3. **CLI integration** - making features accessible

## Files Changed/Added

### 1. `src/ai_browse/db.py` (NEW) - Database Module
**What it does:** Manages SQLite database for storing stories and metadata.

**Key components:**
- `Database` class - main database wrapper
- 5 simple tables:
  - `stories` - article information
  - `categories` - category names
  - `story_categories` - links stories to categories
  - `technologies` - technology names
  - `story_technologies` - links stories to technologies

**Key methods:**
```python
save_story()              # Save a story
add_category()            # Tag story with category
add_technology()          # Tag story with technology
get_stories_by_category() # Query by category
get_stories_by_technology() # Query by technology
get_recent_stories()      # Get recent stories
```

**Why it's simple:**
- SQLite is built into Python (no installation needed)
- Uses dictionaries for results (easy to work with)
- Clear method names that describe what they do
- Only stores essential data

### 2. `src/ai_browse/ai.py` (UPDATED) - AI Extraction
**What we added:** `Extractor` class for metadata extraction.

**New methods:**
```python
extract_category(title, content)      # Returns ONE category
extract_technologies(title, content)  # Returns list of technologies
```

**How extraction works:**
1. Create a specific prompt for the LLM
2. Ask for structured output (just category name, or comma-separated list)
3. Parse the response
4. Handle errors gracefully

**Example prompt for categories:**
```
System: Choose ONE category from: AI/ML, Web Development, Security...
User: Categorize this article: [title and content]
Response: AI/ML
```

**Why this approach:**
- Simple prompts that work reliably
- Limited choices for categories (easier for LLM)
- Comma-separated format for technologies (easy to parse)
- Fallbacks if extraction fails

### 3. `src/ai_browse/cli.py` (UPDATED) - CLI Commands
**What we added:**
- Database saving to existing `hackernews` command
- 5 new query commands

**Updated command:**
```bash
ai-browse hackernews --save/--no-save --db <path>
```
Now saves stories and extracts metadata by default.

**New commands:**
```bash
ai-browse categories              # List all categories
ai-browse technologies            # List all technologies
ai-browse by-category "AI/ML"     # Filter by category
ai-browse by-tech Python          # Filter by technology
ai-browse recent                  # Show recent stories
```

### 4. `DATABASE_EXAMPLE.md` (NEW) - Tutorial
Comprehensive guide showing:
- How to use all new features
- What the database schema looks like
- How AI extraction works
- Example outputs
- Learning points

### 5. `example_database.py` (NEW) - Code Example
Python script showing how to use the database directly (without CLI).

## Database Schema Explained

### Why This Design?

We use **many-to-many relationships** because:
- One story can have multiple technologies (e.g., Python + React + Docker)
- One technology can be in multiple stories
- One story can have multiple categories (though we limit to 1 for simplicity)

### The Tables

```sql
stories
├── id (primary key)
├── hn_id (unique)
├── title
├── url
├── score
├── author
├── comments
├── rank
├── content_text
└── fetched_at

categories
├── id (primary key)
└── name (unique)

story_categories (junction table)
├── story_id → stories.id
├── category_id → categories.id
└── confidence (how confident AI is)

technologies
├── id (primary key)
└── name (unique)

story_technologies (junction table)
├── story_id → stories.id
└── technology_id → technologies.id
```

### Junction Tables

These are the "glue" that connects stories to categories/technologies:

```
Story #1: "Building APIs with FastAPI"
   ↓
story_categories: story_id=1, category_id=2
   ↓
Category #2: "Web Development"

story_technologies: story_id=1, technology_id=5
   ↓
Technology #5: "Python"

story_technologies: story_id=1, technology_id=8
   ↓
Technology #8: "FastAPI"
```

## How Data Flows

### Saving a Story

```
1. User runs: ai-browse hackernews -n 5

2. Fetch from HackerNews → Parse HTML → Extract stories

3. For each story:
   a. Fetch article content (using trafilatura)
   b. Save to database.stories
   c. Extract category with AI → save to categories + story_categories
   d. Extract technologies with AI → save to technologies + story_technologies

4. Done! Data is in hackernews.db
```

### Querying Stories

```
1. User runs: ai-browse by-tech Python

2. Database query:
   SELECT stories.*
   FROM stories
   JOIN story_technologies ON stories.id = story_technologies.story_id
   JOIN technologies ON story_technologies.technology_id = technologies.id
   WHERE technologies.name = 'Python'

3. Display results to user
```

## Key Learning Concepts

### 1. **Database Normalization**
We don't store category names repeatedly in the stories table. Instead:
- Categories are stored once in `categories` table
- Stories reference them via `story_categories` junction table
- This prevents typos and saves space

### 2. **Factory Pattern** (from existing code)
```python
db = Database("path.db")  # Simple initialization
extractor = Extractor()   # Uses default LLM
llm = create_llm()        # Creates configured LLM
```

### 3. **Context Managers**
```python
with Database("path.db") as db:
    db.save_story(...)
# Automatically closes connection
```

### 4. **LLM Prompt Engineering**
Good prompts are:
- **Specific**: "Choose ONE category from this list..."
- **Formatted**: "Reply with comma-separated list"
- **Limited**: Constrain choices for better results
- **Robust**: Handle cases where LLM doesn't follow format

### 5. **Separation of Concerns**
- `db.py` - only handles database
- `ai.py` - only handles AI/LLM
- `cli.py` - only handles user interface
- Each module can be tested independently

## Testing Your Changes

### Manual Testing

```bash
# 1. Fetch and save stories
ai-browse hackernews -n 3

# 2. Check what was saved
ai-browse categories
ai-browse technologies

# 3. Query the data
ai-browse by-category "AI/ML"
ai-browse by-tech Python

# 4. View in SQLite directly
sqlite3 hackernews.db
sqlite> .tables
sqlite> SELECT * FROM stories LIMIT 1;
sqlite> .quit
```

### Run Example Script

```bash
# Make sure Ollama is running
ollama serve  # in another terminal

# Run example
python example_database.py

# This creates example.db with sample data
sqlite3 example.db
sqlite> SELECT * FROM stories;
```

## Possible Extensions (For Your Learning)

### Easy
1. Add `reading_time_minutes` field based on word count
2. Add `is_favorite` boolean field to stories
3. Add command to mark/unmark favorites

### Medium
4. Add sentiment analysis (positive/negative/neutral)
5. Export stories to CSV/JSON
6. Add full-text search across content
7. Track when stories were updated (score changes)

### Advanced
8. Store article embeddings for semantic search
9. Build a simple web UI (Flask/FastAPI + HTML)
10. Add comment scraping and analysis
11. Track trending topics over time

## Troubleshooting

### Database locked
- Close any other connections to the .db file
- Make sure you're calling `db.close()` or using `with` statement

### AI extraction fails
- Check if Ollama is running: `ollama list`
- Try a different model: `--model qwen2.5`
- Check the prompts in `ai.py` - you can adjust them

### No metadata extracted
- Make sure you're not using `--no-summary` (needs article content)
- Check if articles have external URLs (internal HN posts have no content)

## What Makes This Good for Learning

1. **Progressive complexity** - Start simple, add features incrementally
2. **Real-world patterns** - Junction tables, factory pattern, context managers
3. **Commented code** - Every function has a docstring
4. **Practical use case** - Actually useful for browsing HN
5. **Extensible** - Easy to add more features
6. **No magic** - Everything is explicit and understandable

## Next Steps

1. **Experiment**: Run the commands, check the database, modify queries
2. **Read the code**: Start with `db.py`, it's very straightforward
3. **Add features**: Pick an extension from the list above
4. **Break things**: Try to make it fail, then fix it (best way to learn!)

Happy learning! 🚀
