import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify
import json
from pathlib import Path
from run_full_pipeline import batch_process

app = Flask(__name__)

@app.route('/run', methods=['POST'])
def run_pipeline():
    results = batch_process()
    return jsonify(results)

@app.route('/outputs', methods=['GET'])
@app.route('/outputs', methods=['GET'])
def get_outputs():
    accounts = []
    base = Path("outputs/accounts")
    if base.exists():
        for account_dir in base.iterdir():
            if account_dir.is_dir():
                account = {"account_id": account_dir.name, "versions": []}
                for v in ["v1", "v2"]:
                    memo_path = account_dir / v / "memo.json"
                    if memo_path.exists() and memo_path.stat().st_size > 0:
                        with open(memo_path) as f:
                            account["versions"].append({"version": v, "memo": json.load(f)})
                accounts.append(account)
    return jsonify({"accounts": accounts, "total": len(accounts)})

if __name__ == '__main__':
    print("Starting Clara API server on port 80...")
    app.run(host='0.0.0.0', port=80, debug=False)

