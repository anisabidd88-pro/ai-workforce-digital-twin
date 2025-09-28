import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Dict, List

class ScenarioControls:
    def __init__(self, dashboard):
        self.dashboard = dashboard
    
    def render_scenario_builder(self):
        """Render interactive scenario builder"""
        st.markdown("### 🎯 Scenario Configuration")
        
        # Policy levers
        policies = {
            "salary_increase": {"name": "💰 Salary Increase", "min": 0, "max": 0.2, "default": 0.05},
            "training_budget": {"name": "🎓 Training Budget", "min": 0, "max": 5000, "default": 1000},
            "remote_work": {"name": "🏠 Remote Work Policy", "min": 0, "max": 1, "default": 0.5},
            "promotion_rate": {"name": "📈 Promotion Rate", "min": 0, "max": 0.1, "default": 0.03},
            "hiring_freeze": {"name": "❄️ Hiring Freeze", "min": 0, "max": 1, "default": 0},
            "workload_adjustment": {"name": "⚖️ Workload Adjustment", "min": -0.3, "max": 0.3, "default": 0}
        }
        
        scenario_settings = {}
        
        for policy_id, policy_config in policies.items():
            scenario_settings[policy_id] = st.slider(
                policy_config["name"],
                policy_config["min"],
                policy_config["max"], 
                policy_config["default"],
                key=f"scenario_{policy_id}"
            )
        
        # Scenario duration and name
        col1, col2 = st.columns(2)
        with col1:
            scenario_name = st.text_input("Scenario Name", "Optimization Scenario")
        with col2:
            duration = st.slider("Duration (days)", 30, 365, 180)
        
        # Impact prediction
        if st.button("🔮 Predict Impact"):
            self.show_impact_prediction(scenario_settings)
        
        # Execute scenario
        if st.button("🚀 Execute Scenario", type="primary"):
            self.execute_scenario(scenario_name, scenario_settings, duration)
    
    def show_impact_prediction(self, settings: Dict):
        """Show predicted impact of scenario"""
        st.markdown("### 📊 Predicted Impact")
        
        # Mock impact prediction (would integrate with causal model)
        impacts = {
            "Attrition Risk": max(0, 0.15 - settings.get("salary_increase", 0) * 0.5),
            "Productivity": min(1, 0.7 + settings.get("training_budget", 0) / 5000),
            "Employee Engagement": min(1, 0.6 + settings.get("remote_work", 0) * 0.3),
            "Cost Impact": settings.get("salary_increase", 0) * 1000000 - settings.get("hiring_freeze", 0) * 200000
        }
        
        # Impact gauges
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            delta = (impacts["Attrition Risk"] - 0.15) / 0.15
            st.metric("Attrition Risk", f"{impacts['Attrition Risk']:.1%}", f"{delta:+.1%}")
        
        with col2:
            delta = (impacts["Productivity"] - 0.7) / 0.7
            st.metric("Productivity", f"{impacts['Productivity']:.1%}", f"{delta:+.1%}")
        
        with col3:
            delta = (impacts["Employee Engagement"] - 0.6) / 0.6
            st.metric("Engagement", f"{impacts['Employee Engagement']:.1%}", f"{delta:+.1%}")
        
        with col4:
            st.metric("Cost Impact", f"${impacts['Cost Impact']:,.0f}")
    
    def execute_scenario(self, name: str, settings: Dict, duration: int):
        """Execute the configured scenario"""
        # Convert settings to policy interventions
        interventions = []
        
        policy_mapping = {
            "salary_increase": "increase_salaries",
            "training_budget": "enhance_training", 
            "remote_work": "improve_benefits",
            "promotion_rate": "promote_employees"
        }
        
        for setting_key, setting_value in settings.items():
            if setting_key in policy_mapping and setting_value > 0:
                # Normalize values to 0-1 range for API
                strength = min(1.0, setting_value / 0.1)  # Simple normalization
                interventions.append({
                    "policy": policy_mapping[setting_key],
                    "strength": strength
                })
        
        # Execute via API
        if interventions and self.dashboard.session_state.simulation_id:
            scenario = {
                "name": name,
                "interventions": interventions,
                "duration_days": duration
            }
            
            result = self.dashboard.call_api(
                f"/simulation/{self.dashboard.session_state.simulation_id}/scenario",
                "POST",
                scenario
            )
            
            if result:
                st.success(f"Scenario '{name}' executed successfully!")
                st.json(result)