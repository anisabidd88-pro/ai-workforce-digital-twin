import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import gym
from gym import spaces

class PolicyAction(Enum):
    INCREASE_SALARIES = "increase_salaries"
    IMPROVE_BENEFITS = "improve_benefits"
    ENHANCE_TRAINING = "enhance_training"
    PROMOTE_EMPLOYEES = "promote_employees"
    HIRE_EXTERNALLY = "hire_externally"
    REDUCE_WORKLOAD = "reduce_workload"

@dataclass
class RewardComponents:
    attrition_cost: float = 0.0
    productivity_gain: float = 0.0
    diversity_score: float = 0.0
    training_cost: float = 0.0
    hiring_cost: float = 0.0
    salary_cost: float = 0.0
    constraint_violation: float = 0.0

class WorkforceEnv(gym.Env):
    def __init__(self, simulation_engine, budget_constraint: float = 1000000):
        super().__init__()
        self.simulation = simulation_engine
        self.budget_constraint = budget_constraint
        
        # Action space: continuous values for each policy lever
        self.action_space = spaces.Box(
            low=0.0, high=1.0, shape=(len(PolicyAction),), dtype=np.float32
        )
        
        # State space: workforce metrics
        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(8,), dtype=np.float32  # attrition, productivity, diversity, etc.
        )
        
        self.current_budget = budget_constraint
        
    def get_state(self) -> np.ndarray:
        metrics = self.simulation.metrics
        if not metrics['attrition_rate']:
            return np.zeros(8, dtype=np.float32)
            
        latest = {
            'attrition': metrics['attrition_rate'][-1],
            'productivity': metrics['productivity'][-1],
            'diversity': metrics.get('diversity_index', [0.5])[-1],
            'knowledge_risk': metrics['knowledge_risk'][-1],
            'engagement': np.mean([agent.engagement for agent in self.simulation.agents.values()]) if self.simulation.agents else 0.5,
            'budget_utilization': 1 - (self.current_budget / self.budget_constraint),
            'skill_gap': self._calculate_skill_gap(),
            'market_pressure': self.simulation.labor_market.competitor_aggressiveness
        }
        
        return np.array(list(latest.values()), dtype=np.float32)
    
    def _calculate_skill_gap(self) -> float:
        """Calculate skill gap between current and required skills"""
        if not self.simulation.agents:
            return 0.0
        # Simplified: assume ideal skill level is 0.8
        avg_skill = np.mean([np.mean(list(agent.skills.values())) for agent in self.simulation.agents.values()])
        return max(0, 0.8 - avg_skill)
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        # Apply policies based on action values
        policy_costs = self._apply_policies(action)
        
        # Run simulation for one tick
        self.simulation.run_tick()
        
        # Calculate reward
        reward, reward_info = self._calculate_reward(policy_costs)
        
        # Check constraints
        done = self.current_budget <= 0
        
        return self.get_state(), reward, done, reward_info
    
    def _apply_policies(self, action: np.ndarray) -> Dict[PolicyAction, float]:
        """Apply policies and return costs"""
        policies = list(PolicyAction)
        costs = {}
        
        for i, policy_action in enumerate(policies):
            action_strength = action[i]
            cost = 0.0
            
            if policy_action == PolicyAction.INCREASE_SALARIES:
                cost = self._apply_salary_increases(action_strength)
            elif policy_action == PolicyAction.IMPROVE_BENEFITS:
                cost = self._apply_benefit_improvements(action_strength)
            elif policy_action == PolicyAction.ENHANCE_TRAINING:
                cost = self._apply_training_enhancement(action_strength)
            elif policy_action == PolicyAction.PROMOTE_EMPLOYEES:
                cost = self._apply_promotions(action_strength)
            elif policy_action == PolicyAction.HIRE_EXTERNALLY:
                cost = self._apply_external_hiring(action_strength)
            elif policy_action == PolicyAction.REDUCE_WORKLOAD:
                cost = self._apply_workload_reduction(action_strength)
            
            costs[policy_action] = cost
            self.current_budget -= cost
        
        return costs
    
    def _apply_salary_increases(self, strength: float) -> float:
        """Apply salary increases and return cost"""
        increase_rate = 0.05 * strength  # Up to 5% increase
        total_cost = 0
        
        for agent in self.simulation.agents.values():
            increase = agent.salary * increase_rate
            agent.salary += increase
            total_cost += increase
            agent.engagement += 0.1 * strength  # Boost engagement
        
        return total_cost
    
    def _apply_benefit_improvements(self, strength: float) -> float:
        """Improve benefits and return cost"""
        cost_per_employee = 2000 * strength
        for agent in self.simulation.agents.values():
            agent.engagement += 0.05 * strength
        
        return cost_per_employee * len(self.simulation.agents)
    
    def _calculate_reward(self, policy_costs: Dict) -> Tuple[float, RewardComponents]:
        """Calculate multi-objective reward with constraints"""
        components = RewardComponents()
        
        # Attrition cost (negative reward for attrition)
        prev_agent_count = len(self.simulation.agents) + len([e for e in self.simulation.clock.get_events(self.simulation.clock.current_tick) 
                                                            if e.type == 'agent_attrition'])
        current_count = len(self.simulation.agents)
        attrition_count = prev_agent_count - current_count
        components.attrition_cost = -attrition_count * 50000  # Cost per attrition
        
        # Productivity gain
        if self.simulation.metrics['productivity']:
            productivity = self.simulation.metrics['productivity'][-1]
            components.productivity_gain = productivity * 100000
        
        # Diversity reward
        diversity = self._calculate_diversity()
        components.diversity_score = diversity * 50000
        
        # Cost penalties
        components.salary_cost = -sum(cost for action, cost in policy_costs.items() 
                                    if action == PolicyAction.INCREASE_SALARIES)
        components.training_cost = -sum(cost for action, cost in policy_costs.items() 
                                      if action == PolicyAction.ENHANCE_TRAINING)
        
        # Constraint violation
        if self.current_budget < 0:
            components.constraint_violation = -abs(self.current_budget) * 10
        
        # Weighted sum for final reward
        weights = {
            'attrition_cost': 1.0,
            'productivity_gain': 0.8,
            'diversity_score': 0.6,
            'salary_cost': 0.3,
            'training_cost': 0.2,
            'constraint_violation': 5.0
        }
        
        total_reward = sum(getattr(components, field) * weight 
                         for field, weight in weights.items() 
                         if hasattr(components, field))
        
        return total_reward, components
    
    def _calculate_diversity(self) -> float:
        """Calculate diversity score (simplified)"""
        if not self.simulation.agents:
            return 0.5
        
        # Use personality diversity as proxy
        personalities = [agent.bdi.personality for agent in self.simulation.agents.values()]
        trait_diversities = []
        
        for trait in ['openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism']:
            trait_values = [getattr(p, trait) for p in personalities]
            diversity = np.std(trait_values)  # Higher std = more diversity
            trait_diversities.append(diversity)
        
        return np.mean(trait_diversities)

