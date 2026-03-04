from extract import Extractor
from prompt_generator import PromptGenerator
from version_manager import VersionManager
import json

# Read the transcript
with open('inputs/demo_transcripts/demo_001.txt', 'r') as f:
    transcript = f.read()

# Extract v1
extractor = Extractor()
memo_v1 = extractor.extract_from_transcript(transcript, "demo")
account_id = extractor.generate_account_id("service_company")
memo_v1["account_id"] = account_id
extractor.save_memo(memo_v1, account_id, "v1")

# Simulate onboarding updates
memo_v2_updates = {
    "company_info": {
        "company_name": "Ben's Service Solutions"
    },
    "business_hours": {
        "standard_hours": {
            "saturday": {
                "start": "09:00",
                "end": "13:00"
            }
        }
    }
}

# Version manager merge
version_mgr = VersionManager()
memo_v1_loaded = version_mgr.load_memo(account_id, "v1")
memo_v2, changelog = version_mgr.merge_memos(memo_v1_loaded, memo_v2_updates)

# Save v2
extractor.save_memo(memo_v2, account_id, "v2")
version_mgr.save_changelog(changelog, account_id)

# Generate v2 agent spec
prompt_gen = PromptGenerator()
agent_spec_v2 = prompt_gen.generate_prompt_from_memo(memo_v2, "v2")
prompt_gen.save_agent_spec(agent_spec_v2, account_id, "v2")

print("✓ Version management complete!")
print(f"Account ID: {account_id}")
print(f"v1 → v2 transition complete")