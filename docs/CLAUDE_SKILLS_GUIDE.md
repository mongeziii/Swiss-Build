# Claude Skills

`skills/` contains five real Skill folders, each with a `SKILL.md` (YAML `name` and `description`, then instructions):
management-report-generator, business-letter-writer, supplier-performance-review, meeting-brief-generator, document-analysis.

## Two different uses
1. **Native Skills (in Claude).** Package a folder as a zip and upload it in Claude's Skills settings (availability depends on plan), then Claude loads it when a request matches the description. Check Anthropic's current Skills documentation for exact steps.
2. **In this app.** `ai_service.load_skill_prompt` reads the `SKILL.md` text and adds it to the system prompt. This reuses the same instructions but is **not** the native Skills runtime, and the app says so.

Keep descriptions specific: Claude decides when to use a Skill from the description alone.
