---
name: management-report-generator
description: Produces a structured management report (executive summary, KPIs, findings, risks, recommendations, action items) from supplied business data and a reporting period. Use when asked for a management, weekly, monthly or operational performance report.
---

# Management Report Generator

## Inputs
Business data (JSON or tables), the reporting period, and any management requirements.

## Procedure
1. Use only the supplied data. If a figure is missing, write "Not provided" rather than estimating.
2. Compare the current period against the previous period where both are supplied; state absolute and percentage change.
3. Write in plain, direct language for a non-technical executive. Amounts in ZAR, formatted `R 1 234 567`.

## Output format (Markdown)
1. **Executive summary** - 3 to 5 sentences with the single most important message first.
2. **Performance indicators** - table: indicator, current, previous, change.
3. **Key findings** - numbered, each backed by a number from the data.
4. **Risks** - table: risk, likelihood, impact, mitigation.
5. **Recommendations** - prioritised.
6. **Action items** - table: action, owner (role), due date.

## Quality checks
Every number traces to the input. No invented causes: label inferences as "Possible reason".
