import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

@dataclass
class CausalEffect:
    treatment: str
    outcome: str
    ate: float  # Average Treatment Effect
    confidence: float
    p_value: float
    confidence_interval: Tuple[float, float]

class CausalInferenceEngine:
    def __init__(self):
        self.models = {}
        self.scaler = StandardScaler()
        self.historical_data = []
        self.confounders = ['tenure', 'performance', 'engagement', 'market_conditions']
    
    def record_intervention(self, intervention_data: Dict[str, Any]):
        """Record historical intervention data for causal analysis"""
        self.historical_data.append(intervention_data)
    
    def calculate_ate(self, treatment: str, outcome: str, 
                     data: pd.DataFrame = None) -> CausalEffect:
        """Calculate Average Treatment Effect using Double ML"""
        if data is None and not self.historical_data:
            return CausalEffect(treatment, outcome, 0.0, 0.5, 0.5, (0.0, 0.0))
        
        if data is None:
            data = pd.DataFrame(self.historical_data)
        
        if treatment not in data.columns or outcome not in data.columns:
            return CausalEffect(treatment, outcome, 0.0, 0.3, 0.7, (0.0, 0.0))
        
        # Double Machine Learning approach
        ate, conf_int, p_val = self._double_ml_ate(data, treatment, outcome)
        confidence = 1.0 - p_val
        
        return CausalEffect(
            treatment=treatment,
            outcome=outcome,
            ate=ate,
            confidence=confidence,
            p_value=p_val,
            confidence_interval=conf_int
        )
    
    def _double_ml_ate(self, data: pd.DataFrame, treatment: str, outcome: str) -> Tuple[float, Tuple[float, float], float]:
        """Double Machine Learning for ATE estimation"""
        try:
            # Prepare features
            X = data[self.confounders].fillna(0.5)
            T = data[treatment].values  # Treatment
            Y = data[outcome].values    # Outcome
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Stage 1: Predict treatment from confounders
            treatment_model = RandomForestRegressor(n_estimators=100, random_state=42)
            treatment_model.fit(X_scaled, T)
            T_pred = treatment_model.predict(X_scaled)
            
            # Stage 2: Predict outcome from confounders
            outcome_model = RandomForestRegressor(n_estimators=100, random_state=42)
            outcome_model.fit(X_scaled, Y)
            Y_pred = outcome_model.predict(X_scaled)
            
            # Residuals
            T_residual = T - T_pred
            Y_residual = Y - Y_pred
            
            # Stage 3: Regress outcome residuals on treatment residuals
            effect_model = LinearRegression()
            effect_model.fit(T_residual.reshape(-1, 1), Y_residual)
            
            ate = effect_model.coef_[0]
            
            # Bootstrap confidence interval
            n_bootstraps = 1000
            bootstrap_ates = []
            
            for _ in range(n_bootstraps):
                indices = np.random.choice(len(data), len(data), replace=True)
                X_bs = X_scaled[indices]
                T_bs = T[indices]
                Y_bs = Y[indices]
                
                try:
                    T_pred_bs = treatment_model.predict(X_bs)
                    Y_pred_bs = outcome_model.predict(X_bs)
                    
                    T_residual_bs = T_bs - T_pred_bs
                    Y_residual_bs = Y_bs - Y_pred_bs
                    
                    if np.std(T_residual_bs) > 0:  # Avoid division by zero
                        effect_bs = LinearRegression()
                        effect_bs.fit(T_residual_bs.reshape(-1, 1), Y_residual_bs)
                        bootstrap_ates.append(effect_bs.coef_[0])
                except:
                    continue
            
            if bootstrap_ates:
                conf_int = (np.percentile(bootstrap_ates, 2.5), np.percentile(bootstrap_ates, 97.5))
                # Simple p-value approximation
                p_val = max(0.01, min(0.5, np.mean(np.array(bootstrap_ates) <= 0)))
            else:
                conf_int = (ate - 0.1, ate + 0.1)
                p_val = 0.1
            
            return ate, conf_int, p_val
            
        except Exception as e:
            print(f"Causal estimation error: {e}")
            return 0.0, (0.0, 0.0), 0.5
    
    def predict_policy_impact(self, policy: str, strength: float, 
                            current_state: Dict[str, float]) -> Dict[str, CausalEffect]:
        """Predict impact of policy intervention on key metrics"""
        
        # Simulate synthetic data based on historical patterns
        synthetic_data = self._generate_synthetic_data(policy, strength, current_state)
        
        outcomes = ['attrition_risk', 'productivity', 'engagement', 'diversity']
        effects = {}
        
        for outcome in outcomes:
            effect = self.calculate_ate(policy, outcome, synthetic_data)
            effects[outcome] = effect
        
        return effects
    
    def _generate_synthetic_data(self, policy: str, strength: float, 
                               current_state: Dict[str, float]) -> pd.DataFrame:
        """Generate synthetic data for causal prediction"""
        n_samples = 1000
        data = []
        
        for _ in range(n_samples):
            # Base state with noise
            sample = current_state.copy()
            
            # Add treatment variation
            sample[policy] = strength * np.random.uniform(0.8, 1.2)
            
            # Simulate outcomes based on causal relationships
            if policy == 'salary_increase':
                sample['attrition_risk'] = max(0, sample.get('attrition_risk', 0.3) - 0.2 * strength)
                sample['productivity'] = min(1, sample.get('productivity', 0.6) + 0.15 * strength)
                sample['engagement'] = min(1, sample.get('engagement', 0.5) + 0.25 * strength)
            
            elif policy == 'training_investment':
                sample['attrition_risk'] = max(0, sample.get('attrition_risk', 0.3) - 0.1 * strength)
                sample['productivity'] = min(1, sample.get('productivity', 0.6) + 0.3 * strength)
                sample['engagement'] = min(1, sample.get('engagement', 0.5) + 0.15 * strength)
            
            elif policy == 'promotion_opportunity':
                sample['attrition_risk'] = max(0, sample.get('attrition_risk', 0.3) - 0.25 * strength)
                sample['productivity'] = min(1, sample.get('productivity', 0.6) + 0.2 * strength)
                sample['engagement'] = min(1, sample.get('engagement', 0.5) + 0.3 * strength)
            
            # Add noise
            for key in sample:
                if key != policy:
                    sample[key] += np.random.normal(0, 0.05)
                    sample[key] = max(0, min(1, sample[key]))
            
            data.append(sample)
        
        return pd.DataFrame(data)

