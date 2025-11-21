"""Simple database module for storing HackerNews stories and metadata.

This module uses SQLite (built into Python) to store:
- Stories with basic info (title, URL, score, etc.)
- Categories (AI/ML, Web Dev, Security, etc.)
- Technologies mentioned (Python, React, Kubernetes, etc.)

Design is intentionally simple for learning purposes.
"""

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime


class Database:
    """Simple SQLite database wrapper for HackerNews data."""

    def __init__(self, db_path: str = "hackernews.db"):
        """Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn: sqlite3.Connection
        self._connect()
        self._create_tables()

    def _connect(self) -> None:
        """Create database connection."""
        self.conn = sqlite3.connect(self.db_path)
        # Return rows as dictionaries instead of tuples
        self.conn.row_factory = sqlite3.Row

    def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Stories table - main content
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hn_id INTEGER UNIQUE,
                title TEXT NOT NULL,
                url TEXT,
                score INTEGER,
                author TEXT,
                comments INTEGER,
                rank INTEGER,
                content_text TEXT,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Categories table - e.g., "AI/ML", "Web Development"
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)
        
        # Story-Category relationship (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS story_categories (
                story_id INTEGER,
                category_id INTEGER,
                confidence REAL DEFAULT 1.0,
                FOREIGN KEY (story_id) REFERENCES stories(id),
                FOREIGN KEY (category_id) REFERENCES categories(id),
                PRIMARY KEY (story_id, category_id)
            )
        """)
        
        # Technologies table - e.g., "Python", "React", "Kubernetes"
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS technologies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)
        
        # Story-Technology relationship (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS story_technologies (
                story_id INTEGER,
                technology_id INTEGER,
                FOREIGN KEY (story_id) REFERENCES stories(id),
                FOREIGN KEY (technology_id) REFERENCES technologies(id),
                PRIMARY KEY (story_id, technology_id)
            )
        """)
        
        # Topics table - e.g., "Machine Learning", "Docker", "AWS"
        # This is a more flexible alternative/addition to technologies
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)
        
        # Story-Topic relationship (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS story_topics (
                story_id INTEGER,
                topic_id INTEGER,
                FOREIGN KEY (story_id) REFERENCES stories(id),
                FOREIGN KEY (topic_id) REFERENCES topics(id),
                PRIMARY KEY (story_id, topic_id)
            )
        """)
        
        self.conn.commit()

    def save_story(
        self,
        title: str,
        url: Optional[str],
        score: Optional[int],
        author: Optional[str],
        comments: Optional[int],
        rank: Optional[int] = None,
        hn_id: Optional[int] = None,
        content_text: Optional[str] = None,
    ) -> int:
        """Save a story to the database.
        
        Args:
            title: Story title
            url: Story URL
            score: Points/score
            author: Author username
            comments: Number of comments
            rank: Rank on front page
            hn_id: HackerNews item ID
            content_text: Extracted article text
            
        Returns:
            Database ID of saved story
        """
        cursor = self.conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO stories (hn_id, title, url, score, author, comments, rank, content_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (hn_id, title, url, score, author, comments, rank, content_text))
            
            self.conn.commit()
            return cursor.lastrowid or 0
            
        except sqlite3.IntegrityError:
            # Story already exists (hn_id is unique)
            # Update instead
            cursor.execute("""
                UPDATE stories 
                SET score = ?, comments = ?, rank = ?, content_text = ?
                WHERE hn_id = ?
            """, (score, comments, rank, content_text, hn_id))
            
            self.conn.commit()
            
            # Return existing story ID
            cursor.execute("SELECT id FROM stories WHERE hn_id = ?", (hn_id,))
            result = cursor.fetchone()
            return result["id"] if result else 0

    def add_category(self, story_id: int, category_name: str, confidence: float = 1.0) -> None:
        """Add a category to a story.
        
        Args:
            story_id: Database ID of story
            category_name: Name of category (e.g., "AI/ML")
            confidence: Confidence score (0.0 to 1.0)
        """
        cursor = self.conn.cursor()
        
        # Insert category if it doesn't exist
        cursor.execute("""
            INSERT OR IGNORE INTO categories (name) VALUES (?)
        """, (category_name,))
        
        # Get category ID
        cursor.execute("SELECT id FROM categories WHERE name = ?", (category_name,))
        category_id = cursor.fetchone()["id"]
        
        # Link story to category
        cursor.execute("""
            INSERT OR REPLACE INTO story_categories (story_id, category_id, confidence)
            VALUES (?, ?, ?)
        """, (story_id, category_id, confidence))
        
        self.conn.commit()

    def add_technology(self, story_id: int, tech_name: str) -> None:
        """Add a technology to a story.
        
        Args:
            story_id: Database ID of story
            tech_name: Name of technology (e.g., "Python")
        """
        cursor = self.conn.cursor()
        
        # Insert technology if it doesn't exist
        cursor.execute("""
            INSERT OR IGNORE INTO technologies (name) VALUES (?)
        """, (tech_name,))
        
        # Get technology ID
        cursor.execute("SELECT id FROM technologies WHERE name = ?", (tech_name,))
        tech_id = cursor.fetchone()["id"]
        
        # Link story to technology
        cursor.execute("""
            INSERT OR IGNORE INTO story_technologies (story_id, technology_id)
            VALUES (?, ?)
        """, (story_id, tech_id))
        
        self.conn.commit()

    def add_topic(self, story_id: int, topic_name: str) -> None:
        """Add a topic to a story.
        
        Args:
            story_id: Database ID of story
            topic_name: Name of topic (e.g., "Machine Learning")
        """
        cursor = self.conn.cursor()
        
        # Insert topic if it doesn't exist
        cursor.execute("""
            INSERT OR IGNORE INTO topics (name) VALUES (?)
        """, (topic_name,))
        
        # Get topic ID
        cursor.execute("SELECT id FROM topics WHERE name = ?", (topic_name,))
        topic_id = cursor.fetchone()["id"]
        
        # Link story to topic
        cursor.execute("""
            INSERT OR IGNORE INTO story_topics (story_id, topic_id)
            VALUES (?, ?)
        """, (story_id, topic_id))
        
        self.conn.commit()

    def get_stories_by_category(self, category_name: str, limit: int = 10) -> List[Dict]:
        """Get stories by category.
        
        Args:
            category_name: Category to filter by
            limit: Maximum number of stories to return
            
        Returns:
            List of story dictionaries
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT s.*, c.name as category
            FROM stories s
            JOIN story_categories sc ON s.id = sc.story_id
            JOIN categories c ON sc.category_id = c.id
            WHERE c.name = ?
            ORDER BY s.fetched_at DESC
            LIMIT ?
        """, (category_name, limit))
        
        return [dict(row) for row in cursor.fetchall()]

    def get_stories_by_technology(self, tech_name: str, limit: int = 10) -> List[Dict]:
        """Get stories by technology.
        
        Args:
            tech_name: Technology to filter by
            limit: Maximum number of stories to return
            
        Returns:
            List of story dictionaries
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT s.*, t.name as technology
            FROM stories s
            JOIN story_technologies st ON s.id = st.story_id
            JOIN technologies t ON st.technology_id = t.id
            WHERE t.name = ?
            ORDER BY s.fetched_at DESC
            LIMIT ?
        """, (tech_name, limit))
        
        return [dict(row) for row in cursor.fetchall()]

    def get_stories_by_topic(self, topic_name: str, limit: int = 10) -> List[Dict]:
        """Get stories by topic.
        
        Args:
            topic_name: Topic to filter by
            limit: Maximum number of stories to return
            
        Returns:
            List of story dictionaries
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT s.*, t.name as topic
            FROM stories s
            JOIN story_topics st ON s.id = st.story_id
            JOIN topics t ON st.topic_id = t.id
            WHERE t.name = ?
            ORDER BY s.fetched_at DESC
            LIMIT ?
        """, (topic_name, limit))
        
        return [dict(row) for row in cursor.fetchall()]

    def get_all_categories(self) -> List[str]:
        """Get list of all categories in database.
        
        Returns:
            List of category names
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM categories ORDER BY name")
        return [row["name"] for row in cursor.fetchall()]

    def get_all_technologies(self) -> List[str]:
        """Get list of all technologies in database.
        
        Returns:
            List of technology names
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM technologies ORDER BY name")
        return [row["name"] for row in cursor.fetchall()]

    def get_all_topics(self) -> List[str]:
        """Get list of all topics in database.
        
        Returns:
            List of topic names
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM topics ORDER BY name")
        return [row["name"] for row in cursor.fetchall()]

    def get_recent_stories(self, limit: int = 10) -> List[Dict]:
        """Get most recently fetched stories.
        
        Args:
            limit: Maximum number of stories to return
            
        Returns:
            List of story dictionaries
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT * FROM stories 
            ORDER BY fetched_at DESC 
            LIMIT ?
        """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]

    def get_story_metadata(self, story_id: int) -> Dict:
        """Get full metadata for a story including categories and technologies.
        
        Args:
            story_id: Database ID of story
            
        Returns:
            Dictionary with story info, categories, and technologies
        """
        cursor = self.conn.cursor()
        
        # Get story
        cursor.execute("SELECT * FROM stories WHERE id = ?", (story_id,))
        story = dict(cursor.fetchone())
        
        # Get categories
        cursor.execute("""
            SELECT c.name, sc.confidence
            FROM categories c
            JOIN story_categories sc ON c.id = sc.category_id
            WHERE sc.story_id = ?
        """, (story_id,))
        story["categories"] = [{"name": row["name"], "confidence": row["confidence"]} 
                               for row in cursor.fetchall()]
        
        # Get technologies
        cursor.execute("""
            SELECT t.name
            FROM technologies t
            JOIN story_technologies st ON t.id = st.technology_id
            WHERE st.story_id = ?
        """, (story_id,))
        story["technologies"] = [row["name"] for row in cursor.fetchall()]
        
        # Get topics
        cursor.execute("""
            SELECT t.name
            FROM topics t
            JOIN story_topics st ON t.id = st.topic_id
            WHERE st.story_id = ?
        """, (story_id,))
        story["topics"] = [row["name"] for row in cursor.fetchall()]
        
        return story

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
