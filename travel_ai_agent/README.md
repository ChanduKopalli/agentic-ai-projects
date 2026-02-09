# AI Travel Planner

A **multi-agent AI Travel Recommendation system** that collects your preferences via follow-up questions, uses live web search (Tavily) for destinations and weather, and produces personalized travel recommendations.

## Project overview

- **Goal**: Plan trips by answering a few questions; get 3–5 destination recommendations with reasoning, budget ranges, and best travel windows.
- **Agents**: Four specialized agents (Preference, Research, Weather, Recommendation) plus an orchestrator.
- **Tech**: Python 3.10+, OpenAI API, Tavily Search, LangChain, FastAPI, and a simple HTML + Tailwind UI.

## Architecture

```
User → [UI] → FastAPI → Orchestrator
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   Preference Agent   (when ready)     Session Memory
   (follow-up Qs)          │                │
         │                 ▼                 │
         │           Research Agent ←────────┘
         │           (Tavily search)
         │                 │
         │                 ▼
         │           Weather Agent
         │           (Tavily search)
         │                 │
         │                 ▼
         └────────► Recommendation Agent
                   (3–5 destinations + reasoning)
                           │
                           ▼
                    Response → UI
```

### Agents

1. **User Preference Agent**  
   Asks follow-up questions for: budget (min/max), number of people, travel dates, preferred climate, domestic vs international, travel style (luxury / budget / adventure / relaxed). Stores answers in session memory and only asks for **missing** information.

2. **Research Agent**  
   Uses **Tavily Search** to find popular destinations matching preferences, seasonal travel insights, and travel advisories. Returns structured destination data.

3. **Weather Agent**  
   Uses **Tavily Search** for current weather and seasonal trends per destination. Filters out destinations with unsuitable conditions.

4. **Recommendation Agent**  
   Combines preferences, research, and weather to produce 3–5 recommendations with reasoning, estimated budget range, and best travel window.

Session **memory** persists for the duration of the session so agents can read/write preferences and intermediate results.

## How to install

1. **Clone or copy** the project and go into the folder:
   ```bash
   cd travel_ai_agent
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set API keys** (required):
   - Copy `.env.example` to `.env`
   - Add your keys:
   ```env
   OPENAI_API_KEY=your_openai_key
   TAVILY_API_KEY=your_tavily_key
   ```
   Get keys from [OpenAI](https://platform.openai.com/api-keys) and [Tavily](https://tavily.com/).

## How to run

From the project root (`travel_ai_agent/`):

```bash
python -m app.main
```

Or use the helper script (creates venv and installs deps if needed):

```bash
chmod +x run.sh
./run.sh
```

Then open **http://localhost:8000** in your browser. Use the chat input to describe your trip; the agent will ask follow-up questions until it has enough information, then run research and weather and return recommendations.

## Example conversation

1. **User:** “I want a relaxed beach trip in March for 2 people.”
2. **Agent:** “Great! What’s your budget range in USD, and do you prefer domestic or international?”
3. **User:** “Around $3000–5000, international.”
4. **Agent:** “Any preference on climate—e.g. tropical or mild?”
5. **User:** “Tropical.”
6. **Agent:** “I have everything I need. Searching for destinations and weather…”
7. **Agent:** *(Summary + 3–5 destinations with reasoning, budget range, best time to visit, and highlights.)*

## Project structure

```
travel_ai_agent/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── agents/
│   │   ├── preference_agent.py
│   │   ├── research_agent.py
│   │   ├── weather_agent.py
│   │   ├── recommendation_agent.py
│   │   └── orchestrator.py
│   ├── memory/
│   │   └── session_memory.py
│   ├── services/
│   │   ├── openai_client.py
│   │   └── tavily_client.py
│   ├── ui/
│   │   └── ui.py
│   └── schemas/
│       └── models.py
├── requirements.txt
├── .env.example
├── README.md
└── run.sh
```

## API

- **GET /** – Serves the chat UI (HTML + Tailwind).
- **POST /api/chat** – Body: `{ "message": "...", "session_id": "default" }`. Returns `{ "response", "ready", "recommendations", "summary" }`.

## Quality

- Modular agents with clear responsibilities.
- Type hints and docstrings throughout.
- No pseudocode; implementation is runnable with valid API keys.
