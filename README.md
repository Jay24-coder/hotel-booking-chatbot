# Hotel Booking Chatbot

A Chainlit-based intelligent chatbot system for hotel bookings that helps customers search for hotels and manage their reservations. The system uses LangGraph and OpenAI's GPT models to provide AI-powered conversation routing and hotel search capabilities. It features an interactive chat interface with both text and audio input support, powered by OpenAI Whisper for voice-to-text transcription. The assistant "Ease" from BookEase provides tools for retrieving booking details

## Features

- **Booking Details Retrieval** - Retrieve and view existing booking information and status
- **FAQ** - Answer frequently asked questions about hotel amenities, policies, check-in/check-out times, Wi-Fi, pool hours, gym facilities, breakfast menu, cancellation policies, and other general hotel services
- **Audio Input** - Voice-to-text transcription using OpenAI Whisper, allowing users to speak their requests naturally
- **Text Chat** - Traditional text-based messaging interface for typed conversations
- **AI-Powered Conversation Routing** - Intelligent routing of customer queries to appropriate agents using OpenAI GPT models
- **LangGraph-Based Agent Orchestration** - Advanced workflow orchestration using LangGraph for managing complex conversation flows

## Tech Stack

- **Frontend Framework:** Chainlit
- **AI/ML:** LangGraph, LangChain, OpenAI (GPT models)
- **Audio Processing:** OpenAI Whisper, librosa
- **Database:** PostgreSQL
- **Integrations:** Typesense (for search)
- **Monitoring:** Langfuse
- **Logging:** Loguru

## Prerequisites

Before you begin, ensure you have the following:

- **Python 3.x** - Python 3.8 or higher recommended
- **PostgreSQL Database** - A running PostgreSQL instance for data storage
- **OpenAI API Key** - Access to OpenAI API for GPT models
- **Audio Processing Support** - System capable of handling audio input (microphone access for voice features)

## Installation

Follow these steps to set up the project:

1. **Clone the repository:**
   ```bash
   git clone https://gitlab.focalworks.in/focalworks/labs/poc-projects/poc-focalverse/hotel-booking-chatbot.git
   cd hotel-booking-chatbot
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the root directory and configure the required environment variables (see Configuration section below).

## Configuration

Create a `.env` file in the root directory with the following environment variables:

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `OPENAI_API_KEY` | OpenAI API key for GPT models | - | Yes |
| `OPENAI_MODEL` | OpenAI model name to use | `gpt-4.1-mini` | No |
| `OPENAI_TEMPERATURE` | Temperature setting for model responses | `0.3` | No |
| `POSTGRES_DB_URI` | PostgreSQL database connection string | - | Yes |
| `LOGS_DIR` | Directory where Loguru writes log files | `./logs` | No |

### Example `.env` file:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-mini
OPENAI_TEMPERATURE=0.3
POSTGRES_DB_URI=postgresql://user:password@localhost:5432/dbname
USE_GIFTING_RESPONSE=false
# Optional: override where logs are written (default is ./logs)
# LOGS_DIR=/absolute/path/to/logs
```

## Running the Application

Once you have completed the installation and configuration steps, you can start the Chainlit application:

1. **Start the Chainlit server:**
   ```bash
   chainlit run main_chainlit.py -w
   ```

   - `-w` enables auto-reload on code changes (useful for development)
   - The Whisper model will be loaded at startup (this may take a moment on first run)
   - The application will be accessible via your web browser

2. **Access the application:**
   - The Chainlit UI will automatically open in your default browser
   - Default URL: `http://localhost:8000`
   - You'll see the welcome message from "Ease" and can start chatting immediately

3. **Using the interface:**
   - **Text Chat**: Type your message in the input field and press Enter
   - **Audio Input**: Click the microphone button to record audio. Speak your request, then stop recording (press P or click the button again). Your speech will be transcribed and sent to the agent.

4. **Alternative: Using the HTML interface (ChatWidget)**:
   - To run the standalone HTML interface with Chainlit ChatWidget, use:
     ```bash
     python3 -m http.server 8001
     ```
   - Open your browser and navigate to: `http://localhost:8001`
   - The `index.html` file provides a custom landing page with the Chainlit chat widget embedded

## API Endpoints

The main interface is provided through the Chainlit web UI. If you need to run the FastAPI backend separately (for example, for webhook integrations), you can start it with:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

FastAPI endpoints (when running separately):
- `POST /api/v1/chat/webhook` - Webhook endpoint for external integrations
- `GET /api/v1/health` - Health check endpoint
- `GET /api/v1/agents/agents` - List agents endpoint

FastAPI auto-docs (when running separately):
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

**Note**: The Chainlit application (`main_chainlit.py`) is the primary interface and doesn't expose REST API endpoints directly.

## Repository Architecture

Short description of how the repo is organized and how a request flows through it:

