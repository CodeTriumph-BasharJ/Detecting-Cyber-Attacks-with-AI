
# Sprint 1

### May 11th - 17th
First week of SENG499 labs, primary goals rotated around team and sub-team/group formation. The group consists of 18 students, and sub-teams were selected primarily based on individual preferences. 

**Frontend and Security**
- The discussion for this weeks centered around establishing how should the project be approached and possible solutions be explored. No definitive stack decisions made yet.
- Nolan proposed Figma as the platform for initial frontend design, tool selection in progress.
- Active discussion on which UI-design tools to use for evaluation. 
- The implementation stack has not been solidified yet, there is open discussion with the entire team on using an all-Python interface with a React-based frontend.

**AI Orchestration**
- A general research-and-ideas review scheduled by Mac for the team to agree on the next steps.
- Jacob started work on the Bias Proxy list.
- Discussions on the necessary actions for Sprint 1. Sprint 1 is treated primarily as consisting of architecture and design work. Looking to use course case study as a starting point.

**Data and Simulation**
- Worked on interpreting Sprint 1 requirements and understanding the responsibilities for the data and simulation team. 
- Need to produce an ACIRO log generator that can generate at least 2000 schema-conforming events, all four attacks, and supporting documentation is required.
- Looking into proposals for implementation. Looked into on-demand generation, persistent storage, per-attack insertion logic, stable user attributes, and coordination that will be required with the AI team on deciding the data interface.
- There are still questions related to the attack identifiers, the need for preservation of old runs, should the data be stored locally or hosted. 
- Looking into how to generate realistic benign traffic and and also what will be required of the team in the documentation by the end of Sprint 1.

**DevOps**
- Otto proposed to use ZenHub for planning and CI/CD, the team is actively looking into possible alternatives.
- Looked into Jira, it has free-tier limits, might not suffice considering the size of the team.
- Shay distributed a common planning template to every sub-team, teams need to expose expected interfaces and report blockers.
- Initial Sub-team allocations, active process-role discussions, first  online meetings scheduled.

### May 18th - 34th
**Frontend and Security**
- For Sprint 1, frontend's scope will work on the wireframes for the Threat Map, Reasoning Dashboard, and Admin Panel, thinking ahead and making annotations for the future WCAG 2.1 (drafting concerns).
- The team initially assumed that the implementation will involve start-up-only corpus loading. Clear up with the TA reopened the discussion regarding log upload.
- The group has added initial contracts and documentation.

**AI Orchestration**
- Josh shared the first AI architecture draft based on CyberRAG.
- The team is working on getting the prompt-template library, hardware/deployment specification, and a data-flow sequence diagram.
- Jacob completed the UC2 and UC3 PlantUML sequence diagrams. 
- David converted UC1 for improved consistency.
- First technical proposal committed to the repository.

**Data and Simulation**
- Bashar looked into using Supabase/Postgres. We decided to use it for Sprint 1 as it provides free capacity, shared cross-platform access, ad sufficient project scale. 
- DuckDB/SQLite still remains as a possible alternative.
- The group divided the work across log-store rationale, schema definition, four attack signatures, corpus provenance, the Chaos Engine, a labelled synthetic corpus, and SRS contributions.
- Much of the work on the engine is currently being done on a Google Colab file.
- Talked to the TA to get some clarification on benign traffic, it was decided that it should be kept below IoC thresholds where practical, avoid relabelling existing events as attacks, handle failed-login sessions correctly, and include benign external IPs.
- Applied clarifications to event, sessions, and external-IP generation.

**DevOps**
- There is some ambiguity between "single deployable unit" and literally having one container, need to config with the TA the intended interpretation.
- Approved for the creation of a repository Git workflow.
- Implemented a merge-request template and added Git workflow documentation.
- Added information related to VM setup and Git workflow.

### May 25th - 31st
The team had rehearsals and delivered the Sprint 1 presentation and SRS.  

