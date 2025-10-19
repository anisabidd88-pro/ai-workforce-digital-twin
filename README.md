# 🧠 AI Workforce Digital Twin

> **Next-Generation Workforce Simulation & Strategic Planning Platform**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**AI Workforce Digital Twin** is an advanced simulation platform that models your organization as intelligent AI agents with realistic behaviors, enabling data-driven workforce strategy, policy optimization, and risk assessment through multi-agent simulation and reinforcement learning.

---

## 🚀 Key Features

### 🤖 Intelligent Agent Modeling
- **BDI + OCEAN Architecture**: Belief-Desire-Intention cognitive models with personality traits
- **Realistic Behaviors**: Promotion seeking, attrition, mobility, social influence
- **Psychological Realism**: Agents with unique personalities, motivations, and decision-making

### 🎯 Advanced AI/ML Capabilities
- **Constrained Multi-Objective RL**: Optimize workforce policies under budget constraints
- **Causal Inference**: Predict policy impacts before implementation using Double ML
- **Network Intelligence**: Analyze social and knowledge networks for risk assessment
- **Live Market Data**: Integrate real-time labor market data from BLS, LinkedIn, and more

### 📊 Interactive Simulation Environment
- **Real-time Dashboard**: Streamlit-based interface with live metrics
- **Scenario Testing**: Test policies, economic shifts, and organizational changes
- **Visual Analytics**: Network graphs, performance trends, risk heatmaps
- **AI Recommendations**: Get optimized policy suggestions from reinforcement learning

### 🌐 Enterprise-Ready Architecture
- **RESTful API**: FastAPI backend with OpenAPI documentation
- **WebSocket Support**: Real-time updates for dashboards
- **Modular Design**: Extensible components for custom implementations
- **Production Ready**: Configuration management, logging, monitoring

---

## 🏗️ Architecture Overview
AI Workforce Digital Twin/
├── 🧠 core/ # Simulation Engine
│ ├── engine.py # Main orchestrator (Clock, Event System)
│ ├── agent.py # BaseAgent with BDI+OCEAN architecture
│ └── environment.py # Company, LaborMarket, ProjectAllocator
├── 🤖 analytics/ # AI/ML Core
│ ├── rl_optimizer.py # Constrained Multi-Objective RL
│ ├── causal_model.py # Causal Inference for policy impact
│ └── network_analyzer.py # Social & Knowledge Graph analysis
├── 🌐 api/ # FastAPI backend
│ ├── main.py # App & endpoints
│ └── websockets.py # Real-time dashboard comms
├── 📊 dashboard/ # Streamlit interface
│ ├── app.py # Main dashboard
│ └── components/ # Interactive components
├── 📡 data/ # Data & Connectors
│ ├── connectors.py # Live feeds (BLS, LinkedIn)
│ └── models.py # All Pydantic models
├── ⚙️ config.yaml # Configuration
└── 📋 requirements.txt # Dependencies

 


## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- 4GB+ RAM recommended for large simulations

### Installation

1. **Clone the repository**
    
   git clone https://github.com/anisabidd88-pro/ai-workforce-digital-twin.git
   cd ai-workforce-digital-twin
Create virtual environment

 
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
Install dependencies

 
pip install -r requirements.txt
Configure environment (optional)

 
# For live market data, set API keys
export BLS_API_KEY="your_bls_key"
export LINKEDIN_CLIENT_ID="your_client_id"
export LINKEDIN_CLIENT_SECRET="your_secret"
Running the Application
Start the Backend API

 
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
API docs available at: http://localhost:8000/docs

Start the Dashboard (in new terminal)

 
streamlit run dashboard/app.py
Dashboard available at: http://localhost:8501

Open your browser to http://localhost:8501 and start simulating!

🎮 Usage Guide
Creating Your First Simulation
Configure Simulation

Set company name and initial workforce size

Define budget constraints and simulation parameters

Click "Create New Simulation"

Start Simulation

Monitor real-time metrics: attrition risk, productivity, knowledge risk

Watch agent behaviors and organizational dynamics unfold

