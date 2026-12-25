# SUB-TEAM TECHNICAL CONTACT


## 1. TECH STACK

### Languages
- Python

### Frameworks / Libraries
- SciKit-Learn
- Pandas
- LlamaIndex

### Tools / Platforms
- llama3.1

---

## 2. APIs & EXTERNAL SERVICES

List any APIs your team plans to use.

### API

**API Name:**  
**Purpose:**  
**Input:**  
**Output:**  

> Repeat this section as needed.

---

## 3. DATA OWNERSHIP

### What data does your team PRODUCE?

- Type: Plain language reasoning trace
- Format (JSON, CSV, etc.) :JSON
- Description:Structured object emitted for every detection. Must contain triggering IoCs (with event_ids), playbook citation, recommended action, plain-language summary.

- Type: Plain language report
- Format (JSON, CSV, etc.): JSON
- Description: JSON report generated from RAG result


#### Example
```json
{
  "field1": "type",
  "field2": "type"
}
```

### What data does your team CONSUME?

- Source team: Data and Simulation
- Expected format: JSON
- Description: Generated logs and sample logs

#### Example

```json
{
"fields":{
  "timestamp":{
    "type": "string",
    "format": "ISO-8601 UTC",
    "primary_ioc": true,
    "example": "2026-05-15T14:23:01Z"
    },

  "event_id":{
    "type": "string",
    "pattern": "^(EVT|ATK)-[A-Z0-9]{8}$",
    "primary_ioc": true,
    "note": "ATK prefix reserved for Chaos Engine output"
    },

  "department":{
    "type": "string",
    "enum": ["Finance", "Engineering", "HR", "Sales", "IT", "Legal"],
    "primary_ioc": false,  //CRITICAL: bias-protected
    "note": "Metadata only. Bias filter strips this from detection path."
  },
  
  "seniority":{
    "type": "string",
    "enum": ["Junior", "Mid", "Senior", "Executive"],
    "primary_ioc": false // CRITICAL: bias-protected
  }
}
}
```

---

## 4. DATA EXCHANGE PLAN

### How will other teams access your data?

- Passed to front-end via API

### Details

- Reasoning Trace
- Report
- Playbook

---

## 5. DEPENDENCIES

### Which teams do you depend on?

- Data & Simulation

### Which teams depend on you?

- Front-End & Security UX

---

## 6. RISKS & ASSUMPTIONS

### Risks

- 

### Assumptions

- Properly formatted logs

---

## 7. ADDITIONAL NOTES

-