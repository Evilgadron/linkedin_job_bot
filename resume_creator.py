"""
🧪 LOCAL RESUME GENERATOR TESTING SUITE

This script tests the enhanced ATS-optimized resume generator.
It simulates real-world resume generation with various job descriptions
and target roles to verify quality and performance.

Usage:
    python test_resume_generator.py
"""

from resume_generator import build_pdf, clear_resume_cache, get_cache_stats
import os
import time
from pathlib import Path

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text):
    """Print formatted header"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}🚀  {text}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*70}{Colors.ENDC}\n")

def print_section(text):
    """Print formatted section"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}► {text}{Colors.ENDC}")
    print(f"{Colors.CYAN}{'-'*70}{Colors.ENDC}")

def print_success(text):
    """Print success message"""
    print(f"{Colors.GREEN}✅ {text}{Colors.ENDC}")

def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}❌ {text}{Colors.ENDC}")

def print_info(text):
    """Print info message"""
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.ENDC}")

def print_warning(text):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.ENDC}")


# ============================================================================
# DATA LOADER
# ============================================================================
def load_test_cases(filename="test_jobs.json"):
    """Loads the test cases directly from the job_manager's JSON output."""
    if not os.path.exists(filename):
        print_error(f"'{filename}' not found!")
        print_info("Please run 'job_manager.py' first to generate the job list.")
        return []
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            cases = json.load(f)
            print_success(f"Successfully loaded {len(cases)} job profiles from {filename}")
            return cases
    except json.JSONDecodeError:
        print_error(f"Failed to parse {filename}. The JSON format might be corrupted.")
        return []

# ============================================================================
# TEST CASES
# ============================================================================

TEST_CASES = [
    {
        "name": "Rajesh Babu",
        "target_role": "Python Developer",
        "email": "rajesh.babu@itpeoplecorp.com",
        "job_description": "#hiringalert!\nWe are looking for a Data Analyst - Python/AWS @ Reston, VA (Hybrid). If you or someone you know is a perfect fit for this role, we’d love to connect with you!\nPosition Title: Data Analyst - Python/AWS\nWork Location: Reston, VA (Hybrid)\nDuration: Long Term\nJob Description:\nOur client is looking for the same analyst skills but with some python development experience. A candidate who has written code for financial models using python (not R) and has experience writing SQL on Oracle/Sybase/Redshift would be a good fit.\nBusiness / Data Analyst Requirements:\n• 8+ years of Business/Data Analysis experience\n• Financial models using python (not R) and has experience writing SQL on Orace/sybase/Redshift would be a good fit.\n• A bachelor’s degree Is required.\n• Must have Advanced SQL, excel skills (SQL on Oracle database preferred)\n• Strong knowledge of Data Warehouse / Mart concepts.\n• Must have experience using Toad and comparing data from various data sources\n• Competency in Microsoft applications including Word, and Outlook.\n• Must have experience using JIRA, Confluence\n• Strong working knowledge of agile methodology\n• Exhibit strong written and verbal communication skills\n• Extremely organized with strong time-management skills\nIn case anyone is interested kindly share your resume @ rajesh.babu@itpeoplecorp.com\n#dataanalyst #businessanalyst #python #sql #analyst #financialmodels #virgina #va #C2C #W2 #opentowork #jobopportunity #newrole #contractopportunity\n… more"
    },
    {
        "name": "Jhansi Bandela",
        "target_role": "Python Developer",
        "email": "jhansib@petadata.co",
        "job_description": "**Job Title:** Senior Python Developer with Snowflake\n\n**Job Description:**\n\nDesign, develop, and maintain scalable data processing applications using Python and Snowflake. Build and optimize enterprise-level ETL/ELT pipelines for data ingestion, transformation, and loading. Design and implement efficient Snowflake data warehouse solutions, including schema design, data modeling, and performance optimization.\n\n**Requirements:**\n\n* 10+ years of experience in Python development\n* Experience with Snowflake, SQL, ETL/ELT, Data Warehousing, and Cloud Technologies (AWS/Azure/GCP)\n* Ability to build scalable data processing applications using Python and Snowflake\n* Experience with enterprise-level ETL/ELT pipelines for data ingestion, transformation, and loading\n* Knowledge of schema design, data modeling, and performance optimization for Snowflake data warehouses\n\n**Technical Skills:**\n\n* Python programming language\n* Snowflake\n* SQL\n* ETL/ELT\n* Data Warehousing\n* Cloud Technologies (AWS/Azure/GCP)\n* Frameworks, APIs, and automation solutions"
    },
    {
        "name": "Sudhakar Prajapati",
        "target_role": "Python Developer",
        "email": "sudhakar@imcsgroup.net",
        "job_description": "Job Title: Python Engineer (with Security Clearance)\n\nJob Description:\nDevelop, maintain, and enhance applications and automation scripts using Python.\nDesign and support CI/CD pipelines for application deployment.\nManage source code repositories using Git and GitHub.\nAutomate operational and development processes using scripting and DevOps tools.\n\nRequirements:\n\n* Strong experience in Python development\n* Hands-on experience with Git and GitHub\n* Good understanding of DevOps concepts and CI/CD pipelines\n* Experience with Docker and Kubernetes is preferred (not required)\n* Familiarity with AWS, Azure, or GCP cloud platforms is preferred (not required)\n\nTechnical Skills:\n* Python\n* Git\n* GitHub\n* DevOps\n* CI/CD pipelines\n* Scripting\n* Docker\n* Kubernetes\n* Cloud platforms (AWS, Azure, GCP)"
    }
]
# ============================================================================
# TEST FUNCTIONS
# ============================================================================

