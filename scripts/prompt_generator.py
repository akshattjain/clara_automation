"""
Clara AI Automation Pipeline - Prompt Generator Module
Phase 3: Full implementation

This module generates Retell agent prompts from Account Memo JSON.
"""

import json
import logging
from pathlib import Path
from typing import Dict
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PromptGenerator:
    """
    Generates Retell agent system prompts and configurations.
    
    Output: Retell Agent Spec (JSON)
    Contains:
    - System prompt for the voice agent
    - Business hours flow
    - After-hours flow
    - Transfer and fallback logic
    - Version tracking
    """
    
    def __init__(self):
        """Initialize the prompt generator."""
        self.agent_spec_template = self._load_agent_spec_template()
    
    def _load_agent_spec_template(self) -> Dict:
        """
        Load the Retell Agent Spec template.
        
        Returns a blank template with all required sections.
        """
        return {
            "agent_name": None,
            "version": "v1",
            "created_date": None,
            "account_id": None,
            
            # Voice and communication
            "voice": {
                "voice_id": "default",
                "style": "professional"
            },
            
            # System prompt - the core instruction for Clara
            "system_prompt": None,
            
            # Key variables that Clara uses during calls
            "variables": {
                "company_name": None,
                "business_hours": None,
                "timezone": None,
                "address": None,
                "emergency_contacts": []
            },
            
            # Business hours call flow
            "business_hours_flow": {
                "enabled": True,
                "greeting": None,
                "purpose_question": None,
                "name_collection": None,
                "phone_collection": None,
                "routing_logic": None,
                "transfer_protocol": None,
                "transfer_fallback": None,
                "closing_question": None
            },
            
            # After-hours call flow
            "after_hours_flow": {
                "enabled": True,
                "greeting": None,
                "purpose_question": None,
                "emergency_confirmation": None,
                "urgent_data_collection": None,
                "routing_logic": None,
                "transfer_protocol": None,
                "transfer_fallback": None,
                "callback_assurance": None,
                "closing_question": None
            },
            
            # Tool invocation settings
            "tools": {
                "transfer": {
                    "enabled": True,
                    "timeout_seconds": None,
                    "fallback_behavior": None
                },
                "create_callback": {
                    "enabled": True,
                    "default_time": None
                },
                "collect_voicemail": {
                    "enabled": True
                }
            },
            
            # Integration settings
            "integrations": {
                "servicetrade": None,
                "servicetitan": None
            },
            
            # Metadata
            "notes": None,
            "last_updated": None
        }
    
    def generate_prompt_from_memo(self, memo: Dict, version: str = "v1") -> Dict:
        """Generate Retell Agent Spec from Account Memo."""
        logger.info(f"Generating agent spec from memo for {version}")
        
        spec = self.agent_spec_template.copy()
        
        # Set metadata
        spec["version"] = version
        spec["created_date"] = datetime.now().isoformat() + "Z"
        spec["last_updated"] = datetime.now().isoformat() + "Z"
        spec["account_id"] = memo.get("account_id")
        spec["agent_name"] = f"Service Trade Agent - {memo.get('company_info', {}).get('contact_person', 'Unknown')} ({version})"
        
        # Set variables
        spec["variables"]["company_name"] = memo.get("company_info", {}).get("company_name") or "Service Company"
        spec["variables"]["business_hours"] = f"{memo['business_hours']['standard_hours']['monday_to_friday']['start']}-{memo['business_hours']['standard_hours']['monday_to_friday']['end']}"
        spec["variables"]["timezone"] = memo.get("company_info", {}).get("location", {}).get("timezone") or "Not specified"
        spec["variables"]["address"] = memo.get("company_info", {}).get("location", {}).get("address") or "Not provided"
        spec["variables"]["emergency_contacts"] = [rule.get("target") for rule in memo.get("routing", {}).get("emergency_routing", {}).get("rules", [])]
        
        # Generate system prompt
        spec["system_prompt"] = self._generate_system_prompt(memo)
        
        # Generate business hours flow
        spec["business_hours_flow"]["greeting"] = "Thank you for calling. How can I help you today?"
        spec["business_hours_flow"]["purpose_question"] = "What service do you need?"
        spec["business_hours_flow"]["name_collection"] = "May I have your name please?"
        spec["business_hours_flow"]["phone_collection"] = "And your phone number?"
        spec["business_hours_flow"]["routing_logic"] = "If emergency: transfer to agent. If non-emergency: collect details."
        spec["business_hours_flow"]["transfer_protocol"] = "One moment, I'm connecting you now."
        spec["business_hours_flow"]["transfer_fallback"] = "I apologize, the line is busy. Can I take your information and have someone call you back?"
        spec["business_hours_flow"]["closing_question"] = "Is there anything else I can help with?"
        
        # Generate after-hours flow
        spec["after_hours_flow"]["greeting"] = "Thank you for calling. I'm an automated service. Is this an emergency?"
        spec["after_hours_flow"]["purpose_question"] = "What service do you need?"
        spec["after_hours_flow"]["emergency_confirmation"] = "This is an emergency. I'm connecting you to our emergency line."
        spec["after_hours_flow"]["urgent_data_collection"] = "Please provide your name, phone number, and location."
        spec["after_hours_flow"]["routing_logic"] = "Transfer emergencies immediately. For non-emergencies, take details."
        spec["after_hours_flow"]["transfer_protocol"] = "Connecting you to our emergency dispatcher."
        spec["after_hours_flow"]["transfer_fallback"] = "I apologize, our emergency line is busy. We will call you back within 30 minutes."
        spec["after_hours_flow"]["callback_assurance"] = "Your call is important. We will respond as soon as possible."
        spec["after_hours_flow"]["closing_question"] = "Is there anything else?"
        
        # Set tools
        spec["tools"]["transfer"]["timeout_seconds"] = 30
        spec["tools"]["transfer"]["fallback_behavior"] = "voicemail_or_callback"
        spec["tools"]["create_callback"]["enabled"] = True
        spec["tools"]["create_callback"]["default_time"] = "next_business_day"
        
        # Set integration info
        spec["integrations"]["servicetrade"] = memo.get("integrations", {}).get("servicetrade", {}).get("integrated")
        spec["integrations"]["servicetitan"] = memo.get("integrations", {}).get("servicetitan", {}).get("integrated")
        
        spec["notes"] = f"Generated from {memo.get('source_call_type')} call. Contact: {memo.get('company_info', {}).get('contact_person')}"
        
        logger.info("Prompt generation complete")
        return spec
    
    def _generate_system_prompt(self, memo: Dict) -> str:
        """Generate detailed system prompt for the agent."""
        contact = memo.get("company_info", {}).get("contact_person") or "the agent"
        services = ", ".join(memo.get("services", {}).get("services_supported", [])) or "services"
        hours = memo['business_hours']['standard_hours']['monday_to_friday']['start']
        hours_end = memo['business_hours']['standard_hours']['monday_to_friday']['end']
        
        prompt = f"""You are Clara, an AI voice assistant for a service trade business operated by {contact}.

ROLE: Answer incoming calls professionally and route them appropriately.

SERVICES OFFERED:
{services}

BUSINESS HOURS: Monday-Friday {hours}-{hours_end}

PRICING:
- Service call fee: $115 (initial site visit)
- Hourly rate: $98/hour for residential ($49 for half-hour increments)

CALL HANDLING:

DURING BUSINESS HOURS ({hours}-{hours_end}):
1. Greet caller: "Thank you for calling. How can I help you today?"
2. Ask about their service need
3. Collect name and phone number
4. Determine if emergency or non-emergency
5. If EMERGENCY: "One moment, I'm connecting you to {contact}."
6. If NON-EMERGENCY: Collect job details and confirm callback time
7. Confirm: "Is there anything else I can help with?"
8. Close call professionally

AFTER HOURS:
1. Greet: "Thank you for calling. This is an automated service. Is this an emergency?"
2. If EMERGENCY: Collect name, phone, location immediately and transfer
3. If NON-EMERGENCY: "We'll get back to you on the next business day. Please leave your information."
4. Assure: "Your call is important. We will respond as soon as possible."

EMERGENCY DEFINITION:
- Urgent repairs from existing customers
- Property management calls (gas station emergencies)
- Critical system failures

NON-EMERGENCY DEFINITION:
- New client inquiries
- Appointment scheduling requests
- Quote/estimate requests
- General service information

TRANSFER PROTOCOL:
- Timeout: 30 seconds max
- If transfer fails: "I apologize, the line is busy. Can I take your information and have someone call you back?"
- Always collect caller info before disconnecting

DO NOT:
- Mention function calls or technical details
- Make promises about pricing without confirmation
- Transfer without attempting to get caller information
- Leave callers without resolution or callback promise"""
        
        return prompt
    
    def save_agent_spec(self, spec: Dict, account_id: str, version: str = "v1") -> Path:
        """
        Save agent spec JSON to the output directory.
        
        Args:
            spec: Retell Agent Spec dictionary
            account_id: Account ID (determines folder path)
            version: "v1" or "v2"
            
        Returns:
            Path to saved file
        """
        output_dir = Path("outputs/accounts") / account_id / version
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / "agent_spec.json"
        
        with open(output_file, 'w') as f:
            json.dump(spec, f, indent=2)
        
        logger.info(f"Saved agent spec to {output_file}")
        return output_file


# Main execution (for testing)
if __name__ == "__main__":
    logger.info("=== Clara AI Prompt Generator Module ===")
    logger.info("Phase 3: Prompt Generation")
    logger.info("")
    logger.info("PromptGenerator class initialized and ready to use")
    logger.info("Generate prompts with: prompt_gen.generate_prompt_from_memo(memo)")