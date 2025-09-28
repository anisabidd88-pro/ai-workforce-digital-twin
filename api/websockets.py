from fastapi import WebSocket, WebSocketDisconnect
import asyncio
import json
import logging
from typing import Dict, List
from datetime import datetime

from .main import sim_manager

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        
    async def connect(self, websocket: WebSocket, simulation_id: str):
        await websocket.accept()
        if simulation_id not in self.active_connections:
            self.active_connections[simulation_id] = []
        self.active_connections[simulation_id].append(websocket)
        logger.info(f"WebSocket connected for simulation {simulation_id}")
        
    def disconnect(self, websocket: WebSocket, simulation_id: str):
        if simulation_id in self.active_connections:
            self.active_connections[simulation_id].remove(websocket)
            if not self.active_connections[simulation_id]:
                del self.active_connections[simulation_id]
        logger.info(f"WebSocket disconnected for simulation {simulation_id}")
        
    async def broadcast_simulation_update(self, simulation_id: str, data: dict):
        """Broadcast simulation updates to all connected clients"""
        if simulation_id not in self.active_connections:
            return
            
        disconnected = []
        message = json.dumps({
            "type": "simulation_update",
            "timestamp": datetime.now().isoformat(),
            "data": data
        })
        
        for connection in self.active_connections[simulation_id]:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error sending to WebSocket: {e}")
                disconnected.append(connection)
                
        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection, simulation_id)
    
    async def broadcast_metrics(self, simulation_id: str, metrics: dict):
        """Broadcast real-time metrics"""
        if simulation_id not in self.active_connections:
            return
            
        message = json.dumps({
            "type": "metrics_update",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "attrition_rate": metrics.get('attrition_rate', [])[-1] if metrics.get('attrition_rate') else 0,
                "productivity": metrics.get('productivity', [])[-1] if metrics.get('productivity') else 0,
                "knowledge_risk": metrics.get('knowledge_risk', [])[-1] if metrics.get('knowledge_risk') else 0,
                "agent_count": metrics.get('agent_count', 0),
                "current_tick": metrics.get('current_tick', 0)
            }
        })
        
        await self.broadcast_simulation_update(simulation_id, json.loads(message)['data'])
    
    async def broadcast_event(self, simulation_id: str, event_type: str, event_data: dict):
        """Broadcast simulation events"""
        if simulation_id not in self.active_connections:
            return
            
        message = json.dumps({
            "type": "event",
            "event_type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": event_data
        })
        
        await self.broadcast_simulation_update(simulation_id, json.loads(message))

manager = ConnectionManager()

async def simulation_metrics_broadcaster(simulation_id: str):
    """Background task to broadcast simulation metrics in real-time"""
    while simulation_id in sim_manager.active_simulations:
        simulation = sim_manager.active_simulations[simulation_id]
        
        if simulation.running:
            # Prepare metrics data
            metrics_data = {
                'attrition_rate': simulation.metrics['attrition_rate'][-1] if simulation.metrics['attrition_rate'] else 0,
                'productivity': simulation.metrics['productivity'][-1] if simulation.metrics['productivity'] else 0,
                'knowledge_risk': simulation.metrics['knowledge_risk'][-1] if simulation.metrics['knowledge_risk'] else 0,
                'agent_count': len(simulation.agents),
                'current_tick': simulation.clock.current_tick,
                'market_conditions': simulation.labor_market.conditions.value,
                'company_stability': simulation.company.stability
            }
            
            await manager.broadcast_metrics(simulation_id, metrics_data)
            
            # Broadcast network analytics periodically
            if simulation.clock.current_tick % 30 == 0:  # Every 30 ticks
                try:
                    network_analyzer = sim_manager.network_analyzers[simulation_id]
                    network_metrics = network_analyzer.analyze_organization(simulation.agents)
                    
                    await manager.broadcast_simulation_update(simulation_id, {
                        "type": "network_analysis",
                        "knowledge_risk": network_metrics.knowledge_risk,
                        "connectivity": network_metrics.connectivity,
                        "vulnerability": network_metrics.vulnerability,
                        "critical_agents_count": len(network_analyzer.identify_critical_agents(simulation.agents))
                    })
                except Exception as e:
                    logger.error(f"Network analysis broadcast error: {e}")
        
        await asyncio.sleep(1)  # Update every second

# WebSocket endpoint
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/simulation/{simulation_id}")
async def websocket_endpoint(websocket: WebSocket, simulation_id: str):
    """WebSocket endpoint for real-time simulation updates"""
    await manager.connect(websocket, simulation_id)
    
    try:
        # Start metrics broadcaster if not already running
        if simulation_id in sim_manager.active_simulations:
            asyncio.create_task(simulation_metrics_broadcaster(simulation_id))
        
        # Keep connection alive and handle incoming messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "ping":
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                }))
            elif message.get("type") == "request_metrics":
                # Send current metrics immediately
                if simulation_id in sim_manager.active_simulations:
                    simulation = sim_manager.active_simulations[simulation_id]
                    metrics_data = {
                        'attrition_rate': simulation.metrics['attrition_rate'][-1] if simulation.metrics['attrition_rate'] else 0,
                        'productivity': simulation.metrics['productivity'][-1] if simulation.metrics['productivity'] else 0,
                        'knowledge_risk': simulation.metrics['knowledge_risk'][-1] if simulation.metrics['knowledge_risk'] else 0,
                        'agent_count': len(simulation.agents),
                        'current_tick': simulation.clock.current_tick
                    }
                    await websocket.send_text(json.dumps({
                        "type": "current_metrics",
                        "data": metrics_data
                    }))
                    
    except WebSocketDisconnect:
        manager.disconnect(websocket, simulation_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, simulation_id)

# Event handlers for simulation events
def setup_simulation_event_handlers(simulation_id: str):
    """Setup event handlers for simulation events"""
    if simulation_id not in sim_manager.active_simulations:
        return
        
    simulation = sim_manager.active_simulations[simulation_id]
    
    async def handle_attrition_event(event):
        await manager.broadcast_event(simulation_id, "agent_attrition", {
            "agent_id": event.data.get('agent_id'),
            "reason": event.data.get('reason'),
            "tick": event.tick,
            "remaining_agents": len(simulation.agents)
        })
    
    async def handle_promotion_event(event):
        await manager.broadcast_event(simulation_id, "agent_promotion", {
            "agent_id": event.data.get('agent_id'),
            "new_level": event.data.get('new_level'),
            "tick": event.tick
        })
    
    # Register event handlers
    simulation.register_event_handler(SimulationEvent.AGENT_ATTRITION, handle_attrition_event)
    simulation.register_event_handler(SimulationEvent.AGENT_PROMOTION, handle_promotion_event)

# Import and setup in main.py
from .main import app

# Note: The @app.websocket decorator needs to be in the same file as the app instance
# In a real implementation, you'd integrate this with the main FastAPI app