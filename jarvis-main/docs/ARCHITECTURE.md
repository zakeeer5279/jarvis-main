# Jarvis architecture and development plan

## Current implementation

The current runtime is a single-file Windows desktop assistant:

- `jarvis.py`: startup, voice input/output, command routing, and feature functions.
- `requirements.txt`: third-party runtime dependencies.
- `.env.example`: names of optional environment settings (no secrets).
- `tests/`: offline smoke tests.
- `Music/`, `Screenshots/`, and `data/`: runtime-generated local data; do not commit personal contents.

## Target module layout

When the command surface grows, migrate incrementally toward:

```text
jarvis-main/
├── jarvis.py                 # Thin application entry point
├── jarvis_app/
│   ├── __init__.py
│   ├── config.py             # Environment and validated settings
│   ├── assistant.py          # Application lifecycle
│   ├── command_router.py     # Intent/command dispatch
│   ├── audio/
│   │   ├── input.py
│   │   └── output.py
│   ├── skills/
│   │   ├── music.py
│   │   ├── reminders.py
│   │   ├── system.py
│   │   ├── weather.py
│   │   └── web_search.py
│   └── providers/
│       ├── base.py           # Provider interface
│       ├── ollama.py         # Optional local LLM adapter
│       └── cloud.py          # Optional hosted model adapter
├── tests/
├── docs/
└── data/                     # Local-only state
```

This is a target, not a claim that the current single-file application has already been migrated.

## Design rules

1. Keep the assistant usable when optional AI providers are unavailable.
2. Route commands through a small, testable interface; skills should not depend on microphone or UI state.
3. Keep provider-specific code behind interfaces so Ollama or another provider can be swapped without rewriting skills.
4. Read credentials from environment variables; never hard-code keys or commit `.env`.
5. Set timeouts for network calls and handle service failures without terminating the main loop.
6. Require explicit confirmation for destructive system actions.
7. Keep user data local by default and make external transmission clear.
8. Add unit tests for command routing and each skill; reserve hardware/API tests for opt-in integration runs.

## Safe migration sequence

1. Extract configuration and path handling.
2. Extract audio input/output behind interfaces.
3. Move one skill at a time and keep command behavior covered by tests.
4. Introduce provider interfaces only when an AI feature is actually added.
5. Add integration tests and packaging after module boundaries stabilize.
