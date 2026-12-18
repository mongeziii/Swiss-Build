# Claude setup

1. Create an Anthropic Console account and an API key. Put it only in `.env`.
2. Get written approval for sending business data to an external AI provider, then set `AI_EXTERNAL_PROCESSING_APPROVED=true`.
3. Restart the backend. The dashboard badge changes from "Claude not enabled" to "Claude live".
4. Test: AI Assistant page, ask "Which suppliers are high risk?". The reply badge should say "Written by Claude".
5. Check Settings and the AI Assistant status panel for token counts.

If a live call fails (network, key, rate limit), the app shows the offline template and a note, and records the error in `ai_usage`.
The model default in `.env.example` should be verified against Anthropic's current documentation before a real deployment.
