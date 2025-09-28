import asyncio
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass
from enum import Enum
import numpy as np
from .agent import BaseAgent
from .environment import Company, LaborMarket

class SimulationEvent(Enum):
    AGENT_ATTRITION = "agent_attrition"
    AGENT_PROMOTION = "agent_promotion"
    AGENT_MOBILITY = "agent_mobility"
    PROJECT_START = "project_start"
    PROJECT_COMPLETE = "project_complete"
    POLICY_CHANGE = "policy_change"

@dataclass
class Event:
    type: SimulationEvent
    data: Dict[str, Any]
    tick: int

class SimulationClock:
    def __init__(self, start_tick: int = 0):
        self.current_tick = start_tick
        self.tick_events = {}
    
    def schedule_event(self, tick: int, event: Event):
        if tick not in self.tick_events:
            self.tick_events[tick] = []
        self.tick_events[tick].append(event)
    
    def get_events(self, tick: int) -> List[Event]:
        return self.tick_events.get(tick, [])
    
    def advance(self):
        self.current_tick += 1

class SimulationEngine:
    def __init__(self, company: Company, labor_market: LaborMarket):
        self.company = company
        self.labor_market = labor_market
        self.clock = SimulationClock()
        self.agents: Dict[str, BaseAgent] = {}
        self.running = False
        self.event_handlers = {event: [] for event in SimulationEvent}
        
        # Simulation metrics
        self.metrics = {
            'attrition_rate': [],
            'productivity': [],
            'diversity_index': [],
            'knowledge_risk': []
        }
    
    def register_event_handler(self, event_type: SimulationEvent, handler: Callable):
        self.event_handlers[event_type].append(handler)
    
    def _emit_event(self, event: Event):
        for handler in self.event_handlers.get(event.type, []):
            handler(event)
    
    def add_agent(self, agent: BaseAgent):
        self.agents[agent.agent_id] = agent
    
    def _calculate_metrics(self):
        """Calculate key workforce metrics for current state"""
        if not self.agents:
            return
            
        # Attrition risk
        attrition_risk = np.mean([agent.calculate_attrition_risk(self.company, self.labor_market) 
                                for agent in self.agents.values()])
        
        # Productivity
        productivity = np.mean([agent.calculate_productivity() 
                              for agent in self.agents.values()])
        
        # Knowledge risk (simplified)
        critical_knowledge_agents = [a for a in self.agents.values() 
                                   if a.knowledge_capital > 0.7]
        knowledge_risk = len(critical_knowledge_agents) / len(self.agents) if self.agents else 0
        
        self.metrics['attrition_rate'].append(attrition_risk)
        self.metrics['productivity'].append(productivity)
        self.metrics['knowledge_risk'].append(knowledge_risk)
    
    async def run_tick(self):
        """Execute one simulation tick"""
        # Process scheduled events
        events = self.clock.get_events(self.clock.current_tick)
        for event in events:
            self._emit_event(event)
        
        # Update labor market conditions
        self.labor_market.update(self.clock.current_tick)
        
        # Process each agent
        agents_to_remove = []
        
        for agent_id, agent in self.agents.items():
            # Agent makes decisions
            agent.decide(self.company, self.labor_market, self.clock.current_tick)
            
            # Check for attrition
            if agent.should_attrit(self.company, self.labor_market):
                agents_to_remove.append(agent_id)
                self._emit_event(Event(
                    type=SimulationEvent.AGENT_ATTRITION,
                    data={'agent_id': agent_id, 'reason': agent.attrition_reason},
                    tick=self.clock.current_tick
                ))
        
        # Remove agents that left
        for agent_id in agents_to_remove:
            del self.agents[agent_id]
        
        # Calculate metrics
        self._calculate_metrics()
        
        # Advance clock
        self.clock.advance()
    
    async def run(self, ticks: int = 365):
        """Run simulation for specified number of ticks"""
        self.running = True
        
        for _ in range(ticks):
            if not self.running:
                break
            await self.run_tick()
            await asyncio.sleep(0.001)  # Yield control
    
    def stop(self):
        self.running = False