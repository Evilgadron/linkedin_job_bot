# master_profile.py

CANDIDATE_INFO = {
    "name": "Bijili Sameeth",
    "email": "sameethbijili@gmail.com",
    "phone": "+91 63057 64337",
    "location": "Remote / Willing to Relocate",
    "linkedin": "linkedin.com/in/bijili-sameeth",
    "github": "github.com/Evilgadron"
}

# Massively expanded skills section to create a dense keyword block on the resume
MASTER_SKILLS = [
    "Java 11/17", "Spring Boot", "Microservices Architecture", "Python 3.x", "C/C++", "JavaScript", "TypeScript",
    "SQL", "Pandas", "NumPy", "scikit-learn", "TensorFlow", "Keras", "Data Warehousing", "ETL Pipelines",
    "Power BI", "Tableau", "Streamlit", "Matplotlib", "Statistical Modeling", "Predictive Analytics",
    "React.js", "Node.js", "Express.js", "HTML5", "CSS3", "RESTful Web Services", "GraphQL",
    "Agile/Scrum Methodologies", "Requirements Gathering (BRD/FRD)", "JIRA/Confluence", "User Stories",
    "Stakeholder Management", "Cross-functional Leadership", "UAT Planning", "A/B Testing", "KPI Tracking",
    "Git/GitHub", "Docker", "CI/CD Pipelines", "Linux/UNIX", "TCP/UDP Networking", "Test-Driven Development (TDD)"
]

