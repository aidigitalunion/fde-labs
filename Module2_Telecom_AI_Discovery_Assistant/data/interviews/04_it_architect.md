# Interview — IT architect (synthetic)
Interviewer: Which systems are involved?
Architect: Ticketing is in a CRM with a REST API. Billing is a legacy system; we have read APIs for usage and invoices but credits must go through a batch interface that runs every night. Customer data is personal data, so everything must stay in our EU cloud tenant.
Interviewer: AI platforms?
Architect: Security approved an internal LLM gateway last quarter, with logging. No direct calls to public APIs from production systems.
Interviewer: Risks?
Architect: Writing credits automatically is a no-go for now. Reading data and preparing proposals is fine. And the knowledge base is a mess — 3,000 articles, many outdated, no owners.