**Frontend and Security**
- We had to restore file loading to the Figma design after confirming the upload requirement.
- Dylan worked on getting the frontend prototype ready for presentation use even though it was not used in the end.
- Added the three core screens, layout/theme components, API types, mock data, and WCAG documentation to support the end of sprint frontend prototype.

**AI Orchestration**
- The team need to see what SRS documentation was missing/required, assigned the work between group members.
- David worked on adding Section 6 material.
- Jacob completed the constraints and assumptions content, the section is reported as complete.
- Discussions regarding what will be handed of at the end of Sprint 1, we need high reliability/performance and JSON log-object input. Reviewed the SRS in regards to those needs.
- Added AI teams technical proposal.

**Data and Simulation**
- Added adjustable benign and attack counts to the Chaos Engine. 
- Corrected IDs, added randomized attack insertion, varied outcomes, and added documentations related to the limitations of the current system.
- Work is being done an alternative version of a Chaos Engine (Chaos V2), V1 will be used as the deliverable for Sprint 1, V2 integration deferred to Sprint 2, the next team will decide which one to use.
- Completed the YAML schema and a JSONL generator containing isolated and labelled samples for all four attacks plus a benign class.
- Chaos Engine, visualization, labelled corpus generator, and log-schema specification committed to the repository.

**DevOps**
- DevOps focused on completing the remaining SRS work.
- Completed work on security, scaling, JMeter performance testing, monitoring/logging, unit testing, and for now, the broad validation strategy.
- Summarized the completed or active Docker, Git workflow, MR template, VM, testing, monitoring, security, and scaling documentation. 
- Preparations for Sprint 2 handoff.
- All required work for Sprint 1 committed to the repository.

# Sprint 2

### June 1st - 7th
**Frontend and Security**
- For Sprint 2, the teams goal is to have a deployed, fully running frontend.
- Shay took responsibility for cleaning dependencies and turning the frontend into a proper development environment.
- Updated the pnpm setup, ignore rules, README material, integration guide, and frontend.

**AI Orchestration**
- Bashar added sample code that runs the LLM against JSON rows and returned output. 
- We confirmed that that the persisted model to include the RAG index, the example supposed batches of JSON rows.
- LLM service, Docker support, playbook, RAG example, persisted index, and the first version of a brute-force detector were added.

**Data and Simulation**
- Looked into what is needed for this sprint. Need to have retrieval quality tests, RAG ingestion and retrieval.
- Grygorii pushed Chaos Engine V2, will require updates to the documentation and the SRS.
- Grygorii included documentation for CLI commands. Review and familiarisation are needed.

**DevOps**
- We planned out the actions for Sprint 2. Work needs to be done on the bias harness, API/OpenAPI documentation, Chaos containerization, CI (lint, test, built, report) pipeline.
- Integration tests were blocked until we get live/existing endpoints.
- Grygorii working on CI/CD.
- In talks with data team about backend containerization. Deciding on whether to use separate containers for different elements of backend, maybe docker in docker.
- Most of the changes/work will come in later during the sprint, there is a lot of planning/schema work is still needed from the other teams.

### June 8th - 14th
**Frontend and Security**
- Shay worked on README clean up.
- We completed a UI review, identified the necessary issue and bug fixes.
- In talks with the AI team, we have established that uploads and generated logs should reach AI through a consistent path.
- Frontend, data, and AI teams working on deciding whether superbase be used, or should we stick with using local csv (maybe use it as a fallback).

**AI Orchestration**
- Data exfiltration detector implemented, remaining attacks are delegated to Sprint 3
- Victor worked on the 10 bias-filter tests, reporting of removed fields.
- Reasoning trace was reduced to only the required fields.
- Commits made concerning the bias filter/test suite, data-exfiltration detector, timestamps, and narrowed trace fields.

**Data and Simulation**
- There were issues with the Supabase connection, local DNS issue resolved, and we now use a transaction pooler as the selected method for connection. 
- The choice was made to use Supabase as a primary source, a try/catch local fallback will be in place in cases when the hosted query failed or returned no data.
- Chaos Engine V2 will need work on resolving false positives, but otherwise it is good and a merged request into main was made. Test-running guidance was added. 

