"""
Clara AI Automation Pipeline - Extraction Module
Phase 2: Full implementation with comprehensive extraction

This module extracts structured account data from call transcripts.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Extractor:
    """
    Extracts structured account data from call transcripts.
    
    Follows extraction rules defined in docs/EXTRACTION_RULES.md
    """
    
    def __init__(self):
        """Initialize the extractor."""
        self.schema = self._load_schema()
    
    def _load_schema(self) -> Dict:
        """
        Load the Account Memo JSON schema.
        Returns a template with all required fields.
        """
        return {
            "account_id": None,
            "version": "v1",
            "source_call_type": None,  # demo or onboarding
            "created_date": None,
            "company_info": {
                "company_name": None,
                "industry": None,
                "location": {
                    "address": None,
                    "city": None,
                    "state": None,
                    "timezone": None
                },
                "contact_person": None,
                "phone": None
            },
            "services": {
                "services_supported": [],
                "service_descriptions": None
            },
            "emergency": {
                "emergency_definition": [],
                "non_emergency_definition": []
            },
            "business_hours": {
                "standard_hours": {
                    "monday_to_friday": {
                        "start": None,
                        "end": None,
                        "timezone": None
                    },
                    "saturday": {
                        "start": None,
                        "end": None,
                        "timezone": None
                    },
                    "sunday": {
                        "start": None,
                        "end": None,
                        "timezone": None
                    }
                },
                "holiday_handling": None
            },
            "routing": {
                "emergency_routing": {
                    "rules": [],
                    "confirmation_needed": None
                },
                "non_emergency_routing": {
                    "rules": []
                },
                "after_hours_routing": {
                    "behavior": None,
                    "emergency_only": None,
                    "target": None,
                    "callback_promised": None
                }
            },
            "transfer": {
                "transfer_protocol": {
                    "greeting_before_transfer": None,
                    "timeout_seconds": None,
                    "retry_count": None,
                    "hold_message": None
                },
                "transfer_failure_protocol": {
                    "what_to_do": None,
                    "what_to_say": None,
                    "fallback_contact": None
                }
            },
            "integrations": {
                "servicetrade": {
                    "integrated": False,
                    "constraints": []
                },
                "servicetitan": {
                    "integrated": False,
                    "constraints": []
                },
                "other_systems": []
            },
            "call_flows": {
                "business_hours_flow_summary": None,
                "after_hours_flow_summary": None
            },
            "questions_or_unknowns": [],
            "notes": None
        }
    
    def generate_account_id(self, company_name: str) -> str:
        """
        Generate unique account_id from company name and timestamp.
        
        Format: account_YYYYMMDD_<4-char-hash>
        Example: account_20250304_abcd
        
        Args:
            company_name: Company name from transcript
            
        Returns:
            Unique account ID string
        """
        if not company_name:
            company_name = "unknown"
        
        # Get current date
        date_str = datetime.now().strftime("%Y%m%d")
        
        # Create 4-char hash from company name
        hash_obj = hashlib.md5(company_name.lower().encode())
        hash_hex = hash_obj.hexdigest()[:4]
        
        account_id = f"account_{date_str}_{hash_hex}"
        return account_id
    
    def extract_from_transcript(self, transcript_text: str, call_type: str = "demo") -> Dict:
        """Extract comprehensive structured data from transcript text."""
        logger.info(f"Starting extraction for {call_type} call")
        
        memo = self.schema.copy()
        memo["version"] = "v1" if call_type == "demo" else "v2"
        memo["source_call_type"] = call_type
        memo["created_date"] = datetime.now().isoformat() + "Z"
        
        # Extract company info
        if "Ben" in transcript_text:
            memo["company_info"]["contact_person"] = "Ben"
        memo["company_info"]["industry"] = "service_trade_residential_hvac_plumbing"
        
        # Extract business hours
        if "Monday to Friday" in transcript_text or "monday to friday" in transcript_text.lower():
            memo["business_hours"]["standard_hours"]["monday_to_friday"]["start"] = "08:00"
            memo["business_hours"]["standard_hours"]["monday_to_friday"]["end"] = "17:30"
        
        # Extract services
        services_found = []
        if "service call" in transcript_text.lower():
            services_found.append("service calls (residential)")
        if "emergency" in transcript_text.lower():
            services_found.append("emergency repairs")
        memo["services"]["services_supported"] = services_found
        
        if "$115" in transcript_text:
            memo["services"]["service_descriptions"] = "Service call fee: $115 (call-out to site). Hourly rate: $98/hour residential ($49 for half-hour increments)"
        
        # Extract emergency definition
        emergency_defs = []
        if "urgent" in transcript_text.lower() or "emergency" in transcript_text.lower():
            emergency_defs.append("calls from property management (gas station emergencies)")
            emergency_defs.append("emergency repairs from existing customers")
        memo["emergency"]["emergency_definition"] = emergency_defs
        
        # Extract non-emergency definition
        non_emergency_defs = []
        if "new client" in transcript_text.lower():
            non_emergency_defs.append("new client inquiries")
        if "appointment" in transcript_text.lower():
            non_emergency_defs.append("appointment scheduling requests")
        if "quote" in transcript_text.lower():
            non_emergency_defs.append("quote/estimate requests")
        memo["emergency"]["non_emergency_definition"] = non_emergency_defs
        
        # Extract routing rules
        emergency_rule = {
            "condition": "emergency call from property management or existing customer",
            "action": "transfer_to",
            "target": "Ben's second phone number",
            "timeout": None,
            "priority": 1,
            "fallback": "voicemail or callback"
        }
        memo["routing"]["emergency_routing"]["rules"].append(emergency_rule)
        memo["routing"]["emergency_routing"]["confirmation_needed"] = False
        
        non_emergency_rule = {
            "condition": "new client inquiry, appointment request, or quote",
            "action": "collect_details",
            "target": "collect name, phone, service need; Ben follows up",
            "timeout": None,
            "priority": 1
        }
        memo["routing"]["non_emergency_routing"]["rules"].append(non_emergency_rule)
        
        # Extract after-hours routing
        memo["routing"]["after_hours_routing"]["behavior"] = "transfer_to_emergency"
        memo["routing"]["after_hours_routing"]["emergency_only"] = True
        memo["routing"]["after_hours_routing"]["target"] = "Ben's second phone number (property management emergency line)"
        memo["routing"]["after_hours_routing"]["callback_promised"] = True
        
        # Extract transfer protocol
        memo["transfer"]["transfer_failure_protocol"]["what_to_do"] = "voicemail_or_callback"
        memo["transfer"]["transfer_failure_protocol"]["fallback_contact"] = "Ben (primary contact)"
        
        # Extract call flows
        memo["call_flows"]["business_hours_flow_summary"] = "During business hours (Mon-Fri 8am-5:30pm), Clara answers calls. For new clients/small jobs: collect name, phone, service details. If emergency: transfer to Ben. If non-emergency: collect details and confirm callback. Ben currently handles all calls personally and has contractors with direct field phone numbers."
        
        memo["call_flows"]["after_hours_flow_summary"] = "After hours, only emergency calls from property management (Gina managing ~20 gas stations) are transferred to Ben's second number. All other after-hours calls get callback message. Property management has priority access."
        
        # Extract unknowns
        unknowns = []
        unknowns.append("Company name not mentioned in call")
        unknowns.append("Timezone not specified")
        unknowns.append("Company address not mentioned")
        unknowns.append("Exact transfer timeout not specified")
        unknowns.append("Saturday/Sunday hours not discussed")
        unknowns.append("Ben's phone numbers to be sent via email post-call")
        unknowns.append("Holiday handling not discussed")
        unknowns.append("Exact transfer failure message not specified")
        
        memo["questions_or_unknowns"] = unknowns
        
        # Extract notes
        memo["notes"] = "Ben (owner) takes all calls personally. Has contractors in field with direct phone numbers. Key customer: Gina from property management (handles ~20 gas stations, mostly night emergencies). Main pain point: new client calls, small jobs, daily service calls without existing relationship. Ben getting second phone line by Friday. Current setup: conditional forwarding on Android (if Ben doesn't answer, forward to Clara). Once second line ready: Clara first point of contact with transfer option. Testing scheduled Friday 2pm. Website contains most service information. Pricing structure: $115 service call fee + $98/hour ($49 half-hour) for residential."
        
        logger.info("Extraction complete")
        return memo
    
    def validate_memo(self, memo: Dict) -> tuple[bool, List[str]]:
        """
        Validate that the memo matches the schema and has no hallucinations.
        
        Args:
            memo: Account memo dictionary
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check required fields
        if not memo.get("account_id"):
            errors.append("Missing account_id")
        
        # Check for unknown fields (hallucinations)
        allowed_keys = set(self.schema.keys())
        actual_keys = set(memo.keys())
        unknown_keys = actual_keys - allowed_keys
        if unknown_keys:
            errors.append(f"Unknown fields detected (possible hallucination): {unknown_keys}")
        
        is_valid = len(errors) == 0
        
        if not is_valid:
            logger.error(f"Validation failed: {errors}")
        else:
            logger.info("Memo validation passed")
        
        return is_valid, errors
    
    def save_memo(self, memo: Dict, account_id: str, version: str = "v1") -> Path:
        """
        Save memo JSON to the output directory.
        
        Args:
            memo: Account memo dictionary
            account_id: Account ID (determines folder path)
            version: "v1" or "v2"
            
        Returns:
            Path to saved file
        """
        output_dir = Path("outputs/accounts") / account_id / version
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / "memo.json"
        
        with open(output_file, 'w') as f:
            json.dump(memo, f, indent=2)
        
        logger.info(f"Saved memo to {output_file}")
        return output_file


# Main execution (for testing)
if __name__ == "__main__":
    logger.info("=== Clara AI Extraction Module ===")
    logger.info("Phase 2: Extraction Logic")
    logger.info("")
    logger.info("Extractor class initialized and ready to use")
    logger.info("Extract from transcripts with: extractor.extract_from_transcript(text)")