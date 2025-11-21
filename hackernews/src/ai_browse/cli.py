"""Command-line interface for ai-browse."""

import click
from pathlib import Path
from ai_browse.browser import create_browser
from ai_browse.parser import create_parser
from ai_browse.ai import Summarizer, Extractor, create_llm
from ai_browse.db import Database
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """AI-powered web browsing and summarization tool."""
    pass


@cli.command()
@click.option(
    "--max-stories",
    "-n",
    default=10,
    help="Maximum number of stories to fetch (default: 10)",
    type=int,
)
@click.option(
    "--headless/--no-headless",
    default=True,
    help="Run browser in headless mode (default: headless)",
)
@click.option(
    "--model",
    "-m",
    default=None,
    help="LLM model to use (default depends on provider)",
)
@click.option(
    "--provider",
    "-p",
    default="ollama",
    type=click.Choice(["ollama", "openai", "gemini"], case_sensitive=False),
    help="LLM provider to use (default: ollama)",
)
@click.option(
    "--no-summary",
    is_flag=True,
    help="Skip AI summary and just list stories",
)
@click.option(
    "--save/--no-save",
    default=True,
    help="Save stories to database (default: save)",
)
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def hackernews(max_stories, headless, model, provider, no_summary, save, db):
    """Fetch and summarize top stories from Hacker News.
    
    Example:
        ai-browse hackernews -n 5
        ai-browse hackernews --no-summary
        ai-browse hackernews -m qwen2.5
        ai-browse hackernews --no-save  # Don't save to database
    """
    click.echo(f"🌐 Fetching top {max_stories} stories from Hacker News...")
    
    try:
        # Create browser and fetch page
        with create_browser(headless=headless) as browser:
            html = browser.navigate("https://news.ycombinator.com")
            
            # Parse stories
            parser = create_parser("hackernews")
            stories = parser.parse(html, max_stories=max_stories)
            
            if not stories:
                click.echo("❌ No stories found")
                return
            
            click.echo(f"✅ Found {len(stories)} stories\n")
            
            # Display stories
            for story in stories:
                rank_str = f"#{story.rank}" if story.rank else ""
                score_str = f"{story.score}pts" if story.score else "N/A"
                comments_str = f"{story.comments} comments" if story.comments else "N/A"
                
                click.echo(f"{rank_str} {story.title}")
                click.echo(f"   🔗 {story.url}")
                click.echo(f"   ⬆️  {score_str} | 💬 {comments_str}")
                click.echo()
            
            # Fetch article content for summaries if requested
            if not no_summary:
                click.echo("📄 Fetching article content...\n")
                story_dicts = []
                
                for i, story in enumerate(stories, 1):
                    story_dict = story.to_dict()
                    
                    # Skip if URL is empty or internal HN link
                    if story.url and not story.url.startswith("item?id="):
                        click.echo(f"  Fetching {i}/{len(stories)}: {story.title[:60]}...")
                        content = browser.extract_article_text(story.url)
                        if content:
                            story_dict["content"] = content
                            click.echo(f"    ✓ Extracted {len(content)} characters")
                        else:
                            click.echo(f"    ⚠ Could not extract content")
                    else:
                        click.echo(f"  Skipping {i}/{len(stories)}: {story.title[:60]} (no external URL)")
                    
                    story_dicts.append(story_dict)
                
                click.echo("\n🤖 Generating AI summary...\n")
                
                llm = create_llm(provider=provider, model=model)
                summarizer = Summarizer(llm=llm)
                
                summary = summarizer.summarize_stories(story_dicts, max_stories=max_stories)
                
                click.echo("=" * 60)
                click.echo("📝 AI SUMMARY")
                click.echo("=" * 60)
                click.echo(summary)
                click.echo("=" * 60)
            else:
                # Still prepare story_dicts for database saving
                story_dicts = [story.to_dict() for story in stories]
            
            # Save to database if requested
            if save:
                click.echo(f"\n💾 Saving to database: {db}")
                database = Database(db)
                extractor = Extractor(llm=create_llm(provider=provider, model=model))
                
                for story_dict in story_dicts:
                    # Save story
                    story_id = database.save_story(
                        title=story_dict["title"],
                        url=story_dict.get("url"),
                        score=story_dict.get("score"),
                        author=story_dict.get("author"),
                        comments=story_dict.get("comments"),
                        rank=story_dict.get("rank"),
                        hn_id=story_dict.get("rank"),  # Using rank as proxy for HN ID
                        content_text=story_dict.get("content"),
                    )
                    
                    # Extract and save metadata only if we have content
                    if story_dict.get("content"):
                        click.echo(f"  Extracting metadata for: {story_dict['title'][:50]}...")
                        
                        # Extract category
                        category = extractor.extract_category(
                            story_dict["title"],
                            story_dict.get("content")
                        )
                        database.add_category(story_id, category)
                        click.echo(f"    Category: {category}")
                        
                        # Extract topics
                        topics = extractor.extract_topics(
                            story_dict["title"],
                            story_dict.get("content")
                        )
                        for topic in topics:
                            database.add_topic(story_id, topic)
                        if topics:
                            click.echo(f"    Topics: {', '.join(topics)}")
                
                database.close()
                click.echo(f"✅ Saved {len(story_dicts)} stories to database")
    
    except KeyboardInterrupt:
        click.echo("\n\n⚠️  Interrupted by user")
    except Exception as e:
        click.echo(f"\n❌ Error: {e}", err=True)
        raise click.Abort()