**DevOps**
- Doug investigated JMeter integration with GitLab CI, work planned on a staging-oriented branch.
- Grygorii is working on the CI pipeline, also in contact with data team regarding the new Chaos Engine.
- More finalized integration will be done when stable endpoints are established and decisions regarding the use of Supabase are made.
- Updates to backend mocking, AI dependencies, and CORS configuration made.

### June 15th - 21st
**Frontend and Security**
- Frontend fixes were merged into the teams branch
	- Fixes added for Admin/Reasoning, upload UI, and general frontend improvements.
- Looked into AI team's proposed detector attack processing format, and made the decision to stick with it.

**AI Orchestration**
- A decision was made that the output should be a JSON string rather than a generated file so that we can reduce unnecessary dependencies.
- Jacob pushed JSON-string output for data-exfiltration detection. Relayed this decision to frontend.
- Refinements made to query routing, embeddings, LLM efficiency, JSON detector output, and call sequencing.

**Data and Simulation**
- Jim looked more into the possibility of a false positives. Benign traffic could accidentally satisfy an attack threshold, need for a fix to the Chaos Engine noted.
- Merged Chaos Engine V2 into main. 

**DevOps**
- After talking with the other groups, for the CI pipeline, the decision was made to settle with two deployable containers, one for frontend and one for backend. 
- Unit-test and JMeter integration-test locations were selected.
- Ports will remain configurable.
- VM deployment was deferred as it is outside of Sprint 2 scope.
- Committed the CI pipeline that uses two containers, Nginx, health checks, and JMeter plans implemented for this week.

### June 22nd - 28th
**Frontend and Security**
- Removed mock data from the main path, and added an integration plan.
- Opened a merge requires for frontend integration, required review.
- Documentation done for frontend/backend query, response, bias-list and upload flows.

**AI Orchestration**
- AI backend code added into main, but testing is still required.
- Updated brute force detection to better match the attack format. A sequence of failed-attempt followed by a successful login now required. However some testing uncertainty is still present.
- Runner relocated
- LLM descriptions and RAG tests added
- Bias tests required repairs, relevant fixes made and committed.

**Data and Simulation**
- While Chaos API contract is still to be finalized, the team focused on completing retrieval tests and SRS updates.
- Updated corpus generator/output and backend documentation path were updated.

**DevOps**
- Constand upkeep and updates to the CI pipeline to keep it relevant with quickly evolving codebase. 
- Gitlab runner currently setup on Grygorii's and Dylan's local setups. 
- Traced a failing job to an AI classification assertion rather than the pipeline configuration. 
- Currently consistently adding stabilization fixes, as new pushes require constant updates of the CI pipeline. 
	- Container dependencies, builds, RAG caching, frontend builds, JMeter and security scanning are elements that receiving fixes right now.

### June 29th - July 5th
Sprint 2 code and documentation complete to meet the deadline. Sprint 2 presentation pushed to a later data, but some preliminary practice runs and prep work for the presentation are in the works. 

**Frontend and Security**
- API contracts were generated from FastAPI while the team required the finalized AI response structure.
- Frontend unit-test branch merged.
- Commit made in regard to Query-panel/API integration, the query adapter, incident store, Vitest setup, and login/routing/Threat Map tests 

**AI Orchestration**
- Detector changes were confirmed in the SRS, bias filter work for the sprint is complete.
- RAG ingestion/storage tests completing and documentation filed.
- Commits for early Sprint 3 detector/RAG changes made in preparation for the next team. This also involves RAG tests and documentation

**Data and Simulation**
- Dylan completed retrieval related tests, but the merge is still pending.
- Updated SRS for the new Chaos Engine.
- Merged RAG tests and documentation, otherwise no new simulator implementation is currently required. 

