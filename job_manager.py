import json
import os
from typing import List, Dict, Any

# Standard filename for storing the job market database
DEFAULT_JSON_FILE = "test_jobs.json"

# The original core dataset provided by you
DEFAULT_JOBS_DATA = []

def initialize_job_file(filename: str = DEFAULT_JSON_FILE, force_reset: bool = False) -> None:
    """Initializes the JSON file with default sample data if it doesn't exist."""
    if not os.path.exists(filename) or force_reset:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_JOBS_DATA, f, indent=4, ensure_ascii=False)
        print(f"[✓] Initialized {filename} with {len(DEFAULT_JOBS_DATA)} default profiles.")
    else:
        print(f"[i] File '{filename}' already exists. Skipping initialization.")


def load_jobs(filename: str = DEFAULT_JSON_FILE) -> List[Dict[str, Any]]:
    """Loads and returns the list of jobs currently tracked in the JSON database."""
    if not os.path.exists(filename):
        return []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        print(f"[❌] Error decoding JSON from {filename}. File might be corrupted.")
        return []


def add_single_job(
    name: str, 
    target_role: str, 
    email: str, 
    job_description: str, 
    filename: str = DEFAULT_JSON_FILE
) -> None:
    """Dynamically appends a brand new job entry safely into the JSON file."""
    # Build exact matching structure schema
    new_job_entry = {
        "name": name.strip(),
        "target_role": target_role.strip(),
        "email": email.strip(),
        "job_description": job_description.strip()
    }
    
    # Read existing dataset, append entry, and overwrite back safely
    current_jobs = load_jobs(filename)
    current_jobs.append(new_job_entry)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(current_jobs, f, indent=4, ensure_ascii=False)
        
    print(f"[✓] Successfully added and saved: '{name}' to {filename}.")


# ============================================================================
# TEST RUNNER & EXECUTOR
# ============================================================================
if __name__ == "__main__":
    print("--- Job Database Storage Test Run ---")
    
    # 1. Setup default file structure
    initialize_job_file(DEFAULT_JSON_FILE, force_reset=True)
    
    # 2. Add a completely new custom job layout programmatically 
    sample_desc = """
    We want a DevOps Engineer to handle CI/CD pipelines, Kubernetes, 
    and maintain zero-downtime microservices deployments.
    """
    add_single_job(
        name="Cloud Operations & DevOps Lead",
        target_role="DevOps Engineer",
        email="infra-hiring@enterprise.org",
        job_description=sample_desc
    )
    
    # 3. Read total jobs back to verify count alignment
    updated_list = load_jobs()
    print(f"\nFinal State Tracker -> Total entries stored in JSON: {len(updated_list)}")