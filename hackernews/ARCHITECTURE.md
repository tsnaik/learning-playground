# Architecture Diagram - Database Feature

## Overall Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER COMMANDS                            │
│  ai-browse hackernews | by-category | by-tech | recent          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                        CLI (cli.py)                              │
│  • Parse command arguments                                       │
│  • Coordinate other modules                                      │
│  • Display results to user                                       │
└──┬───────────────┬──────────────┬──────────────┬────────────────┘
   │               │              │              │
   │ Uses          │ Uses         │ Uses         │ Uses
   ▼               ▼              ▼              ▼
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐
│ Browser  │  │ Parser   │  │   AI     │  │  Database    │
│(browser  │  │(parser   │  │  (ai.py) │  │   (db.py)    │
│  .py)    │  │  .py)    │  │          │  │              │
└──────────┘  └──────────┘  └──────────┘  └──────────────┘
     │             │              │              │
     │             │              │              │
     ▼             ▼              ▼              ▼
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐
│Playwright│  │Beautiful │  │  Ollama  │  │   SQLite     │
│          │  │  Soup    │  │   LLM    │  │hackernews.db │
└──────────┘  └──────────┘  └──────────┘  └──────────────┘
```

## Data Flow: Fetching & Storing

```
START: ai-browse hackernews -n 5
│
├─► 1. Browser.navigate("https://news.ycombinator.com")
│   │
│   └─► Returns: HTML content
│
├─► 2. Parser.parse(html)
│   │
│   └─► Returns: List[Story objects]
│
├─► 3. For each story:
│   │
│   ├─► Browser.extract_article_text(story.url)
│   │   │
│   │   └─► Returns: Article content text
│   │
│   ├─► Database.save_story(...)
│   │   │
│   │   └─► Inserts into stories table
│   │       Returns: story_id
│   │
│   ├─► Extractor.extract_category(title, content)
│   │   │
│   │   ├─► Calls LLM with prompt
│   │   └─► Returns: "AI/ML"
│   │
│   ├─► Database.add_category(story_id, "AI/ML")
│   │   │
│   │   └─► Inserts into: categories + story_categories
│   │
│   ├─► Extractor.extract_technologies(title, content)
│   │   │
│   │   ├─► Calls LLM with prompt
│   │   └─► Returns: ["Python", "FastAPI", "Docker"]
│   │
│   └─► For each technology:
│       │
│       └─► Database.add_technology(story_id, tech)
│           │
│           └─► Inserts into: technologies + story_technologies
│
└─► 4. Display success message
    Done!
```

## Data Flow: Querying

```
START: ai-browse by-tech Python
│
├─► 1. Database.get_stories_by_technology("Python")
│   │
│   └─► SQL Query:
│       SELECT stories.*
│       FROM stories
│       JOIN story_technologies st ON stories.id = st.story_id
│       JOIN technologies t ON st.technology_id = t.id
│       WHERE t.name = 'Python'
│       │
│       └─► Returns: List[Dict] of matching stories
│
└─► 2. CLI displays results to user
    Done!
```

## Database Table Relationships

```
                    ┌──────────────┐
                    │   stories    │
                    ├──────────────┤
                    │ id (PK)      │◄────┐
                    │ hn_id        │     │
                    │ title        │     │
                    │ url          │     │
                    │ score        │     │
                    │ content_text │     │
                    └──────────────┘     │
                           ▲             │
                           │             │
                           │             │
         ┌─────────────────┴───────┐     │
         │                         │     │
         │                         │     │
┌────────┴──────────┐    ┌─────────┴─────────┐
│story_categories   │    │story_technologies │
├───────────────────┤    ├───────────────────┤
│story_id (FK)      │    │story_id (FK)      │───┐
│category_id (FK)   │─┐  │technology_id (FK) │─┐ │
│confidence         │ │  └───────────────────┘ │ │
└───────────────────┘ │                         │ │
                      │                         │ │
                      │                         │ │
                      ▼                         ▼ │
            ┌──────────────┐        ┌──────────────┐
            │ categories   │        │technologies  │
            ├──────────────┤        ├──────────────┤
            │id (PK)       │        │id (PK)       │
            │name (unique) │        │name (unique) │
            └──────────────┘        └──────────────┘

Legend:
PK = Primary Key
FK = Foreign Key
─► = References/Points to
```

## Example Data in Database

```
stories table:
┌────┬───────┬─────────────────────────────┬──────┬────────┐
│ id │hn_id  │ title                       │score │comments│
├────┼───────┼─────────────────────────────┼──────┼────────┤
│ 1  │ 101   │ Building APIs with FastAPI  │ 342  │ 45     │
│ 2  │ 102   │ Understanding Rust Ownership│ 256  │ 23     │
│ 3  │ 103   │ PostgreSQL Performance Tips │ 189  │ 34     │
└────┴───────┴─────────────────────────────┴──────┴────────┘

