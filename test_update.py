import sqlite3

# Your email where you want to receive the test pitches
EMAIL_PREFIX = "hsjajanaksmbwhajsnsj" 

conn = sqlite3.connect("leads_database.db")
cursor = conn.cursor()

# We use SQLite's '||' operator to stitch the row ID into the alias
# Result: yourname+1@gmail.com, yourname+2@gmail.com, etc.
query = f"UPDATE leads SET recruiter_email = '{EMAIL_PREFIX}+' || id || '@gmail.com'"

cursor.execute(query)
conn.commit()

print(f"✅ Successfully updated {cursor.rowcount} leads!")
conn.close()