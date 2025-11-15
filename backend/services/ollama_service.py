import os
import requests
import json
from typing import List, Generator

# Get the base URL for the Ollama service from the environment variable
# This is set in docker-compose.yml to "http://ollama:11434"
# We provide a fallback to "http://localhost:11434" for local testing
OLLAMA_API_URL = os.environ.get("OLLAMA_API_BASE_URL", "http://localhost:11434")

def stream_ollama_chat(model: str, messages: List[dict]) -> Generator[str, None, None]:
    """
    Sends a chat request to the Ollama API and streams the response.
    
    :param model: The name of the model to use (e.g., 'llama2', 'mistral')
    :param messages: A list of message dictionaries (e.g., [{"role": "user", "content": "Hi"}])
    :return: A generator that yields chunks of the response content.
    """
    try:
        url = f"{OLLAMA_API_URL}/api/chat"
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": True # Enable streaming
        }
        
        # Use requests with stream=True to handle the streaming response
        with requests.post(url, json=payload, stream=True, timeout=120) as response:
            response.raise_for_status() # Raise an exception for bad status codes
            
            # Process the streaming response line by line
            for line in response.iter_lines():
                if line:
                    try:
                        # Each line is a JSON object
                        chunk = json.loads(line.decode('utf-8'))
                        
                        # Check if the chunk contains the message content
                        # For Ollama's chat API, the content is in chunk['message']['content']
                        if "message" in chunk and "content" in chunk["message"]:
                            content_piece = chunk["message"]["content"]
                            yield content_piece
                        
                        # The 'done' key indicates the end of the stream
                        if chunk.get("done", False):
                            break
                            
                    except json.JSONDecodeError:
                        print(f"Failed to decode JSON chunk: {line}")
                    except Exception as e:
                        print(f"Error processing stream chunk: {e}")
                        
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to Ollama service at {url}: {e}")
        yield f"Error: Could not connect to Ollama service. Details: {e}"
    except Exception as e:
        print(f"An unexpected error occurred in stream_ollama_chat: {e}")
        yield f"Error: An unexpected error occurred. Details: {e}"