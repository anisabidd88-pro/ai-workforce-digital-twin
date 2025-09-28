from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from enum import Enum
import asyncio
import uuid
import json
import logging
from datetime import datetime

# Import core components
from core.engine import SimulationEngine, SimulationEvent
from core.agent import BaseAgent, Personality
from core.environment import Company, LaborMarket, CompanyPolicy
from analytics.rl_optimizer import WorkforceOptimizer, PolicyAction
from analytics.causal_model import PolicyImpactAnalyzer
from analytics.network_analyzer import NetworkAnalyzer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Workforce Digital Twin API",
    description="Real-time workforce simulation and optimization engine",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
class SimulationManager:
    def __init__(self):
        self.active_simulations: Dict[str, SimulationEngine] = {}
        self.optimizers: Dict[str, WorkforceOptimizer] = {}
        self.analyzers: Dict[str, PolicyImpactAnalyzer] = {}
        self.network_analyzers: Dict[str, NetworkAnalyzer] = {}
        
sim_manager = SimulationManager()

# Pydantic models for API
class SimulationConfig(BaseModel):
    company_name: str = "TechCorp"
    initial_agents: int = Field(100, ge=10, le=1000)
    simulation_speed: float = Field(1.0, ge=0.1, le=10.0)
    budget_constraint: float = Field(1000000, ge=100000, le=10000000)

class PolicyIntervention(BaseModel):
    policy: PolicyAction
    strength: float = Field(0.5, ge=0.0, le=1.0)

class ScenarioRequest(BaseModel):
    name: str
    interventions: List[PolicyIntervention]
    duration_days: int = Field(365, ge=30, le=1095)

class AgentCreationRequest(BaseModel):
    role: str = "individual_contributor"
    level: int = Field(1, ge=1, le=10)
    salary: float = Field(50000, ge=30000, le=300000)
    personality: Optional[Dict[str, float]] = None

@app.get("/")
async def root():
    return {
        "message": "AI Workforce Digital Twin API",
        "version": "2.0.0",
        "status": "operational"
    }

@app.post("/simulation/create")
async def create_simulation(config: SimulationConfig):
    """Create a new workforce simulation"""
    try:
        simulation_id = str(uuid.uuid4())
        
        # Initialize company and market
        company = Company(
            name=config.company_name,
            policies=CompanyPolicy()
        )
        
        labor_market = LaborMarket()
        
        # Create simulation engine
        simulation = SimulationEngine(company, labor_market)
        
        # Generate initial workforce
        for i in range(config.initial_agents):
            agent = BaseAgent(
                role=np.random.choice(["individual_contributor", "senior_contributor", "manager"]),
                level=np.random.randint(1, 6),
                salary=np.random.normal(80000, 20000),
                personality=Personality.random()
            )
            simulation.add_agent(agent)
        
        # Initialize analytics components
        optimizer = WorkforceOptimizer(simulation)
        impact_analyzer = PolicyImpactAnalyzer(simulation)
        network_analyzer = NetworkAnalyzer()
        
        # Store in manager
        sim_manager.active_simulations[simulation_id] = simulation
        sim_manager.optimizers[simulation_id] = optimizer
        sim_manager.analyzers[simulation_id] = impact_analyzer
        sim_manager.network_analyzers[simulation_id] = network_analyzer
        
        logger.info(f"Created simulation {simulation_id} with {config.initial_agents} agents")
        
        return {
            "simulation_id": simulation_id,
            "status": "created",
            "initial_agents": config.initial_agents,
            "company": config.company_name
        }
        
    except Exception as e:
        logger.error(f"Error creating simulation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Simulation creation failed: {str(e)}")

@app.post("/simulation/{simulation_id}/start")
async def start_simulation(simulation_id: str, background_tasks: BackgroundTasks):
    """Start a simulation"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    
    if simulation.running:
        raise HTTPException(status_code=400, detail="Simulation already running")
    
    # Start simulation in background
    background_tasks.add_task(simulation.run)
    
    return {
        "simulation_id": simulation_id,
        "status": "started",
        "current_tick": simulation.clock.current_tick
    }

@app.post("/simulation/{simulation_id}/stop")
async def stop_simulation(simulation_id: str):
    """Stop a simulation"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    simulation.stop()
    
    return {
        "simulation_id": simulation_id,
        "status": "stopped",
        "final_tick": simulation.clock.current_tick
    }

