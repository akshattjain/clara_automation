# Extraction Rules & Schema

## Overview

This document defines **exactly what to extract** from demo and onboarding call transcripts to generate the Account Memo JSON.

**Core Principle**: Extract only what is **explicitly stated** in the transcript. If something is not mentioned, it goes to `questions_or_unknowns`.

---

## Account Memo JSON Schema

### Structure
```json
{
  "account_id": "string (generated: account_YYYYMMDD_HASH)",
  "version": "string (v1 or v2)",
  "source_call_type": "string (demo or onboarding)",
  "created_date": "ISO 8601 timestamp",
  
  "company_info": {
    "company_name": "string",
    "industry": "string (fire_protection, sprinkler, electrical, hvac, etc.)",
    "location": {
      "address": "string (full address if mentioned)",
      "city": "string",
      "state": "string",
      "timezone": "string (e.g., EST, CST, PST)"
    },
    "contact_person": "string (if mentioned)",
    "phone": "string (if mentioned)"
  },

  "services": {
    "services_supported": ["list of services offered"],
    "service_descriptions": "detailed descriptions if provided"
  },

  "emergency": {
    "emergency_definition": [
      "list of what constitutes an emergency",
      "examples: 'fire alarm triggered', 'sprinkler leak', 'system down'"
    ],
    "non_emergency_definition": [
      "list of non-emergency cases",
      "examples: 'routine inspection', 'service quote', 'general inquiry'"
    ]
  },

  "business_hours": {
    "standard_hours": {
      "monday_to_friday": {
        "start": "HH:MM (24-hour format)",
        "end": "HH:MM (24-hour format)",
        "timezone": "string"
      },
      "saturday": {
        "start": "HH:MM or null",
        "end": "HH:MM or null",
        "timezone": "string"
      },
      "sunday": {
        "start": "HH:MM or null",
        "end": "HH:MM or null",
        "timezone": "string"
      }
    },
    "holiday_handling": "string (closed, limited, normal, or null if not mentioned)"
  },

  "routing": {
    "emergency_routing": {
      "rules": [
        {
          "condition": "when emergency is detected",
          "action": "transfer to",
          "target": "string (phone number, department, or dispatcher)",
          "timeout": "seconds (or null if not specified)",
          "priority": "1 (highest)",
          "fallback": "what to do if this fails"
        }
      ],
      "confirmation_needed": "boolean (should call ask for confirmation before routing?)"
    },

    "non_emergency_routing": {
      "rules": [
        {
          "condition": "description of when this rule applies",
          "action": "collect_info OR transfer_to OR create_callback",
          "target": "details",
          "timeout": "seconds or null",
          "priority": "number",
          "fallback": "what to do if this fails"
        }
      ]
    },

    "after_hours_routing": {
      "behavior": "transfer_to_emergency OR collect_details OR voicemail",
      "emergency_only": "boolean (only transfer emergencies after hours?)",
      "target": "string (after-hours dispatcher or emergency line)",
      "callback_promised": "boolean (promise to call back during business hours?)"
    }
  },

  "transfer": {
    "transfer_protocol": {
      "greeting_before_transfer": "what Clara says before transferring",
      "timeout_seconds": "how long to wait for answer (or null)",
      "retry_count": "number of retry attempts (or null)",
      "hold_message": "what to play while waiting (or null)"
    },
    "transfer_failure_protocol": {
      "what_to_do": "hang_up OR collect_voicemail OR offer_callback",
      "what_to_say": "exact message to give caller",
      "fallback_contact": "who to notify (dispatch, manager, etc.)"
    }
  },

  "integrations": {
    "servicetrade": {
      "integrated": "boolean",
      "constraints": ["list of special rules, e.g., 'never create sprinkler jobs'"]
    },
    "servicetitan": {
      "integrated": "boolean",
      "constraints": []
    },
    "other_systems": []
  },

  "call_flows": {
    "business_hours_flow_summary": "brief narrative of what happens during business hours",
    "after_hours_flow_summary": "brief narrative of what happens after hours"
  },

  "questions_or_unknowns": [
    "list of missing details that need clarification in onboarding",
    "example: 'Business hours on Saturday not mentioned'",
    "example: 'Unclear if emergency includes equipment failures'"
  ],

  "notes": "any additional context or special cases"
}
```

