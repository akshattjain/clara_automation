"""
Clara AI Automation Pipeline - Version Manager Module
Phase 5: Full implementation

This module handles v1 -> v2 transitions and generates changelogs.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VersionManager:
    """
    Manages version transitions and generates changelogs.
    
    Responsibilities:
    - Load v1 memo
    - Compare with v2 data
    - Merge changes intelligently
    - Generate changelog (JSON)
    - Preserve history
    """
    
    def __init__(self):
        """Initialize version manager."""
        pass
    
    def load_memo(self, account_id: str, version: str = "v1") -> Dict:
        """
        Load a memo JSON from disk.
        
        Args:
            account_id: Account identifier
            version: "v1" or "v2"
            
        Returns:
            Memo dictionary, or empty dict if not found
        """
        memo_path = Path("outputs/accounts") / account_id / version / "memo.json"
        
        if memo_path.exists():
            with open(memo_path, 'r') as f:
                memo = json.load(f)
            logger.info(f"Loaded {version} memo for {account_id}")
            return memo
        else:
            logger.warning(f"Memo not found at {memo_path}")
            return {}
    
    def merge_memos(self, v1_memo: Dict, v2_updates: Dict) -> Tuple[Dict, Dict]:
        """
        Merge v2 updates with v1 baseline intelligently.
        
        Rules:
        - Only update fields that are explicitly in v2_updates
        - If a field is None in v2, preserve v1 value
        - If a field is populated in v2, use v2 value
        - Track all changes in a changelog
        
        Args:
            v1_memo: Previous memo (baseline)
            v2_updates: New updates from onboarding
            
        Returns:
            Tuple of (merged_memo, changelog)
        """
        logger.info("Starting merge of v1 and v2 memos")
        
        # Deep copy v1 to avoid mutation
        v2_memo = json.loads(json.dumps(v1_memo))
        changelog = {
            "changed_fields": {},
            "timestamp": datetime.now().isoformat() + "Z",
            "summary": ""
        }
        
        def deep_merge(base, updates, path=""):
            """Recursively merge updates into base."""
            for key, value in updates.items():
                current_path = f"{path}.{key}" if path else key
                
                if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                    # Recursively merge nested dicts
                    deep_merge(base[key], value, current_path)
                elif value is not None:  # Only update if not None
                    old_value = base.get(key)
                    if old_value != value:
                        # Track the change
                        changelog["changed_fields"][current_path] = {
                            "old_value": old_value,
                            "new_value": value,
                            "change_type": "updated" if old_value else "added"
                        }
                        logger.info(f"Updated {current_path}: {old_value} → {value}")
                    base[key] = value
        
        # Perform merge
        deep_merge(v2_memo, v2_updates)
        
        # Generate summary
        num_changed = len(changelog["changed_fields"])
        changelog["summary"] = f"{num_changed} fields changed from v1 to v2"
        
        logger.info(f"Merge complete: {num_changed} changes")
        return v2_memo, changelog
    
    def generate_changelog(self, v1: Dict, v2: Dict) -> Dict:
        """
        Generate a detailed changelog showing what changed.
        
        Output format:
        {
            "changed_fields": {
                "field_name": {
                    "old_value": v1_value,
                    "new_value": v2_value,
                    "change_type": "updated|added|removed|clarified"
                }
            },
            "timestamp": "2025-03-04T10:30:00Z",
            "summary": "X fields changed, Y fields added"
        }
        
        Args:
            v1: v1 memo
            v2: v2 memo
            
        Returns:
            Changelog dictionary
        """
        changelog = {
            "changed_fields": {},
            "timestamp": datetime.now().isoformat() + "Z",
            "summary": ""
        }
        
        def diff_dicts(base, updated, path=""):
            """Find all differences between two dicts."""
            # Check for updated or added fields
            for key, value in updated.items():
                current_path = f"{path}.{key}" if path else key
                
                if key not in base:
                    changelog["changed_fields"][current_path] = {
                        "old_value": None,
                        "new_value": value,
                        "change_type": "added"
                    }
                elif isinstance(value, dict) and isinstance(base.get(key), dict):
                    diff_dicts(base[key], value, current_path)
                elif base[key] != value:
                    changelog["changed_fields"][current_path] = {
                        "old_value": base[key],
                        "new_value": value,
                        "change_type": "updated"
                    }
            
            # Check for removed fields
            for key in base:
                if key not in updated:
                    current_path = f"{path}.{key}" if path else key
                    changelog["changed_fields"][current_path] = {
                        "old_value": base[key],
                        "new_value": None,
                        "change_type": "removed"
                    }
        
        diff_dicts(v1, v2)
        num_changed = len(changelog["changed_fields"])
        changelog["summary"] = f"{num_changed} fields changed"
        
        return changelog
    
    def save_changelog(self, changelog: Dict, account_id: str) -> Path:
        """
        Save changelog to disk.
        
        Args:
            changelog: Changelog dictionary
            account_id: Account identifier
            
        Returns:
            Path to saved changelog
        """
        output_dir = Path("outputs/accounts") / account_id
        output_dir.mkdir(parents=True, exist_ok=True)
        
        changelog_file = output_dir / "changes.json"
        
        with open(changelog_file, 'w') as f:
            json.dump(changelog, f, indent=2)
        
        logger.info(f"Saved changelog to {changelog_file}")
        return changelog_file
    
    def generate_markdown_changelog(self, changelog: Dict) -> str:
        """
        Generate a human-readable markdown changelog.
        
        Args:
            changelog: Changelog dictionary
            
        Returns:
            Markdown formatted changelog
        """
        md = "# Changelog (v1 → v2)\n\n"
        md += f"**Generated**: {changelog.get('timestamp', 'N/A')}\n\n"
        md += f"**Summary**: {changelog.get('summary', 'No changes')}\n\n"
        
        md += "## Changes by Field\n\n"
        
        for field_name, change in changelog.get('changed_fields', {}).items():
            md += f"### {field_name}\n"
            md += f"- **Type**: {change.get('change_type')}\n"
            md += f"- **Old**: {change.get('old_value')}\n"
            md += f"- **New**: {change.get('new_value')}\n\n"
        
        return md


# Main execution (for testing)
if __name__ == "__main__":
    logger.info("=== Clara AI Version Manager Module ===")
    logger.info("Phase 5: Version Management")
    logger.info("")
    logger.info("VersionManager class initialized and ready to use")
    logger.info("Merge memos with: version_mgr.merge_memos(v1, v2_updates)")