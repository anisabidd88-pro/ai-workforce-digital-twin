from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import numpy as np
from enum import Enum

class MarketCondition(Enum):
    BOOMING = "booming"
    STABLE = "stable" 
    RECESSION = "recession"
    VOLATILE = "volatile"

@dataclass
class CompanyPolicy:
    remote_work_allowed: bool = True
    learning_budget: float = 1000
    promotion_frequency: int = 365  # days
    salary_increase_rate: float = 0.03

class Company:
    def __init__(
        self,
        name: str = "TechCorp",
        stability: float = 0.8,
        policies: CompanyPolicy = None,
        projects: List[str] = None
    ):
        self.name = name
        self.stability = stability
        self.policies = policies or CompanyPolicy()
        self.projects = projects or ["Project Alpha", "Project Beta"]
        self.financial_performance = 0.8
        self.culture_score = 0.7
        
        # Role growth potentials
        self.role_growth_potentials = {
            "individual_contributor": 0.6,
            "senior_contributor": 0.4,
            "manager": 0.3,
            "director": 0.2,
            "executive": 0.1
        }
    
    def calculate_growth_potential(self, role: str, level: int) -> float:
        """Calculate growth potential for a role/level"""
        base_potential = self.role_growth_potentials.get(role, 0.3)
        level_modifier = max(0, 1 - (level * 0.1))  # Higher levels have less growth
        company_modifier = self.financial_performance
        
        return base_potential * level_modifier * company_modifier
    
    def apply_policy_change(self, policy_type: str, new_value: Any):
        """Apply policy change and calculate impact"""
        if hasattr(self.policies, policy_type):
            setattr(self.policies, policy_type, new_value)
            
            # Update company metrics based on policy change
            if policy_type == "salary_increase_rate":
                self.financial_performance -= (new_value - 0.03) * 2
            elif policy_type == "learning_budget":
                self.culture_score += (new_value - 1000) / 5000

class LaborMarket:
    def __init__(self):
        self.conditions = MarketCondition.STABLE
        self.role_demand: Dict[str, float] = {}
        self.salary_benchmarks: Dict[str, float] = {
            "individual_contributor": 80000,
            "senior_contributor": 120000,
            "manager": 160000,
            "director": 220000,
            "executive": 350000
        }
        self.competitor_aggressiveness = 0.5
        self._update_interval = 30  # days
        self._last_update = 0
    
    def update(self, current_tick: int):
        """Update market conditions periodically"""
        if current_tick - self._last_update >= self._update_interval:
            self._simulate_market_dynamics()
            self._last_update = current_tick
    
    def _simulate_market_dynamics(self):
        """Simulate changing market conditions"""
        # Random market fluctuations
        market_shift = np.random.normal(0, 0.1)
        
        # Update conditions based on shift
        if market_shift > 0.15:
            self.conditions = MarketCondition.BOOMING
        elif market_shift < -0.15:
            self.conditions = MarketCondition.RECESSION
        else:
            self.conditions = MarketCondition.STABLE
        
        # Update role demands based on conditions
        condition_multipliers = {
            MarketCondition.BOOMING: 1.3,
            MarketCondition.STABLE: 1.0,
            MarketCondition.RECESSION: 0.7,
            MarketCondition.VOLATILE: 1.1
        }
        
        multiplier = condition_multipliers[self.conditions]
        
        for role in self.salary_benchmarks.keys():
            base_demand = 0.5  # Base demand level
            noise = np.random.normal(0, 0.05)
            self.role_demand[role] = max(0.1, min(1.0, base_demand * multiplier + noise))
            
            # Update salaries based on demand
            salary_change = (self.role_demand[role] - 0.5) * 0.1
            self.salary_benchmarks[role] *= (1 + salary_change)
    
    def get_market_health(self, role: str) -> float:
        """Get market health for specific role"""
        role_demand = self.role_demand.get(role, 0.5)
        condition_boost = {
            MarketCondition.BOOMING: 0.3,
            MarketCondition.STABLE: 0.0,
            MarketCondition.RECESSION: -0.3,
            MarketCondition.VOLATILE: 0.1
        }[self.conditions]
        
        return min(1.0, max(0.0, role_demand + condition_boost))
    
    def get_salary_competitiveness(self, role: str, current_salary: float) -> float:
        """Calculate how competitive current salary is (0-1)"""
        benchmark = self.salary_benchmarks.get(role, current_salary)
        if benchmark == 0:
            return 1.0
        
        ratio = current_salary / benchmark
        # Map ratio to 0-1 scale where 1.0 is perfectly competitive
        if ratio >= 1.0:
            return 1.0
        else:
            return max(0.0, ratio)  # Below benchmark is less competitive

class ProjectAllocator:
    def __init__(self, company: Company):
        self.company = company
        self.project_assignments: Dict[str, List[str]] = {}  # project -> agent_ids
        self.agent_projects: Dict[str, str] = {}  # agent_id -> project
    
    def assign_agent_to_project(self, agent_id: str, project: str):
        """Assign agent to a project"""
        if project not in self.project_assignments:
            self.project_assignments[project] = []
        
        # Remove from current project
        current_project = self.agent_projects.get(agent_id)
        if current_project and current_project in self.project_assignments:
            self.project_assignments[current_project].remove(agent_id)
        
        # Assign to new project
        self.project_assignments[project].append(agent_id)
        self.agent_projects[agent_id] = project
    
    def calculate_project_staffing_adequacy(self, project: str) -> float:
        """Calculate if project is adequately staffed (0-1)"""
        assigned_agents = self.project_assignments.get(project, [])
        # Simplified: assume 3-5 agents is ideal
        ideal_min, ideal_max = 3, 5
        actual = len(assigned_agents)
        
        if actual < ideal_min:
            return actual / ideal_min
        elif actual > ideal_max:
            return ideal_max / actual
        else:
            return 1.0