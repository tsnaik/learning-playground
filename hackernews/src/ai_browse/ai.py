"""AI/LLM abstraction layer.

This module provides a clean interface for LLM providers that can be
easily swapped between Ollama, OpenAI, Anthropic, etc.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import ollama
import os
import google.generativeai as genai


class LLMInterface(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text completion from prompt.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt for context
            
        Returns:
            Generated text response
        """
        pass

    @abstractmethod
    def chat(self, messages: List[Dict[str, str]]) -> str:
        """Generate response from chat messages.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
                     Example: [{"role": "user", "content": "Hello"}]
            
        Returns:
            Generated text response
        """
        pass


class OllamaProvider(LLMInterface):
    """Ollama implementation of LLM interface."""

    def __init__(self, model: str = "gemma3:4b"):
        """Initialize Ollama provider.
        
        Args:
            model: Model name to use (e.g., 'gemma3:4b', 'qwen2.5', 'mistral')
        """
        self.model = model

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text completion using Ollama.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            
        Returns:
            Generated text response
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        return self.chat(messages)

    def chat(self, messages: List[Dict[str, str]]) -> str:
        """Generate response using Ollama chat API.
        
        Args:
            messages: List of chat messages
            
        Returns:
            Generated response text
        """
        try:
            response = ollama.chat(
                model=self.model,
                messages=messages
            )
            return response['message']['content']
        except Exception as e:
            raise RuntimeError(f"Ollama API error: {e}")


