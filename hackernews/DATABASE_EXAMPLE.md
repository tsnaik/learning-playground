# Database Feature Example

This example shows how the new database features work for storing and querying HackerNews articles with AI-extracted metadata.

## What Gets Stored

When you fetch HackerNews stories, the system now stores:
1. **Story information**: title, URL, score, comments, author
2. **Article content**: extracted text from the actual article
3. **AI-extracted category**: e.g., "AI/ML", "Web Development", "Security"
4. **AI-extracted technologies**: e.g., ["Python", "React", "Docker"]

## Simple Workflow

### 1. Fetch and Store Stories

```bash
# Fetch top 5 stories and save to database (this is now the default)
ai-browse hackernews -n 5

# Skip the AI summary if you just want to populate the database
ai-browse hackernews -n 10 --no-summary
```

**What happens:**
- Fetches stories from HackerNews
- Extracts article content
- Uses AI to determine category (one per article)
- Uses AI to extract technologies mentioned (up to 5)
- Stores everything in `hackernews.db` SQLite database

### 2. Query by Category

```bash
# List all available categories
ai-browse categories

# Show stories in a specific category
ai-browse by-category "AI/ML"
ai-browse by-category "Web Development" -n 20
```

### 3. Query by Technology

```bash
# List all technologies found
ai-browse technologies

# Show stories mentioning a specific technology
ai-browse by-tech Python
ai-browse by-tech React
ai-browse by-tech Rust -n 5
```

### 4. View Recent Stories

```bash
# Show recently fetched stories
ai-browse recent
ai-browse recent -n 20
```

## Database Schema (Simple!)

The database has 5 tables:

### stories
- Stores basic story info (title, URL, score, comments, content)

### categories
- List of categories: "AI/ML", "Web Development", etc.

### story_categories
- Links stories to categories (many-to-many relationship)

### technologies
- List of technologies: "Python", "React", "Docker", etc.

### story_technologies
- Links stories to technologies (many-to-many relationship)

## How the AI Extraction Works

### Category Extraction (`Extractor.extract_category`)
- Takes the article title + content preview
- Asks the LLM to choose ONE category from a predefined list
- Returns a single category name

**Example prompt:**
```
Title: Building a Real-Time Chat App with WebSockets
Content: In this tutorial, we'll create a chat application using Node.js...

Category: Web Development
```

### Technology Extraction (`Extractor.extract_technologies`)
- Takes the article title + content preview
- Asks the LLM to identify specific technologies mentioned
- Returns a list of technology names (max 5)

**Example prompt:**
```
Title: Building a Real-Time Chat App with WebSockets
Content: We'll use Node.js, Express, and Socket.io...

Technologies: Node.js, Express, Socket.io
```

## Example Output

```bash
$ ai-browse hackernews -n 3

🌐 Fetching top 3 stories from Hacker News...
✅ Found 3 stories

#1 Show HN: I built an AI code reviewer
   🔗 https://example.com/ai-reviewer
   ⬆️  342pts | 💬 87 comments

#2 Understanding Rust's Ownership System
   🔗 https://rustblog.com/ownership
   ⬆️  256pts | 💬 45 comments

#3 Why We Migrated to PostgreSQL
   🔗 https://techblog.com/postgres
   ⬆️  189pts | 💬 23 comments

📄 Fetching article content...
  Fetching 1/3: Show HN: I built an AI code reviewer...
    ✓ Extracted 3421 characters
  ...

💾 Saving to database: hackernews.db
  Extracting metadata for: Show HN: I built an AI code reviewer...
    Category: AI/ML
    Technologies: Python, GPT-4, FastAPI
  Extracting metadata for: Understanding Rust's Ownership System...
    Category: Programming Languages
    Technologies: Rust
  Extracting metadata for: Why We Migrated to PostgreSQL...
    Category: Database
    Technologies: PostgreSQL, MySQL
✅ Saved 3 stories to database
```

Then query:

```bash
$ ai-browse by-tech Python

💻 Stories mentioning 'Python':

• Show HN: I built an AI code reviewer
  🔗 https://example.com/ai-reviewer
  ⬆️  342pts | 💬 87 comments
```

## Learning Points

### 1. SQLite is Built Into Python
No need to install a separate database! The `sqlite3` module comes with Python.

### 2. Simple Schema Design
- Base tables (stories, categories, technologies)
- Junction tables (story_categories, story_technologies) for many-to-many relationships
- This is a common database design pattern

### 3. AI Extraction is Simple
Just crafting the right prompts:
- Clear instructions
- Specific format for output
- Limited choices (for categories)

### 4. Factory Pattern for Database
The `Database` class encapsulates all database operations, making it easy to:
- Add new query methods
- Change database structure
- Test independently

## Next Steps You Could Add

1. **Sentiment analysis**: Is the article positive/negative?
2. **Reading time**: Estimate based on word count
3. **Track favorites**: Mark articles you want to read
4. **Export to CSV**: Share your collection
5. **Trending topics**: Which categories are hot this week?
6. **Search**: Full-text search across articles

## Pro Tips

- The database file (`hackernews.db`) is just a file - you can delete it to start fresh
- Use `--no-save` flag if you don't want to save to database
- Metadata extraction requires article content, so avoid using `--no-summary` if you want rich metadata
- The AI extraction uses your configured LLM (default: Ollama with gemma3:4b)