**DevOps**
- All tests passed in the CI pipeline, manually run tests also passed. 
- We made LLM/RAG tests manual to avoid token and database costs on every change.
- Docker in Docker issues resolved and CI documentation updated.

# Sprint 3
Sprint 2 presentation delivered, transition to sprint 3 sub teams completed.

### July 6th - 12th
**Frontend and Security**
- Shay left record containing the necessary next steps for frontend and the new team.
- Improved UI/UX as well as completion of missing endpoint work identified as primary tasks for Sprint 3.
- Eni confirmed that frontend owned the backend API endpoints mentioned in the integration plan.
- Team worked on setting up work environments and making sure they were able to bring up the applications on their devices.

**AI Orchestration**
- The teams identified Sprint 3 goals covering incident structures, bias proxies, performance/documentation, bias tests, addition of missing detectors, and Tier 3.
- Demonstrations of CUDA-accelerated embeddings was done.
- Optimizations to runtime necessary.
- Sprint 3 requires evidence such as detector metrics and hallucination observations. In discussions with the TA regarding what will be considered acceptable evidence.
- RAG citation handling and LLM/detector fixes committed. 

**Data and Simulation**
- Requirement for 10000 freshly seeded records containing all four attacks and a bias trap triggered without prestaging identified as the primary goal for Sprint 3.
- Generation of the targeted volume worked, random-by-default seeds, false-positive marking/sequence, debugging, and backend integration remained.
- Committed work related to the false-positive marker and a 10000 row sample run.

**DevOps**
- Major branch clean-up from Sprint 1 and 2.
- There is a need for dependable tests and sub-five-minute latency.
- Grygorii setup a more stable gitlab runner on a mini pc, with persistent uptime to eliminate the need to local runners.
- There are still questions related to the executable requirement and the latency test method.

### July 13th - 19th
**Frontend and Security**
- Eni and Nicole working on the Frontend Checklist. API Endpoints: working on the logs and incidents endpoints.
- Jacob working on the WCAG Checklist and query optimization.
- Dylan focused on examining the test suite and implementing queryAdapter tests. Also checking in with other teams to discuss backend integration and DevOps

**AI Orchestration**
- discussed development structure like laying out the dev process for the AI team and clarified existing practices like pulling from supabase everytime for testing instead of generating a local file since it is fast enough anyway
- for implementation of attack detectors, we clarified which parts we are responsible for and which is on the front-end team i.e. any updates to displaying new attacks will be their job
- discussed the possibility of having an incident object to keep track of attack incidents -> keep the current LLM structure but let shay cook
- brought up the possibility of using dataframes for attack detection for a slight speedup
- clarified tier 3 causal correlation requirement with TA and discussed it in detail with group (see message tagged)
- in terms of work, members just need time to work but the cooking should be done by the end of the week
- work on debugging LLM interaction with the system
- caught up with Shay's work on the endpoint for structuring incidents
- lateral movement and privilege escalation detectors are done but the latter will have to be updated since clarifying with the TA about taking prior sudo history into account
- unit tests for new detectors are in progress
- LLM can detect and reason about tier 3 queries / chained attacks sometimes -- will need work to be more consistent
- test for tier 3 attacks need to be planned out
- discussed other requirements and responsibilities
    - detector evaluation metrics
    - hallucination observations are done and will just have to be integrated into the SRS
    - adversarial test cases not for us
- should push what we currently have today so others can work with it
- hope to have everything done by end of the week

**Data and Simulation**
- Talked on discord about project deliverables, updates to scope with feature to be added of importing external logs and reformatting them. Bug that was found previously is a non issue. Work was done on the creation of the false positive deliverable 3.2 feature

**DevOps**
- Fixing CI pipeline 
- Runner explanation
- CD request
- I'll talk with Greg tomorrow regarding CD

### July 20th - 26th
New verification document introduced detailed final evidence expectations. Checklists created to meet those requirements.

**Frontend and Security**

**AI Orchestration**

**Data and Simulation**

**DevOps**