class OpenAIProvider(LLMInterface):
    """OpenAI implementation of LLM interface (placeholder for future use)."""

    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None):
        """Initialize OpenAI provider.
        
        Args:
            model: Model name to use
            api_key: OpenAI API key (will use environment variable if not provided)
        """
        self.model = model
        self.api_key = api_key
        # Note: Actual implementation would import openai and initialize client

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text completion using OpenAI."""
        raise NotImplementedError("OpenAI provider not yet implemented")

    def chat(self, messages: List[Dict[str, str]]) -> str:
        """Generate response using OpenAI chat API."""
        raise NotImplementedError("OpenAI provider not yet implemented")


class GeminiProvider(LLMInterface):
    """Gemini implementation of LLM interface."""

    def __init__(self, model: str = "gemini-2.5-flash", api_key: Optional[str] = None):
        """Initialize Gemini provider.
        
        Args:
            model: Model name to use
            api_key: Gemini API key (will use GEMINI_API_KEY env var if not provided)
        """
        self.model_name = model
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        
        if self.api_key:
            genai.configure(api_key=self.api_key)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text completion using Gemini.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            
        Returns:
            Generated text response
        """
        try:
            model = genai.GenerativeModel(
                self.model_name,
                system_instruction=system_prompt
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            raise RuntimeError(f"Gemini API error: {e}")

    def chat(self, messages: List[Dict[str, str]]) -> str:
        """Generate response using Gemini.
        
        Args:
            messages: List of chat messages
            
        Returns:
            Generated response text
        """
        system_instruction = None
        gemini_messages = []
        
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            
            if role == "system":
                system_instruction = content
            elif role == "user":
                gemini_messages.append({"role": "user", "parts": [content]})
            elif role == "assistant":
                gemini_messages.append({"role": "model", "parts": [content]})
                
        try:
            model = genai.GenerativeModel(
                self.model_name,
                system_instruction=system_instruction
            )
            response = model.generate_content(gemini_messages)
            return response.text
        except Exception as e:
            raise RuntimeError(f"Gemini API error: {e}")

def create_llm(
    provider: str = "ollama",
    model: Optional[str] = None,
    **kwargs
) -> LLMInterface:
    """Factory function to create LLM provider instances.
    
    This allows easy swapping between different LLM providers.
    
    Args:
        provider: Provider to use ('ollama', 'openai', etc.)
        model: Model name (provider-specific defaults if not specified)
        **kwargs: Additional provider-specific arguments
        
    Returns:
        LLMInterface implementation
        
    Example:
        >>> llm = create_llm("ollama", model="gemma3:4b")
        >>> response = llm.generate("Summarize this text...")
    """
    if provider == "ollama":
        model = model or "gemma3:4b"
        print(f"Using Ollama model: {model}")
        return OllamaProvider(model=model, **kwargs)
    elif provider == "openai":
        model = model or "gpt-4o-mini"
        return OpenAIProvider(model=model, **kwargs)
    elif provider == "gemini":
        model = model or "gemini-2.5-flash"
        return GeminiProvider(model=model, **kwargs)
    else:
        raise ValueError(f"Unsupported provider: {provider}")


class Extractor:
    """High-level interface for extracting metadata from text."""
    
    def __init__(self, llm: Optional[LLMInterface] = None):
        """Initialize extractor.
        
        Args:
            llm: LLM provider instance (creates default Ollama if not provided)
        """
        self.llm = llm or create_llm()
    
    def extract_category(self, title: str, content: Optional[str] = None) -> str:
        """Extract the main category/topic of an article.
        
        Args:
            title: Article title
            content: Optional article content (first few hundred chars is fine)
            
        Returns:
            Category name (e.g., "AI/ML", "Web Development", "DevOps")
        """
        system_prompt = (
            "You are a helpful assistant that categorizes tech articles. "
            "Choose ONE category from this list: "
            "AI/ML, Web Development, Mobile Development, DevOps, Security, "
            "Database, Cloud Computing, Programming Languages, Hardware, "
            "Startups/Business, Open Source, Other. "
            "Reply with ONLY the category name, nothing else."
        )
        
        text = f"Title: {title}"
        if content:
            text += f"\nContent preview: {content[:300]}"
        
        user_prompt = f"Categorize this article:\n{text}"
        
        try:
            response = self.llm.generate(user_prompt, system_prompt)
            # Clean up response (remove extra text)
            category = response.strip().split('\n')[0]
            return category
        except Exception as e:
            print(f"Warning: Category extraction failed: {e}")
            return "Other"
    
    def extract_topics(self, title: str, content: Optional[str] = None) -> List[str]:
        """Extract key topics/keywords from an article.
        
        Args:
            title: Article title
            content: Optional article content
            
        Returns:
            List of topic keywords (e.g., ["Python", "Machine Learning", "Docker"])
        """
        system_prompt = (
            "You are a helpful assistant that extracts key topics and keywords from tech articles. "
            "Extract the most important and specific topics, including: "
            "- Programming languages (Python, Rust, JavaScript) "
            "- Frameworks and libraries (React, FastAPI, TensorFlow) "
            "- Tools and platforms (Docker, Kubernetes, AWS, Cloudflare) "
            "- Databases (PostgreSQL, Redis, MongoDB) "
            "- Tech concepts (Machine Learning, Blockchain, WebAssembly) "
            "- Products and services (only if central to the article) "
            "Focus on technical topics that someone would search for. "
            "Reply with ONLY a comma-separated list of 3-5 topics, or 'None' if no clear topics. "
            "Examples: Python, Docker, AWS, Machine Learning, PostgreSQL"
        )
        
        text = f"Title: {title}"
        if content:
            text += f"\nContent preview: {content[:500]}"
        
        user_prompt = f"What are the key technical topics in this article?\n{text}"
        
        try:
            response = self.llm.generate(user_prompt, system_prompt)
            # Parse comma-separated list
            response = response.strip()
            
            # Check for "none" responses
            if response.lower() in ['none', 'n/a', 'not applicable', 'nothing', 'no clear topics']:
                return []
            
            # Split and clean
            topics = [topic.strip() for topic in response.split(',')]
            # Remove empty strings, "None", and limit to 5 topics
            topics = [topic for topic in topics if topic and topic.lower() not in ['none', 'n/a']][:5]
            return topics
            
        except Exception as e:
            print(f"Warning: Topic extraction failed: {e}")
            return []


class Summarizer:
    """High-level interface for text summarization."""

    def __init__(self, llm: Optional[LLMInterface] = None):
        """Initialize summarizer.
        
        Args:
            llm: LLM provider instance (creates default Ollama if not provided)
        """
        self.llm = llm or create_llm()

    def summarize_stories(self, stories: List[Dict], max_stories: int = 10) -> str:
        """Summarize a list of news stories.
        
        Args:
            stories: List of story dictionaries
            max_stories: Maximum number of stories to include
            
        Returns:
            Summary text
        """
        # Prepare stories for summarization
        stories_text = []
        for i, story in enumerate(stories[:max_stories], 1):
            title = story.get("title", "No title")
            url = story.get("url", "No URL")
            score = story.get("score", "N/A")
            comments = story.get("comments", "N/A")
            content = story.get("content", None)
            
            story_entry = (
                f"{i}. {title}\n"
                f"   URL: {url}\n"
                f"   Score: {score} | Comments: {comments}"
            )
            
            # Include article content if available
            if content:
                story_entry += f"\n   Content: {content[:500]}..."  # Limit content preview
            
            stories_text.append(story_entry)

        stories_str = "\n\n".join(stories_text)

        system_prompt = (
            "You are a helpful assistant that summarizes news stories. "
            "Provide clear, concise summaries highlighting the most interesting stories. "
            "When article content is provided, focus on the key points from the actual content."
            "Do not add your own opinions and interpretations. Stick to the facts."
        )

        user_prompt = (
            f"Here are the top {len(stories[:max_stories])} stories from Hacker News:\n\n"
            f"{stories_str}\n\n"
            "Please provide a detailed summary of the articles, "
            "highlighting key themes and notable items from the article content."
        )

        return self.llm.generate(user_prompt, system_prompt)
    
    def summarize_article(self, title: str, url: str, content: str) -> str:
        """Summarize a single article.
        
        Args:
            title: Article title
            url: Article URL
            content: Article text content
            
        Returns:
            Summary text
        """
        system_prompt = (
            "You are a helpful assistant that summarizes web articles. "
            "Provide clear, concise summaries focusing on the main points."
        )
        
        user_prompt = (
            f"Article: {title}\n"
            f"URL: {url}\n\n"
            f"Content:\n{content[:3000]}\n\n"  # Limit to first 3000 chars
            "Please provide a concise summary (2-3 sentences) of the main points of this article."
        )
        
        return self.llm.generate(user_prompt, system_prompt)
