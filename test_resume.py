from resume_generator import build_pdf
import os

def run_test():
    print("=" * 50)
    print("🛠️  TESTING LOCAL AI RESUME GENERATOR  🛠️")
    print("=" * 50)
    
    # 1. Define a fake recruiter email
    test_email = "jane.doe@techrecruiting.com"
    target_role = "Senior Java Developer"
    
    # 2. Provide a sample Job Description to test Llama's comprehension
    sample_job_description = """
    We are looking for a Senior Java Developer to join our backend team. 
    The ideal candidate should have strong experience building scalable microservices using Spring Boot. 
    You will be responsible for optimizing SQL queries, working with Hibernate, and deploying applications using Docker and AWS. 
    Must have a solid understanding of Agile methodologies and REST APIs.
    """
    
    print(f"[*] Target Role: {target_role}")
    print("[*] Sending Job Description to Local Llama 3.2...")
    
    try:
        # 3. Call your generator function
        pdf_path = build_pdf(
            job_description=sample_job_description,
            target_role=target_role,
            recruiter_email=test_email
        )
        
        print("\n" + "=" * 50)
        print(f"🎉 SUCCESS! Custom PDF successfully generated.")
        print(f"📂 Location: {os.path.abspath(pdf_path)}")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n[❌] Error generating resume: {e}")
        print("Make sure your Ollama app is open and running in the background!")

if __name__ == "__main__":
    run_test()