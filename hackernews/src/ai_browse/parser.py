"""HTML parsing and data extraction.

This module handles parsing HTML content and extracting structured data.
Currently focused on HackerNews, but designed to be extensible.
"""

from typing import List, Dict, Optional
from bs4 import BeautifulSoup


class Story:
    """Represents a news story with metadata."""

    def __init__(
        self,
        title: str,
        url: Optional[str],
        score: Optional[int],
        author: Optional[str],
        comments: Optional[int],
        rank: Optional[int] = None,
    ):
        self.title = title
        self.url = url
        self.score = score
        self.author = author
        self.comments = comments
        self.rank = rank

    def __repr__(self) -> str:
        return f"Story(title='{self.title}', score={self.score}, comments={self.comments})"

    def to_dict(self) -> Dict:
        """Convert story to dictionary."""
        return {
            "title": self.title,
            "url": self.url,
            "score": self.score,
            "author": self.author,
            "comments": self.comments,
            "rank": self.rank,
        }


class HackerNewsParser:
    """Parser for HackerNews front page."""

    @staticmethod
    def parse(html: str, max_stories: Optional[int] = None) -> List[Story]:
        """Parse HackerNews HTML and extract stories.
        
        Args:
            html: HTML content of HackerNews page
            max_stories: Maximum number of stories to return (None for all)
            
        Returns:
            List of Story objects
        """
        soup = BeautifulSoup(html, "lxml")
        stories = []

        # HN uses a table structure with class 'itemlist'
        # Each story has a row with class 'athing' for the title
        # followed by a row with class 'subtext' for metadata
        story_rows = soup.find_all("tr", class_="athing")

        for story_row in story_rows:
            if max_stories and len(stories) >= max_stories:
                break

            try:
                # Extract rank
                rank_elem = story_row.find("span", class_="rank")
                rank = int(rank_elem.text.strip(".")) if rank_elem else None

                # Extract title and URL
                title_elem = story_row.find("span", class_="titleline")
                if not title_elem:
                    continue

                link = title_elem.find("a")
                if not link:
                    continue

                title = link.text.strip()
                url = link.get("href", "")

                # Get the next row for metadata (score, author, comments)
                subtext_row = story_row.find_next_sibling("tr")
                if not subtext_row:
                    # Story without metadata (like 'Ask HN' sometimes)
                    stories.append(Story(title, url, None, None, None, rank))
                    continue

                subtext = subtext_row.find("td", class_="subtext")
                if not subtext:
                    stories.append(Story(title, url, None, None, None, rank))
                    continue

                # Extract score
                score_elem = subtext.find("span", class_="score")
                score = None
                if score_elem:
                    score_text = score_elem.text.strip()
                    score = int(score_text.split()[0]) if score_text else None

                # Extract author
                author_elem = subtext.find("a", class_="hnuser")
                author = author_elem.text.strip() if author_elem else None

                # Extract comment count
                comments = None
                comment_links = subtext.find_all("a")
                for link in comment_links:
                    link_text = link.text.strip()
                    if "comment" in link_text:
                        comments_text = link_text.split()[0]
                        if comments_text.isdigit():
                            comments = int(comments_text)
                        break

                stories.append(Story(title, url, score, author, comments, rank))

            except Exception as e:
                # Skip stories that fail to parse
                print(f"Warning: Failed to parse story: {e}")
                continue

        return stories


def create_parser(site: str = "hackernews") -> HackerNewsParser:
    """Factory function to create parser instances.
    
    This allows easy addition of parsers for different sites.
    
    Args:
        site: Site to create parser for (currently only 'hackernews')
        
    Returns:
        Parser instance for the specified site
        
    Example:
        >>> parser = create_parser("hackernews")
        >>> stories = parser.parse(html, max_stories=10)
    """
    if site == "hackernews":
        return HackerNewsParser()
    else:
        raise ValueError(f"Unsupported site: {site}")
