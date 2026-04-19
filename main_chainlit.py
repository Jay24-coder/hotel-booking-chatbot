import chainlit as cl
from io import BytesIO
import whisper
import numpy as np
import asyncio
from app.services.agent_service import AgentService
from app.monitoring.tracing import get_langfuse_handler
from app.demo.personas import DEMO_PERSONAS, DEFAULT_THREAD_ID
from loguru import logger

# Load Whisper once at startup
print("Loading Whisper model...")
model = whisper.load_model("base")
print("Whisper model loaded!")

agent_service = AgentService()
langfuse_handler = get_langfuse_handler()


def _get_latest_persona(thread_id: str) -> dict:
    """Get the latest booking/persona for a thread_id (handles both array and single dict formats)."""
    bookings = DEMO_PERSONAS.get(thread_id, [])
    if isinstance(bookings, list):
        return bookings[-1] if bookings else {}
    return bookings if bookings else {}


@cl.on_chat_start
async def start():
    # Demo: no onboarding; hardcode thread_id (one of two personas)
    if not cl.user_session.get("user_state"):
        thread_id = DEFAULT_THREAD_ID
        bookings = DEMO_PERSONAS.get(thread_id, [])
        # Handle both array format (new) and single dict format (legacy)
        if isinstance(bookings, list):
            persona = bookings[-1] if bookings else {}
        else:
            persona = bookings if bookings else {}
        email = persona.get("email", "anonymous@example.com") or "anonymous@example.com"

        cl.user_session.set("user_state", {
            "thread_id": thread_id,
            "email": email,
        })

        user_name = (persona.get("name") or "Guest").strip() or "Guest"
        welcome_msg = (
            f"Hey {user_name.split(' ')[0]} 😊\n"
            "I’m Ease from BookEase.\n"
            "What can I help you with today?"
        )
        await cl.Message(content=welcome_msg).send()


@cl.on_audio_start
async def on_audio_start():
    if cl.user_session.get("is_recording"):
        print("DEBUG: Already recording, ignoring duplicate start")
        return True
    
    print("DEBUG: on_audio_start called")
    cl.user_session.set("is_recording", True)
    cl.user_session.set("audio_buffer", None)

    # Save the recording message so we can remove it later
    recording_msg = cl.Message(
        content="🎤 Recording... Speak now! (stop with P or button)"
    )
    await recording_msg.send()

    # Store it in user session
    cl.user_session.set("recording_message", recording_msg)

    return True


@cl.on_audio_chunk
async def on_audio_chunk(chunk: cl.InputAudioChunk):
    print(f"DEBUG: on_audio_chunk received! size = {len(chunk.data)} bytes")
    
    if not cl.user_session.get("is_recording"):
        print("DEBUG: Ignoring chunk - not in recording state")
        return
    
    audio_buffer = cl.user_session.get("audio_buffer")
    if audio_buffer is None:
        audio_buffer = BytesIO()
        cl.user_session.set("audio_buffer", audio_buffer)
    
    audio_buffer.write(chunk.data)