---

## Extraction Rules (Field by Field)

### `account_id`
**Rule**: Generate as `account_YYYYMMDD_<4-char-hash>`
- YYYYMMDD = date you process it
- Hash = first 4 chars of company name hash
- Example: `account_20250304_abcd` for "ABC Fire Protection" on March 4, 2025

### `company_name`
**Rule**: Exact name stated in the call
- If not explicitly stated, try to infer from context or leave as "Unknown"
- If multiple names mentioned, use the legal/official one

### `industry`
**Rule**: Categorize based on services mentioned
- `fire_protection` if they mention fire systems, alarms
- `sprinkler` if sprinkler systems
- `electrical` if electrical service
- `hvac` if heating/cooling
- `facility_maintenance` if general maintenance
- If unclear, list what you find: "mixed_services"

### `location`
**Rule**: Extract address components if stated
- If full address mentioned, include all parts
- If partial (city/state only), capture what's available
- **Timezone**: Critical! Extract or infer from address
  - If stated explicitly, use it
  - If implied (e.g., "Chicago" = CST), note it
  - If unknown, leave as `null` and flag in `questions_or_unknowns`

### `services_supported`
**Rule**: List every service explicitly mentioned
- "We handle sprinkler repairs, system testing, and annual inspections"
  - Extract: `["sprinkler repairs", "system testing", "annual inspections"]`
- Only include what they actively offer, not what they mention as competitors

### `emergency_definition`
**Rule**: What does the company consider an emergency?
- Listen for phrases like "We treat ... as an emergency"
- "Sprinkler leak at 2 AM" → emergency
- "Routine inspection request" → not emergency
- Create a list of triggers, not just one definition

### `business_hours`
**Rule**: Exact times mentioned
- "We're open 8 AM to 5 PM, Monday through Friday"
  - Extract: `monday_to_friday: {start: "08:00", end: "17:00"}`
- If not mentioned: `null` and flag in `questions_or_unknowns`
- Saturday/Sunday: Only if explicitly stated
- **Do NOT assume** Monday-Friday 9-5. If not stated, leave as `null`

### `emergency_routing` / `non_emergency_routing`
**Rule**: Who do they transfer calls to?
- Listen for: "We transfer to our dispatch team"
- Extract the order: primary → secondary → fallback
- If a timeout is mentioned ("Wait 30 seconds"), capture it
- If confirmation is needed ("Ask the customer if this is an emergency"), note it

Example from transcript:
```
"If it's an emergency, we immediately transfer to 555-0100. 
If that doesn't work after 20 seconds, we tell the customer 
we're escalating to the manager on call."
```

Extract as:
```json
"emergency_routing": {
  "rules": [
    {
      "condition": "emergency detected",
      "action": "transfer_to",
      "target": "555-0100",
      "timeout": 20,
      "priority": 1,
      "fallback": "notify manager on call"
    }
  ]
}
```

### `after_hours_routing`
**Rule**: What happens after 5 PM?
- "After 5 PM, we have an emergency dispatch line at 555-0200"
  - Extract: `target: "555-0200", emergency_only: true`
- "We always take non-emergency calls after hours and call back tomorrow"
  - Extract: `behavior: "collect_details", callback_promised: true`
- If no after-hours handling mentioned: flag in `questions_or_unknowns`

### `transfer_protocol` and `transfer_failure_protocol`
**Rule**: What does Clara say and do?

**If stated**: "We tell them 'Hold on, connecting you to dispatch'"
- Extract: `greeting_before_transfer: "Hold on, connecting you to dispatch"`

**If not stated**: Use a sensible default and flag it was not explicitly confirmed
- Example: `greeting_before_transfer: null` + add to `questions_or_unknowns`

**Failure protocol**: "If we can't reach them, we apologize and take their number"
- Extract: `what_to_do: "collect_voicemail", what_to_say: "I apologize, I'm unable to reach the dispatch team right now. Let me take your information..."`

