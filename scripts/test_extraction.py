from extract import Extractor

# Read the transcript
with open('inputs/demo_transcripts/demo_001.txt', 'r') as f:
    transcript = f.read()

# Extract
extractor = Extractor()
memo = extractor.extract_from_transcript(transcript, "demo")

# Generate account ID
account_id = extractor.generate_account_id("service_company")
memo["account_id"] = account_id

# Save
extractor.save_memo(memo, account_id, "v1")

print("✓ Extraction complete!")
print(f"Account ID: {account_id}")