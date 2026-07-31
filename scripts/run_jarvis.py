"""
AIOS Jarvis Command Line Interface (v2.0)
Allows running compound chained instructions on the Jarvis Engine via CLI.
"""
import sys
import os
import time
import json
import subprocess
import httpx

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def run_query(query: str):
    print("====================================================")
    print("      AIOS JARVIS COMMAND ENGINE OPERATIONS PANEL    ")
    print("====================================================")
    print(f"Target Chained Query: \"{query}\"\n")
    
    print("Starting backend services container server...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "services.api.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=REPO_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True
    )
    
    # Wait for startup
    time.sleep(3.5)
    
    try:
        url = "http://127.0.0.1:8000/api/v2/jarvis/execute"
        print("Sending query to Jarvis Engine...")
        resp = httpx.post(url, json={"query": query}, timeout=20.0)
        
        if resp.status_code == 200:
            data = resp.json()
            print("\n---------------- EXECUTION STATUS ----------------")
            print(f"Overall Status: {data['status']}")
            print(f"Total Steps Executed: {data['steps_executed']}")
            
            for idx, step in enumerate(data["results"]):
                print(f"\nStep {idx+1}: Command -> \"{step['command']}\"")
                print(f"  - Target Employee : {step['target_employee']}")
                print(f"  - Action Method   : {step['action']}")
                print(f"  - Status          : {step['status']}")
                if step['status'] == "SUCCESS":
                    summary = step['output_data'].get('executive_summary') or step['output_data'].get('summary') or 'Success'
                    # Print first 120 chars of output
                    print(f"  - Summary         : {summary[:120]}...")
                else:
                    print(f"  - Error           : {step['error_message']}")
            
            print("\n---------------- VOICE CONFIRMATION ----------------")
            print(data["voice_confirmation"])
            print("----------------------------------------------------\n")
        else:
            print(f"Error: Jarvis returned status code {resp.status_code}")
            print(resp.text)
            
    except Exception as e:
        print(f"Failed to communicate with Jarvis Engine: {e}")
    finally:
        print("Shutting down backend services...")
        proc.terminate()
        proc.wait()
        print("Backend server shutdown complete.")

if __name__ == "__main__":
    query_str = "check health then smoke test"
    if len(sys.argv) > 1:
        query_str = " ".join(sys.argv[1:])
    run_query(query_str)
