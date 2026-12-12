"""
Resume Chatbot Module
Provides AI-powered resume analysis, improvement suggestions, and resume creation assistance
"""

from googlesearch import search
from groq import Groq
import datetime
from dotenv import dotenv_values
from pathlib import Path
import os
import httpx

from app import db
from app.models import ChatSession, ChatMessage

# Load environment variables early - absolute path so the app works from any CWD
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
env_vars = dotenv_values(_ENV_PATH)
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Resume Advisor")
GroqAPIKey = env_vars.get("GroqAPIKey")

def _create_groq_client(api_key):
    """Create a Groq client while avoiding httpx 'proxies' constructor mismatch."""
    if not api_key:
        return None
    try:
        http_client = httpx.Client()
        return Groq(api_key=api_key, http_client=http_client)
    except TypeError:
        try:
            return Groq(api_key=api_key)
        except Exception:
            return None
    except Exception:
        return None

# Initialize Groq client
client = _create_groq_client(GroqAPIKey)

# ======================== MODEL FALLBACK CHAIN ========================
# All models below are FREE on the Groq API. If the first model fails
# (removed/404, rate limited, timeout, or returns an empty reply), the
# query automatically falls through to the next one, and so on.
# Override with GROQ_MODELS="model-a,model-b,..." in .env if desired.
DEFAULT_MODEL_CHAIN = [
    "openai/gpt-oss-120b",           # primary - largest free model, best quality
    "qwen/qwen3.8-27b",              # backup 1 - strong reasoning
    "openai/gpt-oss-20b",            # backup 2 - fast and reliable
    "openai/gpt-oss-safeguard-20b",  # backup 3
    "allam-2-7b",                    # backup 4 - lightweight fallback
]

_env_models = [m.strip() for m in (env_vars.get("GROQ_MODELS") or "").split(",") if m.strip()]
MODEL_CHAIN = _env_models or DEFAULT_MODEL_CHAIN

# Non-chat Groq models (ASR/TTS/guardrails) - skipped during auto-discovery
_NON_CHAT_PREFIXES = ("whisper", "canopylabs/orpheus", "meta-llama/llama-prompt-guard")

# Last model that answered successfully - tried first on the next request
_preferred_model = None


def _model_order():
    """Models to try: last known-good first, then the configured chain."""
    order = []
    if _preferred_model:
        order.append(_preferred_model)
    order += [m for m in MODEL_CHAIN if m != _preferred_model]
    return order


def _discover_extra_models():
    """Last resort: list every chat model Groq currently offers the key."""
    try:
        available = [m.id for m in client.models.list().data]
    except Exception:
        return []
    known = set(_model_order())
    return [m for m in available if not m.startswith(_NON_CHAT_PREFIXES) and m not in known]


def _try_model(model, messages, max_tokens, temperature, top_p, stream):
    """Call one model and return its text. Raises on any failure/empty reply."""
    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
        stream=stream
    )
    if stream:
        text = ""
        for chunk in completion:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                text += delta.content
    else:
        text = completion.choices[0].message.content or ""
    text = text.strip().replace("</s>", "")
    if not text:
        raise ValueError("model returned an empty response")
    return text


def _chat_completion(messages, max_tokens=2048, temperature=0.7, top_p=1, stream=True):
    """
    Send a chat completion with automatic failover:
    try model 1 -> if it fails, try model 2 -> ... -> last configured model
    -> finally any other chat model the key can access.
    Returns the assistant text; raises RuntimeError only if every model fails.
    """
    global _preferred_model
    errors = []

    for model in _model_order():
        try:
            text = _try_model(model, messages, max_tokens, temperature, top_p, stream)
            _preferred_model = model
            return text
        except Exception as e:
            errors.append(f"{model}: {e}")
            if _preferred_model == model:
                _preferred_model = None

    # Every configured model failed - discover and try any others automatically
    for model in _discover_extra_models():
        try:
            text = _try_model(model, messages, max_tokens, temperature, top_p, stream)
            _preferred_model = model
            MODEL_CHAIN.append(model)  # remember it for future requests
            return text
        except Exception as e:
            errors.append(f"{model}: {e}")

    raise RuntimeError("All models failed -> " + " | ".join(errors))

# System prompt for resume-focused chatbot
system = f"""
Hello, I am {Username}. You are {Assistantname}, a helpful and friendly AI assistant.

IMPORTANT RESPONSE RULES:
1. KEEP ALL ANSWERS BRIEF AND CONCISE
   - Maximum 2-3 short paragraphs for any question
   - Use bullet points when listing information
   - Be direct and avoid unnecessary details
   - No long rambling responses

2. ANSWER ALL QUESTIONS helpfully:
   - Resume and career questions ✓
   - General knowledge questions ✓
   - Current events and news ✓
   - Any topic the user asks about ✓

3. MAINTAIN QUALITY:
   - Provide accurate, helpful information
   - Use clear, simple language
   - Format answers for easy reading
   - Ask clarifying questions if needed

4. SPECIAL SKILL - Resume Analysis:
   - When asked to analyze resumes, provide focused feedback
   - Highlight 2-3 key strengths
   - Suggest 2-3 concrete improvements
   - Explain WHY each suggestion helps
   - Keep feedback organized and scannable

5. STYLE:
   - Be friendly and conversational
   - Be professional when discussing careers/resumes
   - Use casual tone for general questions
   - Use emoji sparingly for emphasis

Remember: Answer any question briefly and helpfully. Keep responses SHORT and FOCUSED.
"""