- **`main_chainlit.py` (Chainlit entrypoint)**: Chainlit application entry point that handles chat UI, audio input, and message routing to the agent service.
- **`app/main.py` (FastAPI entrypoint)**: Creates the FastAPI app and mounts the versioned API router (optional, for webhook integrations).
- **`app/api/` (API layer)**: HTTP routes, request handling, and dependency injection. Routes live under `app/api/v1/routes/` and are composed in `app/api/v1/router.py`.
- **`app/services/` (business logic)**: Stateless and stateful services that implement “what the app does” (e.g., `ChatService` orchestrates webhook processing and agent invocation).
- **`app/agents/` (agent orchestration)**: LangGraph graphs, router/supervisor logic, and agent implementations. This layer decides *which* agent to run and *when* to call tools.
- **`app/tools/` (capabilities/tools)**: Callable units used by agents (e.g., booking lookup, FAQ lookup, external integrations). Tools encapsulate side effects and external API calls behind a clean interface.
- **`app/integrations/` (external systems)**: Client wrappers for third-party services and LLM providers.
- **`app/schemas/` (data contracts)**: Pydantic models / schemas for request/response payloads and internal structures.
- **`app/memory/` (conversation state)**: State objects and helpers used to persist/track conversation context across steps.
- **`app/monitoring/` (tracing/observability)**: Instrumentation hooks (e.g., Langfuse handler) for tracing and monitoring agent runs.
- **`app/core/` (configuration & infrastructure)**: Environment/config loading, logging setup (Loguru), lifecycle helpers, and other core utilities.
- **`app/data/` (static datasets)**: JSON datasets used for lookups (e.g., FAQs).
- **`app/tests/` (test suite)**: Unit/integration tests for agents, graphs, API routes, and tools.

**Typical request flow**:

For **text messages**:
Chainlit UI → `main_chainlit.py` → `AgentService` → agent router/supervisor → agent graph → tools/integrations → response back to Chainlit UI.

For **audio messages**:
Chainlit UI → Audio recording → Whisper transcription → `main_chainlit.py` → `AgentService` → agent router/supervisor → agent graph → tools/integrations → response back to Chainlit UI.

## Development

### Running tests (if applicable)

If the repository contains tests, you can typically run them with:

```bash
pytest
```

### Code structure notes

- The application is organized by responsibility (API routes, agents, services, tools).
- Agents orchestrate conversational workflows; services encapsulate business logic; tools are callable capabilities used by agents.

### Logging

Logging is handled via **Loguru**. If you need to adjust log levels, formats, or sinks (console/file), look for the logging setup in the application startup code and configuration under `app/`.

## Audio Input Features

The application supports voice input through OpenAI Whisper for natural, hands-free interaction.

### Audio Processing Workflow

1. **Model Loading**: The Whisper "base" model is loaded once at application startup. This initial load may take a few moments but ensures fast transcription during runtime.

2. **Audio Recording**: 
   - Users click the microphone button in the Chainlit UI to start recording
   - Audio chunks are captured in real-time and buffered in memory
   - A "Recording..." indicator is displayed during capture

3. **Audio Processing**:
   - Audio data is converted from 24kHz to 16kHz sample rate using librosa (required by Whisper)
   - The audio buffer is normalized and converted to the format expected by Whisper

4. **Transcription**:
   - Whisper transcribes the audio to text
   - The transcribed text is displayed as a user message
   - If no clear speech is detected, a fallback message is shown

5. **Agent Processing**:
   - The transcribed text is sent to the agent service (same flow as text messages)
   - The agent processes the request and generates a response
   - The response is displayed in the chat interface

### User Experience Features

- **Thinking Indicator**: For text messages, a "Thinking..." indicator appears after a short delay (0.8 seconds) if the agent response takes longer, providing visual feedback that the system is processing the request.

- **Audio Feedback**: Clear visual indicators show when recording is active, and the recording message is automatically removed once transcription completes.

- **Error Handling**: If audio processing fails, an error message is displayed to the user, and the conversation can continue normally.

## Architecture Overview

### LangGraph workflow

The chatbot uses a **LangGraph**-based workflow to manage multi-step conversations. The graph coordinates how user messages are processed, when tools are invoked, and how results are fed back into the conversation.

### Agent routing system

Incoming user requests are routed to the most appropriate agent based on intent (for example: hotel search vs booking lookup). A supervisor-style agent/router selects the right path and delegates to specialized agent implementations.

### State management

Conversation state (user message, extracted entities, tool outputs, and intermediate decisions) is carried through the workflow so each step has the context it needs to respond consistently and complete multi-turn tasks.

### Tool integration

Agents call tools for concrete actions (e.g., retrieving booking details, answering FAQs). Tools encapsulate external/API calls and business logic so agents can focus on orchestration and user interaction.