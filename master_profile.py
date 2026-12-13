# master_profile.py

CANDIDATE_INFO = {
    "name": "Abhimanyu Chaudhari", #[cite: 14, 15]
    "email": "abhimanyuchaudhari16@gmail.com", #[cite: 14]
    "phone": "(201) 349-7552", #[cite: 14]
    "location": "Newark, NJ", #[cite: 14, 15]
    "open_to_relocate": "yes", #[cite: 15]
    "work_authorization": "F1 Stem", #[cite: 15]
    "availability": "immediate", #[cite: 15]
    "total_experience": "3+ years", #[cite: 15]
    "linkedin": "https://www.linkedin.com/in/abhimanyu-chaudhari16?utm_source=share_via&utm_content=profile&utm_medium=member_android", #[cite: 15]
    "representation": {
        "contact": "Quinn@jpitstaffing.com", #[cite: 15]
        "phone": "+1 5716265445" #[cite: 15]
    },
    "professional_summary": (
        "Investment banking analyst and quantitative developer with experience spanning financial modeling, equity research, valuation, "
        "algorithmic trading, and full-stack data engineering. Track record executing live IB transactions, building production-grade ML systems, "
        "and founding a data analytics consulting firm. Brings an unusual combination of deep finance fundamentals and advanced technical "
        "capabilities comfortable running a DCF, building a RAG pipeline, and deploying live trading infrastructure in the same week. "
        "Intellectually curious, highly driven, and effective across both quantitative and client-facing contexts." #[cite: 14]
    )
}

# --- EXPANDED SKILLS MATRICES ---
MASTER_SKILLS = {
    "Finance": [
        "Financial modeling", "DCF", "comparable company analysis", "precedent transactions", 
        "equity research", "earnings analysis", "investment thesis", "capital structure", 
        "credit analysis", "scenario modeling", "capital markets" #[cite: 14]
    ],
    "Programming & Engineering": [
        "Python (advanced)", "SQL", "C++", "R", "JavaScript", "TypeScript", "Next.js", 
        "React", "FastAPI", "PostgreSQL", "Docker", "Git", "GCP", "DuckDB", "WebSocket", "Kafka" #[cite: 14]
    ],
    "AI & ML": [
        "scikit-learn", "PyTorch", "XGBoost", "LightGBM", "TensorFlow", "LSTM", "Isolation Forest", 
        "SHAP", "LangChain", "FAISS", "ChromaDB", "OpenAI APIs", "Groq", "RAG pipelines", 
        "stacking ensembles", "feature engineering" #[cite: 14]
    ],
    "Tools & Professional": [
        "Excel (advanced)", "PowerPoint", "Bloomberg", "Google Analytics", "Argus Enterprise (advancing)", 
        "Client presentations", "investment memos", "cross-functional collaboration", 
        "entrepreneurship", "team leadership" #[cite: 14]
    ]
}

# --- EXPANDED EDUCATION ---
EDUCATION = [
    {
        "degree": "M.S., Management-FinTech", #[cite: 14]
        "institution": "New Jersey Institute of Technology", #[cite: 14, 15]
        "dates": "Sep 2023-Dec 2024", #[cite: 14]
        "gpa": "3.7/4.0", #[cite: 14, 15]
        "coursework": "Advanced Financial Data Analysis, Advanced Corporate Finance, Financial Markets & Institutions, Data Mining, Risk Management" #[cite: 14]
    },
    {
        "degree": "B.E., Mechanical Engineering", #[cite: 14, 15]
        "institution": "Govt. College of Engineering, Aurangabad", #[cite: 14]
        "dates": "Aug 2019-Jul 2023", #[cite: 14]
        "gpa": "4.0/4.0 | Top-Ranked Graduate", #[cite: 14]
        "coursework": "Strong foundation in mathematics, statistics, numerical methods, and engineering problem-solving" #[cite: 15]
    }
]

# --- CERTIFICATIONS ---
CERTIFICATIONS = [
#    "CFA Level 1 candidate (November 2026)" #[cite: 14]
]