@cl.on_audio_end
async def on_audio_end():
    print("DEBUG: on_audio_end called")
    
    cl.user_session.set("is_recording", False)
    
    # Remove the "Recording..." message **immediately**
    recording_msg = cl.user_session.get("recording_message")
    if recording_msg is not None:
        await recording_msg.remove()
        cl.user_session.set("recording_message", None)   # clean up

    audio_buffer: BytesIO = cl.user_session.get("audio_buffer")
    if not audio_buffer or audio_buffer.tell() == 0:
        await cl.Message(content="No audio captured (buffer empty).").send()
        cl.user_session.set("audio_buffer", None)
        return

    audio_buffer.seek(0)
    audio_bytes = audio_buffer.read()
    cl.user_session.set("audio_buffer", None)

    try:
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
        audio_np /= 32768.0
        
        import librosa
        audio_np = librosa.resample(audio_np, orig_sr=24000, target_sr=16000)

        result = model.transcribe(audio_np, fp16=False)
        transcribed_text = result["text"].strip() or "[No clear speech detected]"
        
        await cl.Message(
            content=transcribed_text,
            author="user",
            type="user_message",
        ).send()

        # ─────────────── Agent call ───────────────
        user_state = cl.user_session.get("user_state", {
            "thread_id": DEFAULT_THREAD_ID,
            "email": "anonymous@example.com"
        })
        thread_id = user_state["thread_id"]
        config = {
            "configurable": {
                "thread_id": thread_id,
                "email": user_state["email"],
                "user_profile": _get_latest_persona(thread_id),
            },
            "callbacks": [langfuse_handler]
        }

        logger.info(f"Invoking agent | text='{transcribed_text[:60]}...'")

        thinking_msg = None

        async def show_thinking_after_delay():
            await asyncio.sleep(0.8)           # adjust delay — 0.6 to 1.2s feels natural
            nonlocal thinking_msg
            if thinking_msg is not None:       # already sent meanwhile → skip
                return
            thinking_msg = cl.Message(content="Working on it…")
            await thinking_msg.send()

        # Start the delayed thinking indicator
        thinking_task = asyncio.create_task(show_thinking_after_delay())

        try:
            # Run the blocking invoke_message in a thread executor so it doesn't block the event loop
            # This allows the thinking indicator task to run concurrently
            agent_response = await asyncio.to_thread(
                agent_service.invoke_message,
                message=transcribed_text,
                config=config,
                account_id=1
            )

            agent_message = agent_response["conversation_history"][-1].content

            # If thinking was shown → remove it before showing final answer
            if thinking_msg is not None:
                await thinking_msg.remove()
                thinking_msg = None

            # Cancel the delayed task if it's still pending
            thinking_task.cancel()

            await cl.Message(content=agent_message).send()

        except Exception as e:
            # Also clean up thinking message on error
            if thinking_msg is not None:
                await thinking_msg.remove()
            thinking_task.cancel()

            logger.exception("Audio → agent error")
            await cl.Message(content=f"Error during processing: {str(e)}").send()

        finally:
            # Just in case
            if thinking_msg is not None:
                await thinking_msg.remove()

    except Exception as e:
        logger.exception("Audio → agent error")
        await cl.Message(content=f"Error during processing: {str(e)}").send()


@cl.on_message
async def main(message: cl.Message):
    text = message.content.strip()

    if not text:
        await cl.Message(content="hiii..").send()
        return

    user_state = cl.user_session.get("user_state", {
        "thread_id": DEFAULT_THREAD_ID,
        "email": "anonymous@example.com"
    })
    thread_id = user_state["thread_id"]
    config = {
        "configurable": {
            "thread_id": thread_id,
            "email": user_state["email"],
            "user_profile": _get_latest_persona(thread_id),
        },
        "callbacks": [langfuse_handler]
    }

    thinking_msg = None

    async def show_thinking_after_delay():
        await asyncio.sleep(0.8)           # adjust delay — 0.6 to 1.2s feels natural
        nonlocal thinking_msg
        if thinking_msg is not None:       # already sent meanwhile → skip
            return
        thinking_msg = cl.Message(content="Thinking...")
        await thinking_msg.send()

    # Start the delayed thinking indicator
    thinking_task = asyncio.create_task(show_thinking_after_delay())

    try:
        # Run the blocking invoke_message in a thread executor so it doesn't block the event loop
        # This allows the thinking indicator task to run concurrently
        agent_response = await asyncio.to_thread(
            agent_service.invoke_message,
            message=text,
            config=config,
            account_id=1
        )
        reply = agent_response["conversation_history"][-1].content

        # If thinking was shown → remove it before showing final answer
        if thinking_msg is not None:
            await thinking_msg.remove()
            thinking_msg = None

        # Cancel the delayed task if it's still pending
        thinking_task.cancel()

        await cl.Message(content=reply).send()

    except Exception as e:
        # Also clean up thinking message on error
        if thinking_msg is not None:
            await thinking_msg.remove()
        thinking_task.cancel()

        await cl.Message(content=f"Agent error: {str(e)}").send()

    finally:
        # Just in case
        if thinking_msg is not None:
            await thinking_msg.remove()