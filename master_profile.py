# master_profile.py

CANDIDATE_INFO = {
    "name": "Anand Kumar",
    "email": "your_email@gmail.com",
    "phone": "+91 XXXXXXXXXX",
    "location": "Bengaluru / Hyderabad / Remote",
    "linkedin": "linkedin.com/in/anandkumar"
}

# Unified Master Skills across all 4 operational domains
MASTER_SKILLS = [
    "Java 17/11", "Spring Boot", "Microservices", "REST APIs", "Hibernate", "SQL", "Docker", "AWS",
    "Requirements Gathering", "BRD/FRD Documentation", "Agile/Scrum", "JIRA", "UML Modeling",
    "Project Lifecycles", "Stakeholder Management", "Risk Mitigation", "Resource Planning",
    "Data Modeling", "Power BI", "Tableau", "Python (Pandas/NumPy)", "ETL Pipelines", "Data Warehousing"
]

# Work experiences partitioned cleanly by role category to prevent disjointed timelines
MASTER_EXPERIENCE = {
    "Java Developer": [
        {
            "title": "Senior Software Engineer",
            "company": "Enterprise Tech Solutions",
            "dates": "2021 - Present",
            "bullets": [
                "Architected high-throughput microservices using Spring Boot, improving API processing efficiency by 40%.",
                "Engineered complex Unix Shell scripts to automate system cron-jobs, reducing batch processing latency.",
                "Designed and implemented secure RESTful endpoints handling thousands of concurrent live transactions daily."
            ]
        },
        {
            "title": "Software Developer",
            "company": "Global IT Corp",
            "dates": "2018 - 2021",
            "bullets": [
                "Developed responsive enterprise application backends in Java utilizing Hibernate JPA structures.",
                "Optimized heavy SQL queries and backend schema designs, boosting database retrieval times by 30%.",
                "Containerized core application modules using Docker and set up automated CI/CD deployment pipelines."
            ]
        }
    ],
    "Business Analyst": [
        {
            "title": "Senior Business Analyst",
            "company": "FinTech Innovations",
            "dates": "2022 - Present",
            "bullets": [
                "Facilitated structured requirements gathering workshops with cross-functional executive stakeholders.",
                "Authored detailed Business Requirement Documents (BRD) and Functional Requirement Documents (FRD).",
                "Managed the product backlog in JIRA, translating high-level business goals into actionable user stories."
            ]
        },
        {
            "title": "Business Systems Analyst",
            "company": "Core Consulting Group",
            "dates": "2019 - 2022",
            "bullets": [
                "Mapped sophisticated 'As-Is' and 'To-Be' business workflows utilizing standard UML data models.",
                "Coordinated User Acceptance Testing (UAT) execution workflows across distributed internal test teams.",
                "Bridged the technical communications gap between engineering groups and client operational leaders."
            ]
        }
    ],
    "Project Manager": [
        {
            "title": "Senior Project Manager",
            "company": "Nexus Enterprise Delivery",
            "dates": "2021 - Present",
            "bullets": [
                "Orchestrated complex end-to-end software development lifecycles (SDLC) for high-value client portfolios.",
                "Led Daily Standups, Sprint Planning, and Retrospective sessions within globally distributed Scrum frameworks.",
                "Maintained comprehensive project risk registers, consistently mitigating delivery bottlenecks ahead of milestones."
            ]
        }
    ],
    "Data Analyst": [
        {
            "title": "Lead Data Analyst",
            "company": "Insight Analytics Corp",
            "dates": "2022 - Present",
            "bullets": [
                "Engineered complex SQL analytics queries and data models to evaluate key operational metrics.",
                "Designed and launched automated corporate performance dashboards using Power BI and Tableau dashboards.",
                "Built customized python data pipelines to clean, aggregate, and transform messy unstructured datasets."
            ]
        }
    ]
}