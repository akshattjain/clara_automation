import os
from pathlib import Path
from extract import Extractor
from prompt_generator import PromptGenerator
from version_manager import VersionManager
import json
import logging

logger = logging.getLogger(__name__)

def process_demo_call(transcript_path):
    """Process a single demo call through the full pipeline."""
    logger.info(f"Processing demo call: {transcript_path}")
    
    # Read transcript
    with open(transcript_path, 'r') as f:
        transcript = f.read()
    
    # Extract
    extractor = Extractor()
    memo = extractor.extract_from_transcript(transcript, "demo")
    account_id = extractor.generate_account_id("service_company")
    memo["account_id"] = account_id
    
    # Generate prompt
    prompt_gen = PromptGenerator()
    agent_spec = prompt_gen.generate_prompt_from_memo(memo, "v1")
    
    # Save
    extractor.save_memo(memo, account_id, "v1")
    prompt_gen.save_agent_spec(agent_spec, account_id, "v1")
    
    return account_id, memo

def process_onboarding_call(account_id, transcript_path):
    """Process onboarding call and update to v2."""
    logger.info(f"Processing onboarding for {account_id}: {transcript_path}")
    
    # Read transcript
    with open(transcript_path, 'r') as f:
        transcript = f.read()
    
    # Extract updates
    extractor = Extractor()
    updates = extractor.extract_from_transcript(transcript, "onboarding")
    
    # Load v1 and merge
    version_mgr = VersionManager()
    v1_memo = version_mgr.load_memo(account_id, "v1")
    v2_memo, changelog = version_mgr.merge_memos(v1_memo, updates)
    
    # Generate v2 agent spec
    prompt_gen = PromptGenerator()
    agent_spec_v2 = prompt_gen.generate_prompt_from_memo(v2_memo, "v2")
    
    # Save v2
    extractor.save_memo(v2_memo, account_id, "v2")
    prompt_gen.save_agent_spec(agent_spec_v2, account_id, "v2")
    version_mgr.save_changelog(changelog, account_id)
    
    return v2_memo, changelog

def batch_process():
    """Process all demo and onboarding calls."""
    demo_dir = Path("inputs/demo_transcripts")
    onboarding_dir = Path("inputs/onboarding_transcripts")
    
    results = {
        "demo_processed": 0,
        "onboarding_processed": 0,
        "accounts": []
    }
    
    # Process demo calls
    if demo_dir.exists():
        demo_files = sorted(demo_dir.glob("*.txt"))
        for demo_file in demo_files:
            try:
                account_id, memo = process_demo_call(str(demo_file))
                results["demo_processed"] += 1
                results["accounts"].append({
                    "account_id": account_id,
                    "company": memo.get("company_info", {}).get("company_name") or "Unknown",
                    "contact": memo.get("company_info", {}).get("contact_person"),
                    "status": "v1_ready"
                })
                print(f"✓ Demo processed: {account_id}")
            except Exception as e:
                print(f"✗ Error processing {demo_file}: {str(e)}")
    
    # Process onboarding calls
    if onboarding_dir.exists():
        onboarding_files = sorted(onboarding_dir.glob("*.txt"))
        for onboarding_file in onboarding_files:
            try:
                # Match to corresponding demo (by index)
                idx = int(onboarding_file.stem.split("_")[1]) - 1
                if idx < len(results["accounts"]):
                    account_id = results["accounts"][idx]["account_id"]
                    v2_memo, changelog = process_onboarding_call(account_id, str(onboarding_file))
                    results["onboarding_processed"] += 1
                    results["accounts"][idx]["status"] = "v2_ready"
                    results["accounts"][idx]["changes"] = len(changelog["changed_fields"])
                    print(f"✓ Onboarding processed: {account_id} (v2)")
            except Exception as e:
                print(f"✗ Error processing {onboarding_file}: {str(e)}")
    
    return results

if __name__ == "__main__":
    print("=" * 60)
    print("CLARA AI FULL PIPELINE TEST")
    print("=" * 60)
    print()
    
    results = batch_process()
    
    print()
    print("=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Demo calls processed: {results['demo_processed']}")
    print(f"Onboarding calls processed: {results['onboarding_processed']}")
    print(f"Total accounts: {len(results['accounts'])}")
    print()
    for account in results['accounts']:
        print(f"  {account['account_id']}: {account['status']}")