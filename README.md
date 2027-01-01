# Datacade · Sales research and outreach

The research service turned a target market into a list of prospective customers and used company research to draft outreach.

## Follow a prospect

- The [lead search graph](src/api/v2/agents/lead_search/graph.py) enriches candidate organizations.
- The [company research graph](src/api/v2/agents/company_research/graph.py) generates research questions, collects answers and cleans up sources.
- The [email writer](src/api/v2/agents/write_email/write_email.py) drafts outreach. The [reply classifier](src/api/v2/email_response_classification.py) handles responses.

## Related code

[Campaign orchestration](https://github.com/datacade-ai/sales-bot-backend-archive) · [Campaign editor](https://github.com/datacade-ai/sales-bot-frontend-archive)

## About this archive

This is a source archive of a retired Datacade service. It contains selected application code for review. Configuration, supporting files and integrations have been omitted or redacted, so the archive cannot run on its own.

The export preserves the dates and merge structure of the original main branch. It uses contributor aliases and replaces commit messages with file summaries. Some commits have empty diffs because the files they changed were excluded. Commit IDs have changed.