@app.get("/simulation/{simulation_id}/status")
async def get_simulation_status(simulation_id: str):
    """Get current simulation status and metrics"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    
    return {
        "simulation_id": simulation_id,
        "running": simulation.running,
        "current_tick": simulation.clock.current_tick,
        "active_agents": len(simulation.agents),
        "metrics": simulation.metrics,
        "company_stability": simulation.company.stability,
        "market_conditions": simulation.labor_market.conditions.value
    }

@app.get("/simulation/{simulation_id}/agents")
async def get_agents(simulation_id: str, limit: int = 50):
    """Get agent data with pagination"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    agents_data = []
    
    for i, (agent_id, agent) in enumerate(list(simulation.agents.items())[:limit]):
        agents_data.append({
            "id": agent_id,
            "role": agent.role,
            "level": agent.level,
            "salary": agent.salary,
            "engagement": agent.engagement,
            "performance": agent.performance,
            "tenure": agent.tenure,
            "attrition_risk": agent.calculate_attrition_risk(simulation.company, simulation.labor_market),
            "personality": {
                "openness": agent.bdi.personality.openness,
                "conscientiousness": agent.bdi.personality.conscientiousness,
                "extraversion": agent.bdi.personality.extraversion,
                "agreeableness": agent.bdi.personality.agreeableness,
                "neuroticism": agent.bdi.personality.neuroticism
            }
        })
    
    return {
        "agents": agents_data,
        "total_agents": len(simulation.agents),
        "returned": len(agents_data)
    }

@app.post("/simulation/{simulation_id}/intervene")
async def apply_policy_intervention(
    simulation_id: str, 
    intervention: PolicyIntervention
):
    """Apply a policy intervention to the simulation"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    impact_analyzer = sim_manager.analyzers[simulation_id]
    
    try:
        # Analyze impact before applying
        impact_analysis = impact_analyzer.analyze_policy_impact({
            intervention.policy.value: intervention.strength
        })
        
        # Apply intervention based on policy type
        if intervention.policy == PolicyAction.INCREASE_SALARIES:
            simulation.company.policies.salary_increase_rate = 0.03 + (0.07 * intervention.strength)
        elif intervention.policy == PolicyAction.IMPROVE_BENEFITS:
            simulation.company.policies.learning_budget = 1000 + (4000 * intervention.strength)
        elif intervention.policy == PolicyAction.ENHANCE_TRAINING:
            # Apply training boost to agents
            for agent in simulation.agents.values():
                agent.engagement += 0.1 * intervention.strength
                agent.performance = min(1.0, agent.performance + 0.05 * intervention.strength)
        
        return {
            "intervention": intervention.policy.value,
            "strength": intervention.strength,
            "impact_analysis": impact_analysis,
            "applied_at_tick": simulation.clock.current_tick
        }
        
    except Exception as e:
        logger.error(f"Error applying intervention: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Intervention failed: {str(e)}")

@app.post("/simulation/{simulation_id}/scenario")
async def run_scenario(simulation_id: str, scenario: ScenarioRequest):
    """Run a specific scenario with multiple interventions"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    impact_analyzer = sim_manager.analyzers[simulation_id]
    
    # Analyze combined impact
    interventions_dict = {interv.policy.value: interv.strength for interv in scenario.interventions}
    impact_analysis = impact_analyzer.analyze_policy_impact(interventions_dict)
    
    # Store scenario for execution
    scenario_id = str(uuid.uuid4())
    
    return {
        "scenario_id": scenario_id,
        "name": scenario.name,
        "interventions": len(scenario.interventions),
        "duration_days": scenario.duration_days,
        "impact_analysis": impact_analysis,
        "estimated_effectiveness": impact_analysis['overall_impact_score']
    }