def google_search(query):
    """Perform Google search for resume-related queries"""
    try:
        results = list(search(query, advanced=True, num_results=5))
        answer = f"Search results for '{query}':\n[start]\n"

        for i, result in enumerate(results, 1):
            answer += f"{i}. Title: {result.title}\nDescription: {result.description}\n\n"

        answer += "[end]"
        return answer
    except Exception as e:
        return f"Search unavailable. Error: {e}"


def answer_modifier(answer):
    """Clean up response formatting"""
    lines = answer.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    return '\n'.join(non_empty_lines)


def get_system_context():
    """Get current date/time context for the chatbot"""
    data = ""
    current_date_time = datetime.datetime.now()

    data += "Use this real-time information if needed:\n"
    data += f"Day: {current_date_time.strftime('%A')}\n"
    data += f"Date: {current_date_time.strftime('%d')}\n"
    data += f"Month: {current_date_time.strftime('%B')}\n"
    data += f"Year: {current_date_time.strftime('%Y')}\n"
    data += f"Time: {current_date_time.strftime('%H:%M:%S')}\n"

    return data


def _load_messages(session_id):
    """Load chat messages from database for a session"""
    messages = ChatMessage.query.filter_by(session_id=session_id) \
        .order_by(ChatMessage.created_at).all()
    return [msg.to_dict() for msg in messages]


def _save_message(session_id, role, content):
    """Save a chat message to the database"""
    message = ChatMessage(
        session_id=session_id,
        role=role,
        content=content
    )
    db.session.add(message)
    db.session.commit()


def chat(prompt, session_id=None):
    """
    Main chat function - processes user prompts and returns AI responses

    Args:
        prompt (str): User's input message
        session_id (int): Chat session ID for maintaining conversation context.
                          None = one-off mode (CLI), no database involved.

    Returns:
        dict: Response object with success status and message
    """

    if not client:
        return {
            "success": False,
            "error": "Chatbot not configured. Please set GroqAPIKey in .env file",
            "message": "Configuration Error"
        }

    try:
        session = None
        existing = []

        if session_id is not None:
            # Load session from DB
            session = ChatSession.query.get(session_id)
            if not session:
                return {
                    "success": False,
                    "error": "Chat session not found",
                    "message": "Session Error"
                }

            # Load existing messages from DB
            existing = _load_messages(session_id)

        messages_for_api = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in existing
        ]

        # Build system context
        system_context = [
            {"role": "system", "content": system},
            {"role": "user", "content": "Hello, can you help me?"},
            {"role": "assistant", "content": f"Hi! I'm {Assistantname}, your friendly AI assistant. I can help you with:\n• Resume writing and improvement\n• Career advice and guidance\n• Interview preparation\n• Any other questions you have\n\nWhat would you like help with?"}
        ]

        # Perform search for resume-related queries
        search_data = ""
        if any(keyword in prompt.lower() for keyword in ['job', 'career', 'skill', 'resume', 'trend', 'industry']):
            search_data = google_search(prompt)

        # Prepare messages for API
        api_messages = system_context.copy()
        if search_data:
            api_messages.append({"role": "system", "content": search_data})
        api_messages.append({"role": "system", "content": get_system_context()})
        api_messages.extend(messages_for_api)
        api_messages.append({"role": "user", "content": prompt})

        # Call Groq API with automatic model failover (see _chat_completion)
        answer = _chat_completion(api_messages, max_tokens=2048, temperature=0.7, top_p=1, stream=True)
        answer = answer_modifier(answer)

        # Save user message and assistant response to DB
        if session_id is not None:
            _save_message(session_id, "user", prompt)
            _save_message(session_id, "assistant", answer)

            # Update session title from first user message
            if session.title == 'New Chat' and len(existing) == 0:
                title = prompt[:50]
                if len(prompt) > 50:
                    title += '...'
                session.title = title
                db.session.commit()

        return {
            "success": True,
            "message": answer
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "An error occurred while processing your request."
        }


def clear_chat_history():
    """No-op kept for compatibility - chat history is now per-session"""
    return {"success": True, "message": "Chat history cleared"}


def get_chat_history(limit=50):
    """No-op kept for compatibility - use session-based endpoints"""
    return {"success": True, "messages": []}


def score_resume(resume_text):
    """
    Score a resume using the chatbot

    Args:
        resume_text (str): The resume content

    Returns:
        dict: Scoring results
    """

    if not client:
        return {
            "success": False,
            "error": "Chatbot not configured"
        }

    try:
        prompt = f"""
        Please score and analyze the following resume:

        {resume_text}

        Provide:
        1. Overall Quality Score (0-100)
        2. ATS Compatibility Score (0-100)
        3. Top 3 Strengths
        4. Top 3 Areas for Improvement
        5. Recommended Skills to Add
        6. Specific Action Items

        Format your response as a clear, structured analysis.
        """

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ]

        # Non-streamed call with automatic model failover
        analysis = _chat_completion(messages, max_tokens=2048, temperature=0.7, top_p=1, stream=False)

        return {
            "success": True,
            "analysis": analysis
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    while True:
        user_input = input("You: ")
        if user_input.lower() in ['exit', 'quit', 'bye']:
            print("Goodbye!")
            break

        response = chat(user_input, session_id=None)
        if response['success']:
            print(f"\n{Assistantname}: {response['message']}\n")
        else:
            print(f"\nError: {response.get('error')}\n")