categories table:
┌────┬──────────────────────┐
│ id │ name                 │
├────┼──────────────────────┤
│ 1  │ AI/ML                │
│ 2  │ Web Development      │
│ 3  │ Programming Languages│
│ 4  │ Database             │
└────┴──────────────────────┘

story_categories table:
┌──────────┬─────────────┬────────────┐
│story_id  │ category_id │ confidence │
├──────────┼─────────────┼────────────┤
│ 1        │ 2           │ 1.0        │  Story #1 → Web Development
│ 2        │ 3           │ 1.0        │  Story #2 → Programming Languages
│ 3        │ 4           │ 1.0        │  Story #3 → Database
└──────────┴─────────────┴────────────┘

technologies table:
┌────┬─────────────┐
│ id │ name        │
├────┼─────────────┤
│ 1  │ Python      │
│ 2  │ FastAPI     │
│ 3  │ Rust        │
│ 4  │ PostgreSQL  │
└────┴─────────────┘

story_technologies table:
┌──────────┬───────────────┐
│story_id  │ technology_id │
├──────────┼───────────────┤
│ 1        │ 1             │  Story #1 uses Python
│ 1        │ 2             │  Story #1 uses FastAPI
│ 2        │ 3             │  Story #2 mentions Rust
│ 3        │ 4             │  Story #3 mentions PostgreSQL
└──────────┴───────────────┘

Query Example: "Show me stories about Python"

SQL: SELECT * FROM stories WHERE id IN (
       SELECT story_id FROM story_technologies WHERE technology_id = 1
     )

Result: Story #1 (Building APIs with FastAPI)
```

## Module Responsibilities

```
┌─────────────────────────────────────────────────────────────────┐
│                          db.py                                   │
│                                                                  │
│  Responsibilities:                                               │
│  ✓ Create database schema                                       │
│  ✓ Save stories                                                 │
│  ✓ Save categories & technologies                               │
│  ✓ Query operations (by category, by tech, recent)             │
│  ✓ Handle SQL (user never writes SQL)                          │
│                                                                  │
│  Does NOT:                                                       │
│  ✗ Fetch web content                                            │
│  ✗ Parse HTML                                                   │
│  ✗ Call AI/LLM                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                          ai.py                                   │
│                                                                  │
│  Responsibilities:                                               │
│  ✓ Call LLM APIs (Ollama, OpenAI, etc.)                        │
│  ✓ Extract categories from text                                 │
│  ✓ Extract technologies from text                               │
│  ✓ Summarize articles                                           │
│  ✓ Craft prompts for LLMs                                       │
│                                                                  │
│  Does NOT:                                                       │
│  ✗ Fetch web content                                            │
│  ✗ Parse HTML                                                   │
│  ✗ Save to database                                             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        browser.py                                │
│                                                                  │
│  Responsibilities:                                               │
│  ✓ Navigate to URLs                                             │
│  ✓ Extract article content                                      │
│  ✓ Handle browser automation                                    │
│                                                                  │
│  Does NOT:                                                       │
│  ✗ Parse structured data from HTML                              │
│  ✗ Call AI/LLM                                                  │
│  ✗ Save to database                                             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        parser.py                                 │
│                                                                  │
│  Responsibilities:                                               │
│  ✓ Parse HackerNews HTML                                        │
│  ✓ Extract structured data (title, score, comments)            │
│  ✓ Create Story objects                                         │
│                                                                  │
│  Does NOT:                                                       │
│  ✗ Fetch web pages                                              │
│  ✗ Call AI/LLM                                                  │
│  ✗ Save to database                                             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                          cli.py                                  │
│                                                                  │
│  Responsibilities:                                               │
│  ✓ Parse command-line arguments                                 │
│  ✓ Coordinate all other modules                                 │
│  ✓ Display results to user                                      │
│  ✓ Handle errors and user feedback                              │
│                                                                  │
│  Does NOT:                                                       │
│  ✗ Implement business logic                                     │
│  ✗ Directly interact with browser/LLM/database                  │
│     (uses other modules for that)                               │
└─────────────────────────────────────────────────────────────────┘
```

This separation makes the code:
- **Easier to test** - each module independently
- **Easier to modify** - change one without affecting others
- **Easier to understand** - clear responsibilities
- **More reusable** - modules can be used in different contexts