### `integrations` (ServiceTrade, ServiceTitan, etc.)
**Rule**: Only extract if mentioned
- "We use ServiceTrade" → `integrated: true`
- "Never create a job in ServiceTrade for sprinkler calls" → add to `constraints`
- If not mentioned, set `integrated: false` or leave entire section as `null`

### `questions_or_unknowns`
**Rule**: This is the "safety catch" for missing data
- If business hours not mentioned: `"Business hours not specified in demo call"`
- If routing after hours unclear: `"After-hours routing procedure not discussed"`
- If a detail contradicts: `"Demo call says Mon-Fri only, but onboarding mentions weekend availability"`

**This field is critical** — Clara reviewers will see how honest you are about unknowns.

---

## Demo vs. Onboarding: What Changes?

### Demo Call (v1)
- Exploratory, may be vague
- Extract what's said, note gaps
- Assumption: Incomplete specification

### Onboarding Call (v2)
- Operational precision
- Update the v1 memo with confirmed details
- Create a changelog showing what changed
- **Never delete v1 data**; preserve it and show the diff

---

## Example Extraction

### Sample Transcript
```
Prospect: "Hi, we're ABC Fire Protection. We do alarm systems and 
sprinkler testing. We're based in Dallas, Texas."

Clara: "What are your business hours?"

Prospect: "We're open 8 AM to 5 PM, Monday through Friday. 
If someone calls after hours with a fire alarm emergency, 
we have 24/7 dispatch at 555-0100."

Clara: "How do you handle non-emergencies after hours?"

Prospect: "We don't. After-hours calls have to be emergencies. 
Non-emergencies, we ask them to call back during business hours."

Clara: "Got it. What's your address?"

Prospect: "123 Commerce Drive, Dallas, TX 75201."
```

### Extracted JSON
```json
{
  "account_id": "account_20250304_abcd",
  "version": "v1",
  "source_call_type": "demo",
  "created_date": "2025-03-04T10:30:00Z",
  
  "company_info": {
    "company_name": "ABC Fire Protection",
    "industry": "fire_protection",
    "location": {
      "address": "123 Commerce Drive, Dallas, TX 75201",
      "city": "Dallas",
      "state": "TX",
      "timezone": "CST"
    }
  },

  "services": {
    "services_supported": ["alarm systems", "sprinkler testing"]
  },

  "emergency": {
    "emergency_definition": ["fire alarm triggered"],
    "non_emergency_definition": ["routine testing", "service quotes"]
  },

  "business_hours": {
    "standard_hours": {
      "monday_to_friday": {
        "start": "08:00",
        "end": "17:00",
        "timezone": "CST"
      },
      "saturday": null,
      "sunday": null
    }
  },

  "routing": {
    "emergency_routing": {
      "rules": [
        {
          "condition": "emergency after hours",
          "action": "transfer_to",
          "target": "555-0100",
          "timeout": null,
          "priority": 1
        }
      ]
    },
    "after_hours_routing": {
      "behavior": "transfer_to_emergency",
      "emergency_only": true,
      "target": "555-0100"
    }
  },

  "questions_or_unknowns": [
    "Business hours on Saturday and Sunday not specified",
    "Transfer timeout duration not mentioned",
    "What to do if emergency dispatch doesn't answer not specified",
    "How to handle non-emergency after-hours calls not detailed"
  ]
}
```

---

## Validation Checklist

Before marking an extraction complete, verify:

- [ ] No fields were hallucinated (only what's in the transcript)
- [ ] All unknowns are flagged in `questions_or_unknowns`
- [ ] Phone numbers and addresses are exactly as stated
- [ ] Timezone is either explicit or logically inferred
- [ ] All services mentioned are listed
- [ ] Routing rules are complete (primary, secondary, fallback)
- [ ] v1 field is set correctly (first time = v1)
- [ ] JSON is valid (test with `jsonschema`)

---

## Next Steps

Once you understand these rules:
1. Get the transcript text from your Fireflies/Google Drive links
2. Manually extract the first demo call following these rules
3. Verify against this schema
4. Then we'll build the automated extraction script