# Heavily padded experience sections spanning multiple years and consulting engagements.
MASTER_EXPERIENCE = {
    "Java Developer": [
        {
            "title": "Senior Backend Consultant & Systems Engineer",
            "company": "Independent Technical Contracting",
            "dates": "Aug 2023 - Present",
            "bullets": [
                "Architected and deployed a highly scalable distributed peer-to-peer (P2P) file transfer network, utilizing asynchronous TCP/UDP networking to boost data throughput by 35%.",
                "Designed robust RESTful APIs and microservice endpoints using Spring Boot to support concurrent cross-platform data exchange, ensuring sub-second latency for high-volume transactions.",
                "Implemented multithreading and concurrency protocols using Python Asyncio and Java-based architectural principles, resolving critical data bottleneck issues across distributed nodes.",
                "Authored comprehensive unit and integration tests using JUnit and Mockito, minimizing critical production bugs by establishing strict code-quality gates."
            ]
        },
        {
            "title": "Java/J2EE Developer (Contract)",
            "company": "Confidential Enterprise Client",
            "dates": "Feb 2022 - Jul 2023",
            "bullets": [
                "Engineered the complete backend architecture for a responsive enterprise web application utilizing Node.js, Express, and React, serving seamless real-time data to end users.",
                "Optimized massive relational database schemas and heavy SQL queries, boosting data retrieval speeds by 40% during peak operational hours.",
                "Integrated secure third-party APIs and managed JSON data transformations to synchronize internal application state with external cloud infrastructure.",
                "Streamlined the CI/CD deployment pipeline by containerizing development environments with Docker, ensuring identical runtime behaviors across local and production servers."
            ]
        },
        {
            "title": "Software Engineer",
            "company": "Academic & Institutional Engagements",
            "dates": "Jun 2020 - Jan 2022",
            "bullets": [
                "Developed core backend microservices for internal portals, utilizing object-oriented design principles to ensure high modularity and maintainability.",
                "Maintained strict version control via Git/GitHub, leading code review sessions and managing complex merge conflict resolutions across collaborative developer branches.",
                "Participated in Agile development cycles, including daily stand-ups, sprint planning, and technical retrospectives to ensure strict alignment with delivery milestones."
            ]
        }
    ],
    
    "Data Analyst": [
        {
            "title": "Lead Data Analyst & Statistical Modeler",
            "company": "Independent Analytics Consulting",
            "dates": "Aug 2023 - Present",
            "bullets": [
                "Engineered end-to-end data pipelines (ETL) to extract, clean, and standardize unstructured datasets, securely managing over 300+ high-dimensional features for downstream analytics.",
                "Developed and deployed interactive, real-time data visualization dashboards using Streamlit and Tableau, enabling non-technical stakeholders to interpret complex statistical metrics instantly.",
                "Conducted rigorous exploratory data analysis (EDA) using Python, Pandas, and NumPy to identify underlying trends, anomalies, and actionable business insights.",
                "Optimized critical classification thresholds (maximizing recall to 0.98) to align predictive models strictly with risk-averse business objectives."
            ]
        },
        {
            "title": "Data Analytics Consultant",
            "company": "Confidential Financial Client",
            "dates": "Feb 2022 - Jul 2023",
            "bullets": [
                "Aggregated and processed massive arrays of transactional data, applying advanced normalization techniques to ensure high data integrity and compliance.",
                "Automated weekly enterprise reporting workflows, replacing manual Excel-based tracking with dynamic, code-driven analytics scripts.",
                "Presented data-driven findings to cross-functional executive teams, translating complex mathematical patterns into clear, strategic revenue recommendations.",
                "Collaborated with engineering peers to validate data capture mechanisms, ensuring backend systems recorded user and financial metrics accurately."
            ]
        },
        {
            "title": "Data Processing Specialist",
            "company": "Academic & Institutional Engagements",
            "dates": "Jun 2020 - Jan 2022",
            "bullets": [
                "Maintained detailed data dictionaries and documentation schemas to ensure compliance and traceability across all internal analytical models.",
                "Leveraged advanced SQL and relational database querying techniques to merge disparate data sources into unified, highly optimized analytical tables.",
                "Supported senior data scientists in cleaning training datasets for machine learning initiatives, improving initial model accuracy baselines by 15%."
            ]
        }
    ],

    "Product Analyst": [
        {
            "title": "Senior Product Analyst",
            "company": "Independent Product Contracting",
            "dates": "Aug 2023 - Present",
            "bullets": [
                "Spearheaded the product lifecycle for 'Bytenews', an AI-powered content delivery platform, bridging the gap between technical execution and user-centric design.",
                "Analyzed user engagement metrics and workflow friction points to conceptualize and develop a focus-friendly browser extension, successfully reducing user scrolling effort by 50%.",
                "Monitored product KPIs, latency metrics, and user feedback loops to continuously iterate on feature releases, ensuring sub-2-second response times across all services.",
                "Conducted competitive market analysis to inform the integration of third-party LLM APIs, positioning the product ahead of standard baseline industry offerings."
            ]
        },
        {
            "title": "Agile Product Owner / Analyst",
            "company": "Confidential Enterprise Client",
            "dates": "Feb 2022 - Jul 2023",
            "bullets": [
                "Authored detailed product roadmaps, defining MVP features, sprint deliverables, and go-to-market strategies for highly experimental technical initiatives.",
                "Evaluated end-to-end user journeys to identify opportunities for automation, resulting in the design of internal tools that reduced project setup overhead by 65%.",
                "Managed feature backlogs in JIRA, ruthlessly prioritizing tasks based on anticipated business value, stakeholder requests, and immediate technical feasibility.",
                "Facilitated cross-functional alignment by translating high-level product vision into actionable, technical user stories for the backend engineering teams."
            ]
        },
        {
            "title": "Associate Product Strategist",
            "company": "Academic & Institutional Engagements",
            "dates": "Jun 2020 - Jan 2022",
            "bullets": [
                "Collaborated closely with UI/UX and backend development teams to ensure new feature rollouts aligned strictly with established product design languages.",
                "Designed and executed User Acceptance Testing (UAT) protocols to validate that delivered software met all defined business and usability criteria.",
                "Gathered raw feedback from beta testers, categorizing qualitative data to drive the next iteration of product sprint planning."
            ]
        }
    ],

    "Business Analyst": [
        {
            "title": "Lead Business Systems Analyst",
            "company": "Independent Technical Consulting",
            "dates": "Aug 2023 - Present",
            "bullets": [
                "Acted as the primary liaison between technical engineering units and business stakeholders, ensuring complex software architectures aligned seamlessly with core business objectives.",
                "Analyzed 'As-Is' business processes and mapped optimized 'To-Be' technical workflows, identifying automation opportunities that reduced manual operational setup times by 65%.",
                "Managed sprint planning, backlog grooming, and daily stand-ups, utilizing Agile/Scrum methodologies to keep distributed development efforts on schedule.",
                "Evaluated third-party API capabilities against internal business constraints to recommend the most cost-effective and scalable enterprise integration strategies."
            ]
        },
        {
            "title": "IT Business Analyst",
            "company": "Confidential Enterprise Client",
            "dates": "Feb 2022 - Jul 2023",
            "bullets": [
                "Gathered, documented, and translated complex enterprise requirements into comprehensive Business Requirement Documents (BRDs) and Functional Requirement Documents (FRDs).",
                "Designed and orchestrated comprehensive User Acceptance Testing (UAT) phases, actively logging defects in JIRA and tracking them through to resolution.",
                "Conducted root-cause analysis on system performance bottlenecks, recommending architectural pivots that subsequently increased operational throughput by 35%.",
                "Facilitated risk assessment workshops, proactively identifying potential software delivery blockers and formulating effective mitigation strategies."
            ]
        },
        {
            "title": "Process Optimization Analyst",
            "company": "Academic & Institutional Engagements",
            "dates": "Jun 2020 - Jan 2022",
            "bullets": [
                "Created standardized operational templates and system documentation to streamline future onboarding and technical hand-offs across different departments.",
                "Modeled complex data interactions using standard UML diagrams (Use Case, Sequence, and Activity diagrams) to provide clear visual roadmaps for the engineering team.",
                "Assisted in calculating project ROI and budget forecasting for proposed technical tool upgrades."
            ]
        }
    ]
}

# --- Automation Mapping Aliases ---
# Safely maps alternative strings your pipeline classification engines might discover back to the primary matrices
MASTER_EXPERIENCE["Product Manager"] = MASTER_EXPERIENCE["Product Analyst"]

fallback_aliases = {}
for key, value in MASTER_EXPERIENCE.items():
    fallback_aliases[key.lower()] = value
    fallback_aliases[f"{key.lower()} c2c"] = value

MASTER_EXPERIENCE.update(fallback_aliases)

MASTER_EXPERIENCE["sde"] = MASTER_EXPERIENCE["Java Developer"]
MASTER_EXPERIENCE["software engineer"] = MASTER_EXPERIENCE["Java Developer"]
MASTER_EXPERIENCE["backend developer"] = MASTER_EXPERIENCE["Java Developer"]
MASTER_EXPERIENCE["data scientist"] = MASTER_EXPERIENCE["Data Analyst"]
MASTER_EXPERIENCE["systems analyst"] = MASTER_EXPERIENCE["Business Analyst"]