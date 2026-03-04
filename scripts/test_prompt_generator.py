from extract import Extractor
from prompt_generator import PromptGenerator
import json

# Read the transcript
with open('inputs/demo_transcripts/demo_001.txt', 'r') as f:
    transcript = f.read()

# Extract
extractor = Extractor()
memo = extractor.extract_from_transcript(transcript, "demo")
account_id = extractor.generate_account_id("service_company")
memo["account_id"] = account_id

# Generate prompt
prompt_gen = PromptGenerator()
agent_spec = prompt_gen.generate_prompt_from_memo(memo, "v1")

# Save both
extractor.save_memo(memo, account_id, "v1")
prompt_gen.save_agent_spec(agent_spec, account_id, "v1")

print("✓ Extraction & Prompt Generation complete!")
print(f"Account ID: {account_id}")
print(f"Agent Name: {agent_spec['agent_name']}")