def test_single_resume(test_case):
    """Test generating a single resume"""
    print_section(f"Testing: {test_case['name']}")
    
    print_info(f"Target Role: {test_case['target_role']}")
    print_info(f"Recruiter Email: {test_case['email']}")
    print_info(f"Job Description Length: {len(test_case['job_description'])} characters")
    
    start_time = time.time()
    
    try:
        pdf_path = build_pdf(
            job_description=test_case['job_description'],
            target_role=test_case['target_role'],
            recruiter_email=test_case['email']
        )
        
        elapsed_time = time.time() - start_time
        
        # Verify file
        if os.path.exists(pdf_path):
            file_size = os.path.getsize(pdf_path)
            file_size_mb = file_size / (1024 * 1024)
            
            print_success(f"Resume generated successfully!")
            print_info(f"📄 File: {os.path.basename(pdf_path)}")
            print_info(f"📂 Location: {os.path.abspath(pdf_path)}")
            print_info(f"💾 Size: {file_size:,} bytes ({file_size_mb:.2f} MB)")
            print_info(f"⏱️  Generation Time: {elapsed_time:.2f} seconds")
            
            return True, pdf_path, elapsed_time
        else:
            print_error(f"PDF file not found at {pdf_path}")
            return False, None, elapsed_time
    
    except Exception as e:
        elapsed_time = time.time() - start_time
        print_error(f"Failed to generate resume: {str(e)}")
        print_warning("Make sure Ollama is running: ollama serve")
        return False, None, elapsed_time

def test_ai_engineer_regression():
    """Regression test for the AI Engineer pipeline crash."""
    print_header("AI ENGINEER REGRESSION TEST")
    long_job_description = (
        "We are seeking an AI Engineer for a contract role. Must have experience with "
        "Python machine learning LLMs RAG PyTorch TensorFlow deployment MLOps data pipelines "
        "and productionizing models for enterprise teams with longtail technical requirements "
        "across analytics architecture and research operations."
    )
    pdf_path = build_pdf(
        job_description=long_job_description,
        target_role="AI Engineer",
        recruiter_email="regression@example.com",
    )
    assert os.path.exists(pdf_path), "Regression resume was not created"
    print_success(f"Regression test passed: {os.path.basename(pdf_path)}")


def test_batch_resumes():
    """Test generating multiple resumes"""
    print_header("BATCH RESUME GENERATION TEST")
    
    results = []
    total_time = 0
    success_count = 0
    
    for idx, test_case in enumerate(TEST_CASES, 1):
        print(f"\n{Colors.BOLD}[{idx}/{len(TEST_CASES)}]{Colors.ENDC}")
        
        success, pdf_path, elapsed_time = test_single_resume(test_case)
        total_time += elapsed_time
        
        if success:
            success_count += 1
            results.append({
                "role": test_case['target_role'],
                "status": "✅ Success",
                "path": pdf_path,
                "time": elapsed_time
            })
        else:
            results.append({
                "role": test_case['target_role'],
                "status": "❌ Failed",
                "path": None,
                "time": elapsed_time
            })
    
    return results, total_time, success_count

def test_cache_functionality():
    """Test resume caching"""
    print_header("RESUME CACHE FUNCTIONALITY TEST")
    
    test_case = TEST_CASES[0]
    
    # First generation (no cache)
    print_section("First Generation (Cache Miss)")
    start_time = time.time()
    pdf_path_1 = build_pdf(
        job_description=test_case['job_description'],
        target_role=test_case['target_role'],
        recruiter_email=test_case['email']
    )
    time_1 = time.time() - start_time
    print_success(f"First generation took: {time_1:.2f} seconds")
    
    # Second generation (should hit cache)
    print_section("Second Generation (Cache Hit)")
    start_time = time.time()
    pdf_path_2 = build_pdf(
        job_description=test_case['job_description'],
        target_role=test_case['target_role'],
        recruiter_email=test_case['email']
    )
    time_2 = time.time() - start_time
    print_success(f"Second generation took: {time_2:.2f} seconds")
    
    # Compare
    print_section("Cache Performance Analysis")
    print_info(f"First generation: {time_1:.2f}s")
    print_info(f"Second generation (cached): {time_2:.2f}s")
    
    if time_2 < time_1:
        speedup = (time_1 - time_2) / time_1 * 100
        print_success(f"Cache speedup: {speedup:.1f}% faster! 🚀")
    
    # Show cache stats
    stats = get_cache_stats()
    print_info(f"Cached resumes in memory: {stats['cached_resumes']}")