# --- NEW: COMPREHENSIVE RESEARCH & TECHNICAL PROJECTS ---
FEATURED_PROJECTS = [
    {
        "title": "Quant Hedge Fund - NSE Futures Market-Making & Stat Arb", #[cite: 14]
        "bullets": [
            "Solo-built systematic trading fund on GCP targeting NSE stock futures; developed Avellaneda-Stoikov market-making engine", #[cite: 14]
            "Built statistical arbitrage pipeline across 48+ cointegrated pairs (walk-forward OOS validated), and OFI microstructure signals using Python, DuckDB, WebSocket infrastructure, and 7-cron automated operational system" #[cite: 14]
        ]
    },
    {
        "title": "NexEx - Crypto Exchange with ML Surveillance", #[cite: 14, 15]
        "bullets": [
            "Built live limit-order-book exchange streaming 10 crypto pairs from Binance US via WebSocket; implemented price-time priority matching engine", #[cite: 14]
            "Implemented market-making bot, order-flow ML monitoring, spoofing/layering detection, FastAPI backend, PostgreSQL, and React dashboard" #[cite: 14]
        ]
    },
    {
        "title": "FraudSense - Real-Time Fraud Detection Pipeline", #[cite: 14]
        "bullets": [
            "Built stacking ensemble (XGBoost, Isolation Forest, LSTM, logistic regression meta-learner) on 590K IEEE-CIS transactions", #[cite: 14]
            "Engineered 100+ fraud features, designed Kafka-based real-time scoring pipeline, achieved 0.94 AUC with full SHAP explainability" #[cite: 14]
        ]
    },
    {
        "title": "DocIntel - Document Intelligence API", #[cite: 14, 15]
        "bullets": [
            "Production-grade RAG pipeline for PDF upload and natural-language querying with page-level citations", #[cite: 14]
            "Built using ChromaDB, ONNX MiniLM embeddings, Llama 3.3, FastAPI, and React; demonstrates full-stack AI engineering capabilities across document intelligence applications" #[cite: 14]
        ]
    },
    {
        "title": "StokPred - Stock Price Prediction Platform", #[cite: 14]
        "bullets": [
            "Full-stack ML forecasting application for short-term and long-term stock trend prediction using Python, financial time-series analysis, machine learning models, and React frontend", #[cite: 14]
            "Combined finance domain knowledge with production software engineering to bridge ML forecasting with real-world investment decision support" #[cite: 14]
        ]
    }
]

