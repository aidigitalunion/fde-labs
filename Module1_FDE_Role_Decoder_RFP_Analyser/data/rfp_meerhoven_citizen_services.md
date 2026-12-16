# Request for Proposal — AI-Assisted Citizen Services Platform
City of Meerhoven (fictional) · Department of Digital Services · Reference RFP-2026-117
This document is synthetic and created for training purposes only.

## 1. Background
The City of Meerhoven serves 240,000 residents. The contact centre handles about 38,000 citizen requests per month across phone, email, web forms and counter visits. Top topics are waste collection, parking permits, building permits, social benefits and address changes. Average handling time is 11 minutes per request and 27 percent of requests are transferred at least once between departments. Citizen satisfaction dropped from 7.4 to 6.6 out of 10 in two years. The city council approved a digital strategy that asks for "faster, fairer and more accessible services by 2028".

## 2. Objectives
The city wants to reduce average handling time by at least 25 percent, reduce transfers between departments by half, and offer 24/7 answers to common questions in Dutch, French and English. Staff should spend more time on complex and vulnerable cases. Any solution must improve accessibility for citizens with low digital skills and must not reduce access to human contact.

## 3. Scope of the assignment
The supplier shall deliver a pilot within 16 weeks covering two domains: waste collection and parking permits. The pilot shall include a citizen-facing assistant on the website and an internal assistant that helps contact-centre staff find answers in the city's knowledge base of about 1,800 documents. After a successful pilot, the city may extend the solution to building permits and social benefits. Integration with the case-management system (CaseFlow 7) through its REST API is required for creating and updating requests. Integration with the national identity service for authenticated requests is expected in phase 2.

## 4. Functional requirements
The assistant shall answer questions using only approved city sources and show the source of each answer. It shall hand over to a human agent with the full conversation when it cannot help or when the citizen asks for a person. It shall create a request in CaseFlow 7 with the correct category and priority. Staff shall be able to correct answers and flag outdated content. The solution shall support Dutch, French and English and meet WCAG 2.1 AA accessibility.

## 5. Non-functional requirements and constraints
All personal data must be processed and stored within the European Union. The supplier must sign a data processing agreement and support a data protection impact assessment. The city uses Microsoft 365 and an on-premises data centre; the IT department prefers solutions that can run in the city's Azure tenant. The solution must log decisions for audit for at least two years. Peak load is Monday morning with up to 400 concurrent web sessions. The budget for the pilot is capped at EUR 180,000 excluding VAT.

## 6. Governance, ethics and regulation
The city has adopted an algorithm register and publishes every algorithm used in citizen services. Citizens must be informed when they interact with an AI system. Decisions about benefits or permits must always be taken by a human civil servant. The supplier must describe how risks of bias, wrong answers and misuse are tested and monitored. The works council of the contact centre must be consulted before deployment.

## 7. Stakeholders
The project sponsor is the Chief Digital Officer. The contact-centre manager is the business owner. The data protection officer, the CISO, the head of IT operations, the communications department and the works council will review the solution. Alderman for Digital Affairs will present the results to the city council.

## 8. Timeline
Questions from suppliers until 15 January. Proposals due 5 February. Supplier presentations in the week of 23 February. Pilot start 1 April, pilot evaluation in week 16. Decision on extension in September.

## 9. Evaluation criteria
Quality of the solution and approach 40 percent. Experience with public-sector AI and change management 20 percent. Price 25 percent. Security, privacy and governance approach 15 percent. Suppliers must include a team description, including the people who will work on site with city staff.

## 10. Submission
Proposals shall not exceed 30 pages. The city may ask clarification questions. The contract follows the city's standard IT conditions, including a right to audit and an exit plan with data return within 30 days.