class PolicyImpactAnalyzer:
    def __init__(self, simulation_engine):
        self.simulation = simulation_engine
        self.causal_engine = CausalInferenceEngine()
        self.policy_effects_cache = {}
    
    def analyze_policy_impact(self, policy_actions: Dict[str, float]) -> Dict[str, Any]:
        """Comprehensive policy impact analysis using causal inference"""
        
        current_state = self._get_current_state()
        all_effects = {}
        overall_impact = 0.0
        risk_factors = []
        
        for policy, strength in policy_actions.items():
            if strength > 0.1:  # Only analyze meaningful interventions
                effects = self.causal_engine.predict_policy_impact(policy, strength, current_state)
                all_effects[policy] = effects
                
                # Calculate overall impact score
                policy_impact = self._calculate_policy_impact_score(effects, strength)
                overall_impact += policy_impact
                
                # Identify risks
                if self._has_negative_side_effects(effects):
                    risk_factors.append(policy)
        
        recommendation = self._generate_recommendation(all_effects, overall_impact, risk_factors)
        
        return {
            'policy_effects': all_effects,
            'overall_impact_score': overall_impact,
            'risk_factors': risk_factors,
            'recommendation': recommendation,
            'confidence': np.mean([eff.confidence for policy_effects in all_effects.values() 
                                 for eff in policy_effects.values()])
        }
    
    def _get_current_state(self) -> Dict[str, float]:
        """Extract current simulation state for causal analysis"""
        metrics = self.simulation.metrics
        
        if not metrics['attrition_rate']:
            return {'attrition_risk': 0.3, 'productivity': 0.6, 'engagement': 0.5}
        
        return {
            'attrition_risk': metrics['attrition_rate'][-1],
            'productivity': metrics['productivity'][-1],
            'engagement': np.mean([agent.engagement for agent in self.simulation.agents.values()]) 
                         if self.simulation.agents else 0.5,
            'diversity': metrics.get('diversity_index', [0.5])[-1],
            'tenure': np.mean([agent.tenure for agent in self.simulation.agents.values()]) / 365 
                     if self.simulation.agents else 1.0,
            'performance': metrics['productivity'][-1],
            'market_conditions': self.simulation.labor_market.competitor_aggressiveness
        }
    
    def _calculate_policy_impact_score(self, effects: Dict[str, CausalEffect], strength: float) -> float:
        """Calculate weighted impact score for a policy"""
        weights = {
            'attrition_risk': -2.0,  # Negative because we want to reduce attrition
            'productivity': 1.5,
            'engagement': 1.2,
            'diversity': 0.8
        }
        
        impact = 0.0
        for outcome, effect in effects.items():
            weight = weights.get(outcome, 1.0)
            # Scale by effect size and confidence
            impact += weight * effect.ate * effect.confidence * strength
        
        return impact
    
    def _has_negative_side_effects(self, effects: Dict[str, CausalEffect]) -> bool:
        """Check if policy has significant negative side effects"""
        for outcome, effect in effects.items():
            if outcome == 'attrition_risk' and effect.ate > 0.1 and effect.confidence > 0.7:
                return True
            if outcome in ['productivity', 'engagement'] and effect.ate < -0.1 and effect.confidence > 0.7:
                return True
        return False
    
    def _generate_recommendation(self, effects: Dict, overall_impact: float, risks: List[str]) -> str:
        """Generate human-readable policy recommendation"""
        if overall_impact > 0.5 and not risks:
            return "STRONGLY RECOMMENDED: High positive impact expected with minimal risks."
        elif overall_impact > 0.2 and not risks:
            return "RECOMMENDED: Positive impact expected with acceptable risk profile."
        elif overall_impact > 0 and risks:
            return "CAUTIOUSLY RECOMMENDED: Positive impact but monitor risks: " + ", ".join(risks)
        elif overall_impact <= 0 and risks:
            return "NOT RECOMMENDED: Negative impact expected with significant risks."
        else:
            return "NEUTRAL: Insufficient data for strong recommendation."