@cli.command()
def list_models():
    """List available Ollama models on your system."""
    try:
        import ollama
        models = ollama.list()
        
        if not models or not models.get('models'):
            click.echo("No Ollama models found. Install models with: ollama pull <model-name>")
            return
        
        click.echo("Available Ollama models:\n")
        for model in models['models']:
            name = model.get('model', 'unknown')
            size = model.get('size', 0)
            size_gb = size / (1024**3) if size else 0
            click.echo(f"  • {name} ({size_gb:.1f} GB)")
    
    except Exception as e:
        click.echo(f"Error listing models: {e}", err=True)


@cli.command()
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def categories(db):
    """List all categories in the database."""
    try:
        database = Database(db)
        cats = database.get_all_categories()
        
        if not cats:
            click.echo("No categories found in database.")
            click.echo("Run 'ai-browse hackernews' first to populate the database.")
            return
        
        click.echo("📁 Categories in database:\n")
        for cat in cats:
            click.echo(f"  • {cat}")
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def technologies(db):
    """List all technologies in the database (legacy - use 'topics' instead)."""
    try:
        database = Database(db)
        techs = database.get_all_technologies()
        
        if not techs:
            click.echo("No technologies found in database.")
            click.echo("This is the old table. Use 'ai-browse topics' instead.")
            database.close()
            return
        
        click.echo("💻 Technologies in database (legacy):\n")
        for tech in techs:
            click.echo(f"  • {tech}")
        
        click.echo("\nℹ️  Note: Use 'ai-browse topics' for the newer topic-based system.")
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def topics(db):
    """List all topics in the database."""
    try:
        database = Database(db)
        topic_list = database.get_all_topics()
        
        if not topic_list:
            click.echo("No topics found in database.")
            click.echo("Run 'ai-browse hackernews' first to populate the database.")
            database.close()
            return
        
        click.echo("🏷️  Topics in database:\n")
        for topic in topic_list:
            click.echo(f"  • {topic}")
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.argument("category_name")
@click.option(
    "--limit",
    "-n",
    default=10,
    help="Maximum number of stories to show (default: 10)",
    type=int,
)
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def by_category(category_name, limit, db):
    """Show stories from a specific category.
    
    Example:
        ai-browse by-category "AI/ML"
        ai-browse by-category "Web Development" -n 5
    """
    try:
        database = Database(db)
        stories = database.get_stories_by_category(category_name, limit=limit)
        
        if not stories:
            click.echo(f"No stories found in category: {category_name}")
            click.echo("\nAvailable categories:")
            for cat in database.get_all_categories():
                click.echo(f"  • {cat}")
            database.close()
            return
        
        click.echo(f"📚 Stories in category '{category_name}':\n")
        
        for story in stories:
            score_str = f"{story['score']}pts" if story['score'] else "N/A"
            comments_str = f"{story['comments']} comments" if story['comments'] else "N/A"
            
            click.echo(f"• {story['title']}")
            click.echo(f"  🔗 {story['url']}")
            click.echo(f"  ⬆️  {score_str} | 💬 {comments_str}")
            click.echo()
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.argument("tech_name")
@click.option(
    "--limit",
    "-n",
    default=10,
    help="Maximum number of stories to show (default: 10)",
    type=int,
)
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def by_tech(tech_name, limit, db):
    """Show stories mentioning a specific technology (legacy - use by-topic).
    
    Example:
        ai-browse by-tech Python
        ai-browse by-tech React -n 5
    """
    try:
        database = Database(db)
        stories = database.get_stories_by_technology(tech_name, limit=limit)
        
        if not stories:
            click.echo(f"No stories found mentioning: {tech_name}")
            click.echo("\nℹ️  Tip: Use 'ai-browse by-topic' for the newer topic-based system.")
            click.echo("\nAvailable technologies:")
            for tech in database.get_all_technologies():
                click.echo(f"  • {tech}")
            database.close()
            return
        
        click.echo(f"💻 Stories mentioning '{tech_name}' (legacy):\n")
        
        for story in stories:
            score_str = f"{story['score']}pts" if story['score'] else "N/A"
            comments_str = f"{story['comments']} comments" if story['comments'] else "N/A"
            
            click.echo(f"• {story['title']}")
            click.echo(f"  🔗 {story['url']}")
            click.echo(f"  ⬆️  {score_str} | 💬 {comments_str}")
            click.echo()
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.argument("topic_name")
@click.option(
    "--limit",
    "-n",
    default=10,
    help="Maximum number of stories to show (default: 10)",
    type=int,
)
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def by_topic(topic_name, limit, db):
    """Show stories related to a specific topic.
    
    Example:
        ai-browse by-topic Python
        ai-browse by-topic "Machine Learning" -n 5
    """
    try:
        database = Database(db)
        stories = database.get_stories_by_topic(topic_name, limit=limit)
        
        if not stories:
            click.echo(f"No stories found for topic: {topic_name}")
            click.echo("\nAvailable topics:")
            for topic in database.get_all_topics():
                click.echo(f"  • {topic}")
            database.close()
            return
        
        click.echo(f"🏷️  Stories about '{topic_name}':\n")
        
        for story in stories:
            score_str = f"{story['score']}pts" if story['score'] else "N/A"
            comments_str = f"{story['comments']} comments" if story['comments'] else "N/A"
            
            click.echo(f"• {story['title']}")
            click.echo(f"  🔗 {story['url']}")
            click.echo(f"  ⬆️  {score_str} | 💬 {comments_str}")
            click.echo()
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@cli.command()
@click.option(
    "--limit",
    "-n",
    default=10,
    help="Maximum number of stories to show (default: 10)",
    type=int,
)
@click.option(
    "--db",
    default="hackernews.db",
    help="Database file path (default: hackernews.db)",
)
def recent(limit, db):
    """Show recently fetched stories from database.
    
    Example:
        ai-browse recent
        ai-browse recent -n 20
    """
    try:
        database = Database(db)
        stories = database.get_recent_stories(limit=limit)
        
        if not stories:
            click.echo("No stories found in database.")
            click.echo("Run 'ai-browse hackernews' first to populate the database.")
            database.close()
            return
        
        click.echo(f"🕒 Recent stories (last {len(stories)}):\n")
        
        for story in stories:
            score_str = f"{story['score']}pts" if story['score'] else "N/A"
            comments_str = f"{story['comments']} comments" if story['comments'] else "N/A"
            
            click.echo(f"• {story['title']}")
            click.echo(f"  🔗 {story['url']}")
            click.echo(f"  ⬆️  {score_str} | 💬 {comments_str}")
            click.echo(f"  📅 Fetched: {story['fetched_at']}")
            click.echo()
        
        database.close()
    
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


def main():
    """Entry point for CLI."""
    cli()


if __name__ == "__main__":
    main()
