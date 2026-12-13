import sqlite3

# The single resume file name you want to attach to all leads
RESUME_FILE_NAME = "Abhimanyu_Chaudhari_Master_Resume.pdf" 

conn = sqlite3.connect("leads_database.db")
cursor = conn.cursor()

# Replace 'resume_column' with the actual name of the column in your database
query = "UPDATE leads SET resume_column = ?"

# We pass the variable as a tuple (RESUME_FILE_NAME,) to the execute function
cursor.execute(query, (RESUME_FILE_NAME,))
conn.commit()

print(f"✅ Successfully updated {cursor.rowcount} leads to use '{RESUME_FILE_NAME}'!")
conn.close()