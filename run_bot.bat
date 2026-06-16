@echo off
echo Starting LinkedIn Job Bot...

:: Navigate to your specific project directory
cd /d "C:\Users\samit\OneDrive\Desktop\linkedin_job_bot\linkedin_job_bot"

:: Activate the virtual environment
call .venv\Scripts\activate

:: Run the master pipeline
python main.py

:: Deactivate and exit cleanly
deactivate
exit