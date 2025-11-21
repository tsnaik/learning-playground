"""Helper functions for interacting with LLM models (Gemini and Ollama)."""

import ollama
from google import genai


def ask_gemini(prompt, image_path):
    """
    Send a prompt and image to Gemini model and get JSON response.
    
    Args:
        prompt: Text prompt to send to the model
        image_path: Path to the image file
        
    Returns:
        JSON string response from the model
    """
    client = genai.Client()
    
    with open(image_path, 'rb') as f:
        image_bytes = f.read()
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            genai.types.Part.from_bytes(
                data=image_bytes,
                mime_type='image/jpeg',
            ),
            prompt
        ],
        config={
            "response_mime_type": "application/json"
        }
    )
    return response.text


def ask_ollama(prompt, image_path):
    """
    Send a prompt and image to Ollama model and get JSON response.
    
    Args:
        prompt: Text prompt to send to the model
        image_path: Path to the image file
        
    Returns:
        JSON string response from the model
    """
    response = ollama.chat(
        model='llava:latest',
        messages=[{
            'role': 'user',
            'content': prompt,
            'images': [image_path]
        }],
        format='json',
        options={'temperature': 0}
    )
    
    return response['message']['content']