Apply Interventions

Test salary increases, training programs, promotions

Use AI recommendations for optimal policy mixes

Compare scenario outcomes

Advanced Features
🤖 AI Policy Optimization
# Get AI-generated policy recommendations
from analytics.rl_optimizer import WorkforceOptimizer

optimizer = WorkforceOptimizer(simulation_engine)
recommendations = optimizer.get_optimal_policy()
🔍 Causal Impact Analysis
# Predict policy impacts before implementation
from analytics.causal_model import PolicyImpactAnalyzer

analyzer = PolicyImpactAnalyzer(simulation_engine)
impact = analyzer.analyze_policy_impact({
    "salary_increase": 0.1,
    "training_investment": 0.5
})
🌐 Network Intelligence
# Analyze organizational network risks
from analytics.network_analyzer import NetworkAnalyzer

analyzer = NetworkAnalyzer()
metrics = analyzer.analyze_organization(agents)
critical_agents = analyzer.identify_critical_agents(agents)
📊 Example Scenarios
Economic Downturn Simulation
20% budget cuts

Hiring freeze implementation

Market condition: recession

Monitor attrition and productivity impacts

Rapid Growth Scenario
10% monthly hiring rate

Accelerated promotion cycles

Market condition: booming

Track culture and integration challenges

Merger & Acquisition
Combine two simulated companies

Model culture clash probabilities

Identify duplicate role attrition

Optimize integration strategy

🔧 Configuration
Modify config.yaml to customize:

 simulation:
  default:
    initial_agents: 200
    budget_constraint: 5000000
    
reinforcement_learning:
  constraints:
    attrition_weight: 2.0    # Importance of reducing attrition
    productivity_weight: 1.5 # Importance of maintaining productivity
    
data_connectors:
  bls:
    enabled: true           # Use real BLS data
    cache_ttl: 3600        # Cache for 1 hour
🧪 API Examples
Create Simulation
 
curl -X POST "http://localhost:8000/simulation/create" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "TechCorp AI",
    "initial_agents": 100,
    "budget_constraint": 1000000
  }'
Apply Policy Intervention
 
curl -X POST "http://localhost:8000/simulation/{id}/intervene" \
  -H "Content-Type: application/json" \
  -d '{
    "policy": "increase_salaries", 
    "strength": 0.7
  }'
Get AI Recommendations
 
curl -X GET "http://localhost:8000/simulation/{id}/analytics/optimization"
🏭 Production Deployment
Docker Deployment
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000 8501

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
Kubernetes Helm Chart
 # values.yaml
replicaCount: 3
resources:
  requests:
    memory: "1Gi"
    cpu: "500m"
  limits:
    memory: "2Gi" 
    cpu: "1000m"
📈 Performance Characteristics
Scenario Size	Memory Usage	Simulation Speed	Recommended Hardware
100 agents	~500 MB	10x real-time	2 CPU, 2 GB RAM
1,000 agents	~2 GB	2x real-time	4 CPU, 8 GB RAM
10,000 agents	~8 GB	0.5x real-time	8 CPU, 16 GB RAM
🔬 Research Foundation
This platform integrates cutting-edge research in:

Agent-Based Modeling (Epstein & Axtell, 1996)

BDI Architecture (Rao & Georgeff, 1995)

OCEAN Personality Model (Goldberg, 1990)

Double Machine Learning (Chernozhukov et al., 2018)

Constrained Reinforcement Learning (Achiam et al., 2017)

🤝 Contributing
We welcome contributions! Please see our Contributing Guidelines for details.

Fork the repository

Create a feature branch (git checkout -b feature/amazing-feature)

Commit your changes (git commit -m 'Add amazing feature')

Push to the branch (git push origin feature/amazing-feature)

Open a Pull Request

📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

🆘 Support
📚 Documentation

🐛 Issue Tracker

💬 Discussions

📧 Email Support

🙏 Acknowledgments
Built with FastAPI and Streamlit

ML components powered by PyTorch and scikit-learn

Network analysis with NetworkX


Icons by Twemoji