# --- DETAILED EXPERIENCE BLOCKS ---
MASTER_EXPERIENCE = {
    "Investment Banking Analyst": [
        {
            "title": "Investment Banking Analyst", #[cite: 14, 15]
            "company": "KCC Capital Partners", #[cite: 14, 15]
            "location": "Newark, NJ", #[cite: 14, 15]
            "dates": "Oct 2025-Present", #[cite: 14]
            "bullets": [
                "Build and maintain integrated financial models across income statement, balance sheet, and cash flow statements; conduct DCF, comparable company, and precedent transaction analyses across 8+ live deals totaling $400M+", #[cite: 14]
                "Write investment research reports, management presentations, and marketing materials translating complex financial data into compelling narratives for senior bankers and clients; present valuation recommendations directly to senior stakeholders", #[cite: 14]
                "Analyze quarterly financial performance and earnings drivers; identify key value drivers, risks, and revenue quality indicators that inform valuation and deal positioning across equity and credit structures", #[cite: 14]
                "Leverage Python, SQL, and LLM APIs to accelerate research, automate analytical workflows, and generate differentiated insights from complex financial datasets" #[cite: 14]
            ]
        }
    ],
    "ML Engineer": [
        {
            "title": "ML Engineer (Intern)", #[cite: 14]
            "company": "Lamar Health", #[cite: 14, 15]
            "location": "Newark, NJ", #[cite: 14, 15]
            "dates": "May 2025 - Sep 2025", #[cite: 14]
            "bullets": [
                "Built end-to-end RAG pipeline using OpenAI APIs, LangChain, and FAISS to convert unstructured healthcare documents into structured, queryable data; full-stack design including document chunking, vector embedding, and semantic retrieval over large clinical text corpora", #[cite: 14]
                "Integrated Google Gemini backend for predictive processing, reducing manual review time by 70%; owned incident triage and post-deployment validation, improving data consistency and system uptime across production environments" #[cite: 14]
            ]
        }
    ],
    "Software Engineer": [
        {
            "title": "Software Engineer", #[cite: 14, 15]
            "company": "Build City", #[cite: 14, 15]
            "location": "New York, NY", #[cite: 14, 15]
            "dates": "May 2024-Apr 2025", #[cite: 14]
            "bullets": [
                "Built and maintained production software systems processing 10M+ daily financial events; designed real-time monitoring and anomaly detection infrastructure evaluating engineering decisions and cost tradeoffs affecting software margins and R&D spend", #[cite: 14]
                "Built internal analytics dashboards and data visualization tools using Next.js and TypeScript; developed ETL pipelines and scalable backend architecture maintaining data integrity across high-throughput production systems" #[cite: 14]
            ]
        }
    ],
    "Quantitative Developer": [
        {
            "title": "Quantitative Developer", #[cite: 14]
            "company": "Prithvi Capital Management LLC", #[cite: 14]
            "location": "Mumbai, India (Remote)", #[cite: 14]
            "dates": "Aug 2023-Mar 2024", #[cite: 14]
            "bullets": [
                "Built Numba-accelerated backtesting architecture and live algorithmic trading strategies on NSE equity futures and options; developed ML signal models using scikit-learn and PyTorch for regime detection, feature engineering, and alpha generation across time-series financial data", #[cite: 14]
                "Constructed GCP-based F&O data pipelines using Python and SQL to collect and organize large-scale tick and OHLCV datasets; applied Avellaneda-Stoikov market-making framework and statistical arbitrage across live derivatives positions" #[cite: 14]
            ]
        }
    ],
    "Research Analyst": [
        {
            "title": "Research Analyst Intern", #[cite: 14]
            "company": "CFA Institute", #[cite: 14]
            "location": "New York, NY (Hybrid)", #[cite: 14]
            "dates": "Sep 2023-Dec 2023", #[cite: 14]
            "bullets": [
                "Conducted in-depth equity research on Mastercard Inc., focusing on financial performance, competitive positioning, and industry trends; developed DCF and comparable company models to establish target prices and investment recommendations", #[cite: 14]
                "Evaluated key financial metrics and ESG factors to strengthen valuation analysis; produced structured investment research reports communicating findings to senior professionals" #[cite: 14]
            ]
        }
    ],
    "Finance Intern": [
        {
            "title": "Finance Intern", #[cite: 14]
            "company": "MBA HUB", #[cite: 14]
            "location": "Remote", #[cite: 14]
            "dates": "Jul 2022-Aug 2022", #[cite: 14]
            "bullets": [
                "Conducted comprehensive market research on investment portfolios using data analytics for trend identification; analyzed historical exchange-rate data and improved forecasting accuracy by 60%", #[cite: 14]
                "Applied Python and Excel for stock data analysis, identifying 15 trading opportunities within a month across equity markets" #[cite: 14]
            ]
        }
    ],
    "Co-Founder": [
        {
            "title": "Co-Founder", #[cite: 14]
            "company": "CEO's Maps Consultancy Services", #[cite: 14]
            "location": "Remote", #[cite: 14]
            "dates": "Jan 2022-Jun 2022", #[cite: 14]
            "bullets": [
                "Co-founded and led a data analytics and machine learning consulting firm; managed a team of 10 analysts and ML contributors, improved team productivity by 30% through agile methodologies and continuous integration practices", #[cite: 14]
                "Directed sales data analysis using Python and SQL for client engagements; delivered data-driven insights and ML solutions across client projects developing strong entrepreneurial, leadership, and business development capabilities" #[cite: 14]
            ]
        }
    ]
}

# --- AUTOMATION MAPPING ALIASES ---
MASTER_EXPERIENCE["Data Analyst"] = MASTER_EXPERIENCE["ML Engineer"] #[cite: 15]
MASTER_EXPERIENCE["Technical Analyst"] = MASTER_EXPERIENCE["ML Engineer"] #[cite: 15]
MASTER_EXPERIENCE["Financial Analyst"] = MASTER_EXPERIENCE["Investment Banking Analyst"] #[cite: 15]
MASTER_EXPERIENCE["Backend Developer"] = MASTER_EXPERIENCE["Software Engineer"] #[cite: 15]
MASTER_EXPERIENCE["AI Engineer"] = MASTER_EXPERIENCE["Software Engineer"] #[cite: 15]
MASTER_EXPERIENCE["Quantitative Analyst"] = MASTER_EXPERIENCE["Quantitative Developer"] #[cite: 15]

ROLE_ALIASES = {
    "financial data analyst": "Financial Analyst",
    "finance analyst": "Financial Analyst",
    "python developer": "Software Engineer",
    "backend engineer": "Backend Developer",
    "backend developer": "Backend Developer",
    "ai engineer": "AI Engineer",
    "ai/ml engineer": "AI Engineer",
    "quantitative analyst": "Quantitative Developer",
    "technical analyst": "Data Analyst",
    "full stack developer": "Software Engineer",
    "ml engineer": "Data Analyst",
}

fallback_aliases = {} #[cite: 15]
for key, value in MASTER_EXPERIENCE.items(): #[cite: 15]
    fallback_aliases[key.lower()] = value #[cite: 15]
    fallback_aliases[f"{key.lower()} c2c"] = value #[cite: 15]

MASTER_EXPERIENCE.update(fallback_aliases) #[cite: 15]
