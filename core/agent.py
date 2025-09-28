from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import numpy as np
from pydantic import BaseModel
import uuid

class Desire(Enum):
    CAREER_GROWTH = "career_growth"
    WORK_LIFE_BALANCE = "work_life_balance"
    HIGH_COMPENSATION = "high_compensation"
    JOB_SECURITY = "job_security"
    SOCIAL_IMPACT = "social_impact"

class Intention(Enum):
    SEEK_PROMOTION = "seek_promotion"
    SEEK_NEW_ROLE = "seek_new_role"
    MAINTAIN_STATUS = "maintain_status"
    SEEK_EXTERNAL_OPPORTUNITY = "seek_external"

@dataclass
class BDIModel:
    """Belief-Desire-Intention cognitive architecture"""
    beliefs: Dict[str, float]  # Beliefs about environment
    desires: Dict[Desire, float]  # Strength of desires
    intentions: List[Intention]  # Current intentions
    personality: 'Personality'  # OCEAN personality traits

@dataclass
class Personality:
    """OCEAN personality model"""
    openness: float  # 0-1: curious vs cautious
    conscientiousness: float  # 0-1: organized vs careless
    extraversion: float  # 0-1: outgoing vs reserved
    agreeableness: float  # 0-1: friendly vs analytical
    neuroticism: float  # 0-1: sensitive vs secure
    
    @classmethod
    def random(cls):
        return cls(
            openness=np.random.random(),
            conscientiousness=np.random.random(),
            extraversion=np.random.random(),
            agreeableness=np.random.random(),
            neuroticism=np.random.random()
        )

class BaseAgent:
    def __init__(
        self,
        agent_id: str = None,
        role: str = "individual_contributor",
        level: int = 1,
        salary: float = 50000,
        skills: Dict[str, float] = None,
        personality: Personality = None,
        social_influence: float = 0.5
    ):
        self.agent_id = agent_id or str(uuid.uuid4())
        self.role = role
        self.level = level
        self.salary = salary
        self.skills = skills or {"technical": 0.7, "communication": 0.5, "leadership": 0.3}
        self.bdi = BDIModel(
            beliefs={},
            desires={
                Desire.CAREER_GROWTH: 0.7,
                Desire.WORK_LIFE_BALANCE: 0.6,
                Desire.HIGH_COMPENSATION: 0.8,
                Desire.JOB_SECURITY: 0.5
            },
            intentions=[Intention.MAINTAIN_STATUS],
            personality=personality or Personality.random()
        )
        self.social_influence = social_influence
        self.knowledge_capital = np.random.random()  # Unique knowledge value
        self.attrition_reason = None
        self.performance = 0.8
        self.engagement = 0.7
        self.tenure = 0
        
        # Social connections
        self.connections: List[str] = []
    
    def update_beliefs(self, company: 'Company', labor_market: 'LaborMarket', current_tick: int):
        """Update agent's beliefs about environment"""
        market_health = labor_market.get_market_health(self.role)
        internal_growth = company.calculate_growth_potential(self.role, self.level)
        
        self.bdi.beliefs = {
            "market_opportunity": market_health,
            "internal_growth_potential": internal_growth,
            "company_stability": company.stability,
            "compensation_competitiveness": labor_market.get_salary_competitiveness(self.role, self.salary)
        }
    
    def form_intentions(self):
        """Form intentions based on beliefs and desires"""
        self.bdi.intentions = []
        
        # Career growth intention
        if (self.bdi.beliefs.get("internal_growth_potential", 0) > 0.7 and 
            self.bdi.desires[Desire.CAREER_GROWTH] > 0.6):
            self.bdi.intentions.append(Intention.SEEK_PROMOTION)
        
        # External opportunity intention
        if (self.bdi.beliefs.get("market_opportunity", 0) > 0.8 and 
            self.bdi.beliefs.get("compensation_competitiveness", 0) < 0.6):
            self.bdi.intentions.append(Intention.SEEK_EXTERNAL_OPPORTUNITY)
    
    def calculate_attrition_risk(self, company: 'Company', labor_market: 'LaborMarket') -> float:
        """Calculate probability of attrition"""
        base_risk = 0.1
        
        # Personality factors (neuroticism increases risk)
        personality_factor = self.bdi.personality.neuroticism * 0.3
        
        # Market factors
        market_factor = self.bdi.beliefs.get("market_opportunity", 0) * 0.4
        
        # Engagement factor
        engagement_factor = (1 - self.engagement) * 0.3
        
        return min(0.95, base_risk + personality_factor + market_factor + engagement_factor)
    
    def should_attrit(self, company: 'Company', labor_market: 'LaborMarket') -> bool:
        """Determine if agent should leave the company"""
        attrition_risk = self.calculate_attrition_risk(company, labor_market)
        
        if np.random.random() < attrition_risk:
            # Determine reason based on strongest desires
            strongest_desire = max(self.bdi.desires.items(), key=lambda x: x[1])
            self.attrition_reason = f"seeking_{strongest_desire[0].value}"
            return True
        return False
    
    def calculate_productivity(self) -> float:
        """Calculate current productivity level"""
        base_performance = self.performance
        engagement_impact = self.engagement * 0.5
        tenure_impact = min(self.tenure / 365, 1.0) * 0.3
        
        # Conscientiousness boosts performance
        personality_boost = self.bdi.personality.conscientiousness * 0.2
        
        return base_performance + engagement_impact + tenure_impact + personality_boost
    
    def decide(self, company: 'Company', labor_market: 'LaborMarket', current_tick: int):
        """Main decision-making function"""
        self.tenure += 1
        
        # Update beliefs based on current state
        self.update_beliefs(company, labor_market, current_tick)
        
        # Form new intentions
        self.form_intentions()
        
        # Update engagement based on belief fulfillment
        desire_fulfillment = np.mean([
            desire_value * self.bdi.beliefs.get(f"fulfillment_{desire.name}", 0.5)
            for desire, desire_value in self.bdi.desires.items()
        ])
        self.engagement = 0.3 * self.engagement + 0.7 * desire_fulfillment