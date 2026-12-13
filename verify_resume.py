from resume_generator import build_pdf

job_description = (
    "We are seeking an AI Engineer for a contract role. Must have experience with "
    "Python, machine learning, LLMs, RAG, PyTorch, TensorFlow, and deploying models to production."
)

print(build_pdf(job_description, 'AI Engineer', 'test@example.com'))
