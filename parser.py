import re

def clean_post_text(raw_text):
    """Strips standard LinkedIn UI navigation junk from the scraped text."""
    ui_junk = [
        "0 notifications", "Skip to search", "Skip to main content", 
        "Skip to primary content", "Home", "My Network", "Jobs", 
        "Messaging", "Notifications", "Me", "For Business", 
        "Try Premium", "Posts", "Past 24 hours", "Sort by", 
        "Content type", "From member", "All filters", "Reset", "Feed post"
    ]
    lines = raw_text.split('\n')
    cleaned_lines = [line.strip() for line in lines if line.strip() and line.strip() not in ui_junk]
    return "\n".join(cleaned_lines)

def extract_emails(text: str) -> list[str]:
    """Extracts standard and obfuscated emails using Regex with strict boundaries."""
    normalized_text = text.lower()
    # Replace obfuscated 'at' and 'dot' only when surrounded by alphanumeric characters
    # e.g., "recruiter [at] company [dot] com" or "recruiter(at)company.com"
    normalized_text = re.sub(r'(\w)\s*(?:\[at\]|\(at\)|\{at\}|\bat\b)\s*(\w)', r'\1@\2', normalized_text)
    normalized_text = re.sub(r'(\w)\s*(?:\[dot\]|\(dot\)|\{dot\}|\bdot\b)\s*(\w)', r'\1.\2', normalized_text)
    
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, normalized_text)
    return list(set(emails))

def analyze_hiring_post(text):
    """
    Checks if the post matches C2C AND one of the 4 specific target roles.
    Returns: (is_valid: bool, matched_role: string)
    """
    text_lower = text.lower()
    
    # 1. Ensure it is NOT a candidate posting their own resume
    if "actively looking" in text_lower or "open to work" in text_lower or "hire me" in text_lower:
        if not ("we are hiring" in text_lower or "send your resume" in text_lower):
            return False, None
            
    # 2. Strict Check: Must include C2C / Contract intent
    c2c_keywords = ["c2c", "c-c", "contract", "corp to corp", "corp-to-corp", "1099"]
    if not any(kw in text_lower for kw in c2c_keywords):
        return False, None
        
    # 3. Strict Check: Identify which of the 4 roles it belongs to
    role_definitions = {
        "Java Developer": ["java developer", "java engineer", "java lead", "core java", "spring boot developer"],
        "Business Analyst": ["business analyst", "ba role", "senior ba", "agile ba", "sr ba"],
        "Project Manager": ["project manager", "program manager", "it pm", "technical pm"],
        "Data Analyst": ["data analyst", "data scientist", "data engineer", "bi analyst"]
    }
    
    matched_role = None
    for role_name, keywords in role_definitions.items():
        if any(kw in text_lower for kw in keywords):
            matched_role = role_name
            break # Once we identify the target role, stop searching
            
    if matched_role:
        return True, matched_role
        
    # If it is C2C but doesn't match the 4 roles above, reject it
    return False, None

def extract_recruiter_name(raw_text):
    """
    Heuristic extraction: Looks for the LinkedIn profile name format.
    Usually, it's the text right before '• 3rd+' or '• 2nd+'.
    """
    lines = raw_text.split('\n')
    for i, line in enumerate(lines):
        if '• 1st' in line or '• 2nd' in line or '• 3rd' in line:
            # The name is usually the text right before the bullet point
            name_part = line.split('•')[0].strip()
            # Clean up trailing titles (e.g., "John Doe, MBA")
            clean_name = name_part.split(',')[0].strip()
            
            # Use only the first name for the email greeting
            first_name = clean_name.split(' ')[0]
            if len(first_name) > 1: # Basic sanity check
                return first_name
    return "Recruiter" # Fallback if name isn't found