@app.get("/simulation/{simulation_id}/analytics/network")
async def get_network_analytics(simulation_id: str):
    """Get social and knowledge network analysis"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    simulation = sim_manager.active_simulations[simulation_id]
    network_analyzer = sim_manager.network_analyzers[simulation_id]
    
    try:
        metrics = network_analyzer.analyze_organization(simulation.agents)
        critical_agents = network_analyzer.identify_critical_agents(simulation.agents)
        
        return {
            "network_metrics": {
                "knowledge_risk": metrics.knowledge_risk,
                "connectivity": metrics.connectivity,
                "vulnerability": metrics.vulnerability,
                "communities": len(set(metrics.communities.values()))
            },
            "critical_agents": [
                {
                    "agent_id": ca.agent_id,
                    "risk_score": ca.risk_score,
                    "critical_skills": ca.critical_skills,
                    "replacement_difficulty": ca.replacement_difficulty,
                    "social_impact": ca.social_impact
                }
                for ca in critical_agents
            ],
            "centrality_top_5": dict(sorted(metrics.centrality.items(), 
                                         key=lambda x: x[1], reverse=True)[:5])
        }
        
    except Exception as e:
        logger.error(f"Network analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Network analysis failed: {str(e)}")

@app.get("/simulation/{simulation_id}/analytics/optimization")
async def get_optimization_recommendations(simulation_id: str):
    """Get AI-generated policy recommendations"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    optimizer = sim_manager.optimizers[simulation_id]
    impact_analyzer = sim_manager.analyzers[simulation_id]
    
    try:
        # Get optimal policy from RL
        current_state = optimizer.env.get_state()
        optimal_policy = optimizer.get_optimal_policy(current_state)
        
        # Analyze impact of recommended policy
        impact_analysis = impact_analyzer.analyze_policy_impact(
            {k.value: v for k, v in optimal_policy.items()}
        )
        
        return {
            "recommended_policies": [
                {
                    "policy": policy.value,
                    "strength": strength,
                    "expected_impact": impact_analysis['policy_effects'].get(policy.value, {})
                }
                for policy, strength in optimal_policy.items()
                if strength > 0.1  # Only show meaningful recommendations
            ],
            "overall_confidence": impact_analysis['confidence'],
            "risk_factors": impact_analysis['risk_factors'],
            "recommendation": impact_analysis['recommendation']
        }
        
    except Exception as e:
        logger.error(f"Optimization error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")

@app.post("/simulation/{simulation_id}/train")
async def train_optimization_model(simulation_id: str, background_tasks: BackgroundTasks):
    """Train the RL optimization model"""
    if simulation_id not in sim_manager.optimizers:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    optimizer = sim_manager.optimizers[simulation_id]
    
    # Train in background
    background_tasks.add_task(optimizer.train, 500)  # 500 episodes
    
    return {
        "simulation_id": simulation_id,
        "status": "training_started",
        "estimated_duration": "2-5 minutes"
    }

@app.get("/simulation/{simulation_id}/training-status")
async def get_training_status(simulation_id: str):
    """Get RL model training status"""
    if simulation_id not in sim_manager.optimizers:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    optimizer = sim_manager.optimizers[simulation_id]
    
    return {
        "training_history": {
            "episodes_completed": len(optimizer.training_history['rewards']),
            "latest_reward": optimizer.training_history['rewards'][-1] if optimizer.training_history['rewards'] else 0,
            "latest_cost": optimizer.training_history['costs'][-1] if optimizer.training_history['costs'] else 0
        }
    }

@app.delete("/simulation/{simulation_id}")
async def delete_simulation(simulation_id: str):
    """Delete a simulation and free resources"""
    if simulation_id not in sim_manager.active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    
    # Stop simulation if running
    simulation = sim_manager.active_simulations[simulation_id]
    if simulation.running:
        simulation.stop()
    
    # Clean up resources
    del sim_manager.active_simulations[simulation_id]
    del sim_manager.optimizers[simulation_id]
    del sim_manager.analyzers[simulation_id]
    del sim_manager.network_analyzers[simulation_id]
    
    logger.info(f"Deleted simulation {simulation_id}")
    
    return {
        "simulation_id": simulation_id,
        "status": "deleted"
    }

@app.get("/simulations")
async def list_simulations():
    """List all active simulations"""
    return {
        "active_simulations": [
            {
                "simulation_id": sim_id,
                "company": sim.company.name,
                "agent_count": len(sim.agents),
                "running": sim.running,
                "current_tick": sim.clock.current_tick
            }
            for sim_id, sim in sim_manager.active_simulations.items()
        ],
        "total_simulations": len(sim_manager.active_simulations)
    }

# Import numpy for random agent generation
import numpy as np

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)