class ConstrainedPolicyNetwork(nn.Module):
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 128):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
            nn.Sigmoid()  # Output actions in [0,1]
        )
        
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.network(state)

class ConstrainedPPO:
    def __init__(self, env: WorkforceEnv, learning_rate: float = 3e-4):
        self.env = env
        self.state_dim = env.observation_space.shape[0]
        self.action_dim = env.action_space.shape[0]
        
        self.policy_net = ConstrainedPolicyNetwork(self.state_dim, self.action_dim)
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=learning_rate)
        
        # Constrained RL parameters
        self.cost_limit = env.budget_constraint * 0.1  # Max cost per step
        self.epochs = 10
        
    def select_action(self, state: np.ndarray) -> np.ndarray:
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        with torch.no_grad():
            action = self.policy_net(state_tensor)
        return action.squeeze(0).numpy()
    
    def update(self, states: List[np.ndarray], actions: List[np.ndarray], 
               rewards: List[float], costs: List[float]):
        """Update policy with cost constraints"""
        states_t = torch.FloatTensor(states)
        actions_t = torch.FloatTensor(actions)
        rewards_t = torch.FloatTensor(rewards)
        costs_t = torch.FloatTensor(costs)
        
        # Normal PPO loss
        old_probs = self.policy_net(states_t).detach()
        new_probs = self.policy_net(states_t)
        
        ratio = new_probs / old_probs
        surrogate_loss = torch.min(
            ratio * rewards_t,
            torch.clamp(ratio, 0.8, 1.2) * rewards_t
        )
        
        # Cost constraint
        cost_penalty = torch.relu(costs_t - self.cost_limit).mean()
        
        # Combined loss
        total_loss = -surrogate_loss.mean() + 10.0 * cost_penalty
        
        self.optimizer.zero_grad()
        total_loss.backward()
        self.optimizer.step()
        
        return total_loss.item()

class WorkforceOptimizer:
    def __init__(self, simulation_engine):
        self.simulation = simulation_engine
        self.env = WorkforceEnv(simulation_engine)
        self.agent = ConstrainedPPO(self.env)
        
        self.training_history = {
            'rewards': [],
            'costs': [],
            'constraint_violations': []
        }
    
    def train(self, episodes: int = 1000):
        print("Training constrained multi-objective RL optimizer...")
        
        for episode in range(episodes):
            state = self.env.reset()
            episode_rewards = []
            episode_costs = []
            
            done = False
            while not done:
                action = self.agent.select_action(state)
                next_state, reward, done, info = self.env.step(action)
                
                episode_rewards.append(reward)
                episode_costs.append(sum(info.values()))
                
                state = next_state
            
            # Update policy
            if len(episode_rewards) > 0:
                avg_reward = np.mean(episode_rewards)
                avg_cost = np.mean(episode_costs)
                
                self.training_history['rewards'].append(avg_reward)
                self.training_history['costs'].append(avg_cost)
                
                if episode % 100 == 0:
                    print(f"Episode {episode}, Avg Reward: {avg_reward:.2f}, Avg Cost: {avg_cost:.2f}")
    
    def get_optimal_policy(self, current_state: np.ndarray = None) -> Dict[PolicyAction, float]:
        """Get optimal policy recommendations for current state"""
        if current_state is None:
            current_state = self.env.get_state()
        
        action = self.agent.select_action(current_state)
        
        policy_recommendations = {}
        policies = list(PolicyAction)
        
        for i, policy_action in enumerate(policies):
            policy_recommendations[policy_action] = float(action[i])
        
        return policy_recommendations