import streamlit as st
import requests
import json
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time
import asyncio
import websockets
import threading
from datetime import datetime
from typing import Dict, List, Optional
import uuid

# Configuration
API_BASE_URL = "http://localhost:8000"
st.set_page_config(
    page_title="AI Workforce Digital Twin",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

class WorkforceDashboard:
    def __init__(self):
        self.simulation_id = None
        self.ws_connection = None
        self.metrics_data = {}
        self.agent_data = []
        self.network_data = {}
        
    def init_session_state(self):
        """Initialize session state variables"""
        if 'simulation_id' not in st.session_state:
            st.session_state.simulation_id = None
        if 'metrics_history' not in st.session_state:
            st.session_state.metrics_history = []
        if 'real_time_updates' not in st.session_state:
            st.session_state.real_time_updates = True
        if 'selected_scenario' not in st.session_state:
            st.session_state.selected_scenario = None
            
    def call_api(self, endpoint, method="GET", data=None):
        """Make API calls to backend"""
        try:
            url = f"{API_BASE_URL}{endpoint}"
            if method == "GET":
                response = requests.get(url)
            elif method == "POST":
                response = requests.post(url, json=data)
            elif method == "DELETE":
                response = requests.delete(url)
                
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API Error: {response.text}")
                return None
        except Exception as e:
            st.error(f"Connection error: {str(e)}")
            return None
    
    def create_simulation(self, config):
        """Create new simulation"""
        result = self.call_api("/simulation/create", "POST", config)
        if result:
            st.session_state.simulation_id = result['simulation_id']
            st.success(f"Created simulation: {result['simulation_id']}")
            return True
        return False
    
    def start_simulation(self):
        """Start simulation"""
        if st.session_state.simulation_id:
            result = self.call_api(f"/simulation/{st.session_state.simulation_id}/start", "POST")
            if result:
                st.success("Simulation started!")
                return True
        return False
    
    def get_simulation_status(self):
        """Get current simulation status"""
        if st.session_state.simulation_id:
            return self.call_api(f"/simulation/{st.session_state.simulation_id}/status")
        return None
    
    def get_agents(self, limit=100):
        """Get agent data"""
        if st.session_state.simulation_id:
            return self.call_api(f"/simulation/{st.session_state.simulation_id}/agents?limit={limit}")
        return None

# Initialize dashboard
dashboard = WorkforceDashboard()
dashboard.init_session_state()

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    .simulation-controls {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown('<h1 class="main-header">🧠 AI Workforce Digital Twin</h1>', unsafe_allow_html=True)

# Sidebar for simulation controls
with st.sidebar:
    st.markdown("### 🎮 Simulation Controls")
    
    # Simulation creation
    with st.expander("🚀 Create Simulation", expanded=True):
        company_name = st.text_input("Company Name", "TechCorp AI")
        initial_agents = st.slider("Initial Agents", 10, 500, 100)
        budget = st.number_input("Budget Constraint", 100000, 10000000, 1000000)
        
        if st.button("Create New Simulation", type="primary"):
            config = {
                "company_name": company_name,
                "initial_agents": initial_agents,
                "budget_constraint": budget
            }
            dashboard.create_simulation(config)
    
    # Simulation management
    if st.session_state.simulation_id:
        st.markdown(f"**Active Simulation:** `{st.session_state.simulation_id[:8]}...`")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("▶️ Start", use_container_width=True):
                dashboard.start_simulation()
        with col2:
            if st.button("⏹️ Stop", use_container_width=True):
                dashboard.call_api(f"/simulation/{st.session_state.simulation_id}/stop", "POST")
        
        if st.button("🗑️ Delete Simulation", type="secondary"):
            dashboard.call_api(f"/simulation/{st.session_state.simulation_id}", "DELETE")
            st.session_state.simulation_id = None
            st.rerun()
    
    # Real-time controls
    st.markdown("### 📊 Display Options")
    st.session_state.real_time_updates = st.checkbox("Live Updates", value=True)
    refresh_rate = st.slider("Refresh Rate (seconds)", 1, 10, 3)

# Main dashboard layout
if st.session_state.simulation_id:
    # Get current status
    status = dashboard.get_simulation_status()
    
    if status:
        # Key metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Active Agents",
                f"{status['active_agents']}",
                delta=None
            )
        
        with col2:
            attrition = status['metrics']['attrition_rate'][-1] if status['metrics']['attrition_rate'] else 0
            st.metric(
                "Attrition Risk",
                f"{attrition:.1%}",
                delta=f"{(attrition - 0.15):.1%}" if attrition else None
            )
        
        with col3:
            productivity = status['metrics']['productivity'][-1] if status['metrics']['productivity'] else 0
            st.metric(
                "Productivity",
                f"{productivity:.1%}",
                delta=f"{(productivity - 0.7):.1%}" if productivity else None
            )
        
        with col4:
            st.metric(
                "Simulation Day",
                f"{status['current_tick']}",
                delta=None
            )
        
        # Main tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📈 Live Dashboard", 
            "👥 Workforce Analytics", 
            "🎯 Policy Lab", 
            "🌐 Network Intelligence",
            "🤖 AI Recommendations"
        ])
        
        with tab1:
            # Real-time metrics charts
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 📊 Performance Metrics")
                
                if status['metrics']['attrition_rate'] and status['metrics']['productivity']:
                    fig = make_subplots(specs=[[{"secondary_y": True}]])
                    
                    # Add attrition rate
                    fig.add_trace(
                        go.Scatter(
                            y=status['metrics']['attrition_rate'],
                            name="Attrition Risk",
                            line=dict(color='red', width=2)
                        ),
                        secondary_y=False
                    )
                    
                    # Add productivity
                    fig.add_trace(
                        go.Scatter(
                            y=status['metrics']['productivity'],
                            name="Productivity",
                            line=dict(color='green', width=2)
                        ),
                        secondary_y=True
                    )
                    
                    fig.update_layout(
                        height=300,
                        showlegend=True,
                        margin=dict(l=20, r=20, t=30, b=20)
                    )
                    
                    fig.update_yaxes(title_text="Attrition Risk", secondary_y=False)
                    fig.update_yaxes(title_text="Productivity", secondary_y=True)
                    
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### 🎯 Knowledge Risk & Stability")
                
                if status['metrics']['knowledge_risk']:
                    fig = go.Figure()
                    
                    fig.add_trace(go.Scatter(
                        y=status['metrics']['knowledge_risk'],
                        name="Knowledge Risk",
                        line=dict(color='orange', width=2)
                    ))
                    
                    # Add company stability line
                    fig.add_trace(go.Scatter(
                        y=[status['company_stability']] * len(status['metrics']['knowledge_risk']),
                        name="Company Stability",
                        line=dict(color='blue', width=2, dash='dash')
                    ))
                    
                    fig.update_layout(
                        height=300,
                        showlegend=True,
                        margin=dict(l=20, r=20, t=30, b=20)
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
            
            # Market conditions
            col1, col2, col3 = st.columns(3)
            
            with col1:
                market_cond = status['market_conditions']
                color_map = {
                    'booming': 'green',
                    'stable': 'blue', 
                    'recession': 'red',
                    'volatile': 'orange'
                }
                
                st.markdown(f"#### 🌍 Market Conditions")
                st.markdown(f"""
                <div style='text-align: center; padding: 1rem; background-color: {color_map.get(market_cond, 'gray')}20; border-radius: 10px;'>
                    <h3 style='color: {color_map.get(market_cond, 'gray')}; margin: 0;'>{market_cond.upper()}</h3>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("#### 🏢 Company Health")
                stability = status['company_stability']
                health_color = 'green' if stability > 0.7 else 'orange' if stability > 0.4 else 'red'
                
                st.markdown(f"""
                <div style='text-align: center; padding: 1rem;'>
                    <h3 style='color: {health_color}; margin: 0;'>{stability:.0%}</h3>
                    <p style='margin: 0;'>Stability Score</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                # Quick interventions
                st.markdown("#### ⚡ Quick Actions")
                
                if st.button("💰 Salary Boost", use_container_width=True):
                    result = dashboard.call_api(
                        f"/simulation/{st.session_state.simulation_id}/intervene",
                        "POST",
                        {"policy": "increase_salaries", "strength": 0.7}
                    )
                    if result:
                        st.success("Salary intervention applied!")
                
                if st.button("🎓 Training Investment", use_container_width=True):
                    result = dashboard.call_api(
                        f"/simulation/{st.session_state.simulation_id}/intervene", 
                        "POST",
                        {"policy": "enhance_training", "strength": 0.5}
                    )
                    if result:
                        st.success("Training intervention applied!")
        
        with tab2:
            # Workforce analytics
            st.markdown("#### 👥 Workforce Composition")
            
            agents_data = dashboard.get_agents(limit=200)
            if agents_data and 'agents' in agents_data:
                df = pd.DataFrame(agents_data['agents'])
                
                if not df.empty:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Role distribution
                        role_counts = df['role'].value_counts()
                        fig = px.pie(
                            values=role_counts.values,
                            names=role_counts.index,
                            title="Role Distribution"
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    with col2:
                        # Engagement vs Performance scatter
                        fig = px.scatter(
                            df, 
                            x='engagement', 
                            y='performance',
                            color='attrition_risk',
                            size='salary',
                            hover_data=['role', 'level'],
                            title="Engagement vs Performance"
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    # Personality distribution
                    st.markdown("#### 🧠 Personality Distribution (OCEAN)")
                    
                    # Extract personality traits
                    traits = ['openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism']
                    trait_data = []
                    
                    for agent in agents_data['agents']:
                        for trait in traits:
                            trait_data.append({
                                'trait': trait,
                                'value': agent['personality'][trait],
                                'agent_id': agent['id'][:8]
                            })
                    
                    trait_df = pd.DataFrame(trait_data)
                    
                    fig = px.box(
                        trait_df,
                        x='trait',
                        y='value',
                        title="Personality Traits Distribution"
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            # Policy laboratory
            st.markdown("#### 🧪 Policy Experiment Lab")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("##### 🎯 Policy Interventions")
                
                policies = [
                    ("increase_salaries", "💰 Salary Increase"),
                    ("improve_benefits", "🏥 Benefits Improvement"), 
                    ("enhance_training", "🎓 Training Enhancement"),
                    ("promote_employees", "📈 Promotion Opportunities"),
                    ("hire_externally", "🌐 External Hiring"),
                    ("reduce_workload", "⚖️ Workload Reduction")
                ]
                
                selected_policies = []
                
                for policy_id, policy_name in policies:
                    strength = st.slider(
                        policy_name,
                        0.0, 1.0, 0.5,
                        key=f"policy_{policy_id}"
                    )
                    if strength > 0:
                        selected_policies.append({
                            "policy": policy_id,
                            "strength": strength
                        })
                
                if st.button("🚀 Apply Policies", type="primary"):
                    for policy in selected_policies:
                        result = dashboard.call_api(
                            f"/simulation/{st.session_state.simulation_id}/intervene",
                            "POST",
                            policy
                        )
                        if result:
                            st.success(f"Applied {policy['policy']} at strength {policy['strength']}")
            
            with col2:
                st.markdown("##### 📋 Scenario Builder")
                
                scenario_name = st.text_input("Scenario Name", "Test Scenario")
                duration = st.slider("Duration (days)", 30, 365, 90)
                
                if st.button("💾 Save & Run Scenario"):
                    scenario = {
                        "name": scenario_name,
                        "interventions": selected_policies,
                        "duration_days": duration
                    }
                    
                    result = dashboard.call_api(
                        f"/simulation/{st.session_state.simulation_id}/scenario",
                        "POST", 
                        scenario
                    )
                    
                    if result:
                        st.success(f"Scenario '{scenario_name}' started!")
                        st.json(result)
        
        with tab4:
            # Network intelligence
            st.markdown("#### 🌐 Organizational Network Analysis")
            
            if st.button("🔄 Analyze Network"):
                network_data = dashboard.call_api(
                    f"/simulation/{st.session_state.simulation_id}/analytics/network"
                )
                
                if network_data:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("##### 📊 Network Metrics")
                        
                        metrics = network_data['network_metrics']
                        
                        st.metric("Knowledge Risk", f"{metrics['knowledge_risk']:.3f}")
                        st.metric("Network Connectivity", f"{metrics['connectivity']:.3f}")
                        st.metric("Vulnerability", f"{metrics['vulnerability']:.3f}")
                        st.metric("Communities", metrics['communities'])
                    
                    with col2:
                        st.markdown("##### 🔥 Critical Agents")
                        
                        critical_agents = network_data['critical_agents']
                        for agent in critical_agents[:5]:  # Top 5
                            with st.expander(f"Agent {agent['agent_id']} - Risk: {agent['risk_score']:.3f}"):
                                st.write(f"**Critical Skills:** {', '.join(agent['critical_skills'])}")
                                st.write(f"**Replacement Difficulty:** {agent['replacement_difficulty']:.3f}")
                                st.write(f"**Social Impact:** {agent['social_impact']:.3f}")
            
            # Network visualization placeholder
            st.markdown("##### 🕸️ Network Visualization")
            st.info("""
            **Network Graph Visualization** 
            - Nodes represent employees
            - Edge thickness shows connection strength  
            - Color indicates community membership
            - Size shows influence/centrality
            *[Interactive network graph would be implemented with vis.js or similar]*
            """)
        
        with tab5:
            # AI recommendations
            st.markdown("#### 🤖 AI Policy Recommendations")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("🎯 Get AI Recommendations", type="primary"):
                    recommendations = dashboard.call_api(
                        f"/simulation/{st.session_state.simulation_id}/analytics/optimization"
                    )
                    
                    if recommendations:
                        st.session_state.recommendations = recommendations
            
            with col2:
                if st.button("🧠 Train AI Model", type="secondary"):
                    result = dashboard.call_api(
                        f"/simulation/{st.session_state.simulation_id}/train",
                        "POST"
                    )
                    if result:
                        st.success("AI model training started!")
            
            if hasattr(st.session_state, 'recommendations'):
                recs = st.session_state.recommendations
                
                st.markdown("##### 📋 Recommended Policies")
                
                for policy in recs['recommended_policies']:
                    with st.expander(f"🎯 {policy['policy'].replace('_', ' ').title()} (Strength: {policy['strength']:.2f})"):
                        st.write(f"**Expected Impact:**")
                        
                        effects = policy['expected_impact']
                        for outcome, effect in effects.items():
                            if hasattr(effect, 'ate'):
                                arrow = "📈" if effect.ate > 0 else "📉"
                                st.write(f"{arrow} {outcome}: {effect.ate:.3f} (confidence: {effect.confidence:.1%})")
                
                st.markdown("##### 📊 Recommendation Details")
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Overall Confidence", f"{recs['overall_confidence']:.1%}")
                
                with col2:
                    risk_count = len(recs['risk_factors'])
                    st.metric("Risk Factors", risk_count, delta=None)
                
                st.write(f"**AI Assessment:** {recs['recommendation']}")
                
                if recs['risk_factors']:
                    st.warning(f"⚠️ Risk factors detected: {', '.join(recs['risk_factors'])}")
    
    # Auto-refresh
    if st.session_state.real_time_updates:
        time.sleep(refresh_rate)
        st.rerun()

else:
    # Welcome screen when no simulation is active
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        ## 🚀 Welcome to AI Workforce Digital Twin
        
        This advanced simulation platform enables you to:
        
        - **Model** your workforce as intelligent AI agents
        - **Simulate** various business scenarios and policy changes  
        - **Optimize** workforce strategies with reinforcement learning
        - **Predict** attrition, productivity, and knowledge risks
        - **Visualize** organizational networks and social dynamics
        
        ### 🎯 Get Started
        
        1. Use the sidebar to create your first simulation
        2. Configure your company parameters and workforce size
        3. Start the simulation and explore different tabs
        4. Apply policies and see real-time impacts
        5. Use AI recommendations for optimal strategies
        
        ### 🔬 Advanced Features
        
        - **BDI + OCEAN Agent Architecture** - psychologically realistic employees
        - **Constrained Multi-Objective RL** - AI-driven policy optimization  
        - **Causal Inference** - predict policy impacts before implementation
        - **Network Intelligence** - analyze social and knowledge networks
        - **Real-time Dashboard** - live metrics and interactive visualizations
        """)
    
    with col2:
        st.markdown("""
        ### 📈 Example Metrics Tracked
        
        🎯 **Attrition Risk**  
        📊 **Productivity**  
        🧠 **Knowledge Risk**  
        🌐 **Network Connectivity**  
        💰 **Cost Efficiency**  
        🎭 **Employee Engagement**  
        🏢 **Company Stability**  
        🌍 **Market Conditions**
        
        ### 🛠️ Technical Stack
        
        - **Backend**: FastAPI + WebSockets
        - **AI/ML**: PyTorch + Stable-Baselines3  
        - **Simulation**: Custom Agent-Based Modeling
        - **Frontend**: Streamlit + Plotly
        - **Analytics**: NetworkX + CausalML
        """)
    
    # Quick start examples
    st.markdown("---")
    st.markdown("### 🚀 Quick Start Templates")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🏢 Tech Startup", use_container_width=True):
            config = {
                "company_name": "Tech Startup Inc",
                "initial_agents": 50,
                "budget_constraint": 500000
            }
            dashboard.create_simulation(config)
            st.rerun()
    
    with col2:
        if st.button("🏛️ Enterprise Corp", use_container_width=True):
            config = {
                "company_name": "Enterprise Corporation", 
                "initial_agents": 300,
                "budget_constraint": 5000000
            }
            dashboard.create_simulation(config)
            st.rerun()
    
    with col3:
        if st.button("🔬 Research Lab", use_container_width=True):
            config = {
                "company_name": "AI Research Lab",
                "initial_agents": 80,
                "budget_constraint": 800000
            }
            dashboard.create_simulation(config)
            st.rerun()

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>"
    "🧠 AI Workforce Digital Twin v2.0 | "
    "Built with Streamlit + FastAPI + PyTorch"
    "</div>", 
    unsafe_allow_html=True
)