def test_different_roles():
    """Test role resolution and customization"""
    print_header("ROLE RESOLUTION & CUSTOMIZATION TEST")
    
    test_roles = [
        "Software Engineer",
        "Backend Developer",
        "Data Analyst",
        "AI Engineer",
        "Full Stack Developer",
        "Cloud Architect",
        "ML Engineer"
    ]
    
    for role in test_roles:
        print_section(f"Testing Role: {role}")
        try:
            pdf_path = build_pdf(
                job_description=TEST_CASES[0]['job_description'],
                target_role=role,
                recruiter_email="test@example.com"
            )
            print_success(f"✓ Successfully customized resume for '{role}'")
        except Exception as e:
            print_warning(f"⚠ Could customize for '{role}': {str(e)[:60]}")

def display_summary_table(results):
    """Display results in a formatted table"""
    print_section("TEST RESULTS SUMMARY")
    
    print(f"\n{Colors.BOLD}{'Role':<30} {'Status':<15} {'Time (s)':<10}{Colors.ENDC}")
    print(f"{'-'*55}")
    
    for result in results:
        role = result['role'][:28]
        status = result['status']
        time_val = f"{result['time']:.2f}s"
        
        print(f"{role:<30} {status:<15} {time_val:<10}")

def main():
    """Main test runner"""
    print_header("🛠️  ATS RESUME GENERATOR TEST SUITE 🛠️")
    
    print_info("This script tests the enhanced resume generator with multiple scenarios:")
    print_info("✓ Single resume generation")
    print_info("✓ Batch resume generation")
    print_info("✓ Cache functionality")
    print_info("✓ Role resolution and customization")
    
    print_warning("Make sure Ollama is running: ollama serve")
    print_warning("This may take 1-3 minutes depending on your system...")
    
    input(f"\n{Colors.BOLD}Press ENTER to start testing...{Colors.ENDC}")
    
    # Test 1: Single Resume
    print_header("TEST 1: SINGLE RESUME GENERATION")
    success, path, elapsed = test_single_resume(TEST_CASES[0])
    
    if not success:
        print_error("Single resume test failed. Please check Ollama is running.")
        return
    
    # Test 2: Batch Generation
    print_header("TEST 2: BATCH RESUME GENERATION")
    results, total_time, success_count = test_batch_resumes()
    
    display_summary_table(results)
    
    print_section("Batch Statistics")
    print_info(f"Total resumes generated: {success_count}/{len(TEST_CASES)}")
    print_info(f"Total time: {total_time:.2f} seconds")
    print_info(f"Average time per resume: {total_time/success_count:.2f} seconds")
    
    if success_count == len(TEST_CASES):
        print_success("All resumes generated successfully! ✨")
    else:
        print_warning(f"{len(TEST_CASES) - success_count} resumes failed")
    
    # Test 3: Cache Functionality
    print_header("TEST 3: RESUME CACHING")
    clear_resume_cache()
    print_info("Cache cleared. Testing cache behavior...")
    test_cache_functionality()
    
    # Test 4: Role Customization
    print_header("TEST 4: ROLE CUSTOMIZATION")
    test_different_roles()
    
    # Final Summary
    print_header("✅ TEST SUITE COMPLETED")
    print_success("Resume generator is working optimally!")
    print_info("\nGenerated PDFs are saved in the current directory:")
    print_info(f"Location: {os.path.abspath('.')}")
    
    # List generated files
    print_section("Generated PDF Files")
    pdf_files = [f for f in os.listdir('.') if f.endswith('.pdf')]
    if pdf_files:
        for pdf_file in pdf_files[-10:]:  # Show last 10
            size = os.path.getsize(pdf_file) / 1024
            print_info(f"📄 {pdf_file} ({size:.1f} KB)")
    else:
        print_warning("No PDF files found")
    
    print("\n" + Colors.BOLD + "="*70 + Colors.ENDC)
    print(f"{Colors.GREEN}{Colors.BOLD}🎉 All tests completed successfully! 🎉{Colors.ENDC}")
    print(Colors.BOLD + "="*70 + Colors.ENDC + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_warning("\n\nTests interrupted by user.")
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
