from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Generator
from backend.db.database import get_db, User, Conversation
from backend.schemas import (
    Conversation as ConversationSchema, 
    ConversationWithMessages,
    MessageCreate
)
from backend.services import (
    auth_service, 
    chat_service, 
    ollama_service, 
    logging_service, 
    cache_service # <-- Import the new cache service
)

router = APIRouter()

# --- Conversation History Endpoints ---

@router.get("/conversations", response_model=List[ConversationSchema])
def get_user_conversations(
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all conversations for the currently authenticated user.
    """
    return chat_service.get_conversations_by_user(db, user_id=current_user.id)

@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
def get_single_conversation(
    conversation_id: int,
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a single conversation with all its messages.
    Ensures the user owns the conversation.
    """
    convo = chat_service.get_conversation_with_messages(db, conversation_id=conversation_id, user_id=current_user.id)
    if not convo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found or access denied")
    return convo

# --- Chat Streaming Endpoint ---

@router.post("/chat/send")
def stream_chat(
    message_in: MessageCreate,
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Main endpoint for sending a message and receiving a streaming response.
    *** NOW WITH CACHING ***
    """
    
    try:
        # 1. Get or create the conversation
        convo = chat_service.get_or_create_conversation(
            db, 
            user_id=current_user.id, 
            conversation_id=message_in.conversation_id
        )
        
        # 2. Add the user's message to the database
        chat_service.add_message(
            db, 
            conversation_id=convo.id, 
            role="user", 
            content=message_in.content
        )
        
        # 3. Log the user's prompt event
        logging_service.log_event(
            db, 
            "PROMPT_SENT", 
            user_id=current_user.id, 
            metadata={"conversation_id": convo.id, "model": message_in.model_name}
        )
        
        # 4. *** CHECK CACHE ***
        # We create a simple cache key based on the prompt's content and model
        cache_key = f"chat:{message_in.model_name}:{message_in.content}"
        cached_response = cache_service.get_cache(cache_key)
        
        if cached_response:
            # --- CACHE HIT ---
            logging_service.log_event(db, "CACHE_HIT", user_id=current_user.id, metadata={"key": cache_key})
            
            # 5. Save the cached model response to chat history
            chat_service.add_message(
                db, 
                conversation_id=convo.id, 
                role="model", 
                content=cached_response
            )
            
            # 6. Create a simple generator to stream the cached response
            def cache_generator():
                yield cached_response
                
            return StreamingResponse(cache_generator(), media_type="text/plain")

        # --- CACHE MISS ---
        # 5. Get the full message history formatted for Ollama
        message_history = chat_service.get_messages_for_ollama(db, conversation_id=convo.id)
        
        # 6. Create the streaming generator
        def response_generator():
            full_response_content = ""
            try:
                # Iterate over the streaming chunks from Ollama
                for chunk in ollama_service.stream_ollama_chat(message_in.model_name, message_history):
                    full_response_content += chunk
                    yield chunk
            
            except Exception as e:
                print(f"Error during chat streaming: {e}")
                logging_service.log_event(
                    db, 
                    "STREAM_ERROR", 
                    user_id=current_user.id, 
                    metadata={"conversation_id": convo.id, "error": str(e)}
                )
                yield f"An error occurred: {e}"
            
            finally:
                # 7. After the stream is complete, save the full model response to the DB
                if full_response_content:
                    chat_service.add_message(
                        db, 
                        conversation_id=convo.id, 
                        role="model", 
                        content=full_response_content
                    )
                    
                    # 8. *** SAVE TO CACHE ***
                    cache_service.set_cache(cache_key, full_response_content)
                    
                    # 9. Log the model's response event
                    logging_service.log_event(
                        db, 
                        "RESPONSE_RECEIVED", 
                        user_id=current_user.id, 
                        metadata={"conversation_id": convo.id, "model": message_in.model_name, "cached": False}
                    )
        
        return StreamingResponse(response_generator(), media_type="text/plain")
        
    except Exception as e:
        print(f"Error in /chat/send endpoint: {e}")
        logging_service.log_event(
            db, 
            "CHAT_ERROR", 
            user_id=current_user.id, 
            metadata={"error": str(e)}
        )
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")