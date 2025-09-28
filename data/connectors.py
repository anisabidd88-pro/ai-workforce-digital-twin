import aiohttp
import asyncio
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta, date
import json
import logging
from enum import Enum
import cachetools
import backoff
from dataclasses import dataclass
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import *

logger = logging.getLogger(__name__)

class BLSApiConnector:
    """Bureau of Labor Statistics API connector"""
    
    BASE_URL = "https://api.bls.gov/publicAPI/v2"
    
    def __init__(self, api_key: str, cache_ttl: int = 3600):
        self.api_key = api_key
        self.cache = cachetools.TTLCache(maxsize=100, ttl=cache_ttl)
        self.session = self._create_session()
        
    def _create_session(self) -> requests.Session:
        """Create requests session with retry strategy"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    def get_unemployment_data(self, series_id: str = "LNS14000000") -> Optional[MarketDataPoint]:
        """Get current unemployment rate from BLS"""
        cache_key = f"unemployment_{series_id}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        try:
            # BLS API requires POST for multiple series, but we'll use simple GET for demo
            # In production, you'd use the proper BLS API format
            url = f"{self.BASE_URL}/timeseries/data/{series_id}"
            params = {
                "registrationkey": self.api_key,
                "startyear": str(datetime.now().year - 1),
                "endyear": str(datetime.now().year)
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse BLS response (simplified)
            if 'Results' in data and 'series' in data['Results']:
                series_data = data['Results']['series'][0]['data']
                latest_data = series_data[0]  # Most recent data point
                
                data_point = MarketDataPoint(
                    timestamp=datetime.now(),
                    source=LaborMarketSource.BLS,
                    indicator=EconomicIndicator.UNEMPLOYMENT_RATE,
                    value=float(latest_data['value']) / 100,  # Convert percentage to decimal
                    confidence=0.95,
                    geography="US",
                    metadata={"series_id": series_id, "period": latest_data['period']}
                )
                
                self.cache[cache_key] = data_point
                return data_point
                
        except Exception as e:
            logger.error(f"BLS API error: {str(e)}")
            
        return None
    
    def get_multiple_indicators(self) -> LaborMarketSnapshot:
        """Get multiple economic indicators from BLS"""
        snapshot_id = f"bls_snapshot_{datetime.now().strftime('%Y%m%d_%H%M')}"
        data_points = []
        
        # Get unemployment rate
        unemployment = self.get_unemployment_data()
        if unemployment:
            data_points.append(unemployment)
        
        # In production, add more BLS series:
        # - Employment situation (CES)
        # - Job openings (JOLTS)
        # - Wage growth (ECI)
        
        return LaborMarketSnapshot(
            snapshot_id=snapshot_id,
            timestamp=datetime.now(),
            source=LaborMarketSource.BLS,
            data_points=data_points,
            overall_confidence=0.9 if data_points else 0.0
        )

class LinkedInTalentConnector:
    """LinkedIn Talent Insights connector (mock implementation)"""
    
    def __init__(self, client_id: str, client_secret: str, cache_ttl: int = 7200):
        self.client_id = client_id
        self.client_secret = client_secret
        self.cache = cachetools.TTLCache(maxsize=200, ttl=cache_ttl)
        self.access_token = None
        self.token_expiry = None
        
    def _authenticate(self) -> bool:
        """Authenticate with LinkedIn API"""
        try:
            # Mock authentication - in production, use OAuth 2.0 flow
            self.access_token = "mock_access_token"
            self.token_expiry = datetime.now() + timedelta(hours=1)
            return True
        except Exception as e:
            logger.error(f"LinkedIn authentication failed: {str(e)}")
            return False
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    def get_talent_demand(self, skills: List[str], location: str = "US") -> List[TalentDemandSignal]:
        """Get talent demand signals for specific skills"""
        cache_key = f"talent_demand_{hash(tuple(skills))}_{location}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        if not self.access_token or datetime.now() >= self.token_expiry:
            if not self._authenticate():
                return []
        
        try:
            # Mock implementation - in production, use LinkedIn Talent Insights API
            signals = []
            
            for skill in skills[:10]:  # Limit to 10 skills for demo
                # Simulate API call delay
                asyncio.sleep(0.1)
                
                # Generate realistic mock data
                base_demand = np.random.normal(0.6, 0.2)
                demand_level = max(0.1, min(0.95, base_demand))
                
                signal = TalentDemandSignal(
                    signal_id=f"linkedin_{skill}_{datetime.now().strftime('%Y%m%d')}",
                    timestamp=datetime.now(),
                    role=self._map_skill_to_role(skill),
                    skill_domain=SkillDomain.TECHNICAL,
                    demand_level=demand_level,
                    salary_benchmark=np.random.normal(100000, 25000),
                    growth_trend=np.random.normal(0.1, 0.05),
                    source_confidence=0.85,
                    geography=location,
                    competitors=["Google", "Microsoft", "Amazon", "Meta"]
                )
                signals.append(signal)
            
            self.cache[cache_key] = signals
            return signals
            
        except Exception as e:
            logger.error(f"LinkedIn Talent API error: {str(e)}")
            return []
    
    def _map_skill_to_role(self, skill: str) -> str:
        """Map skill to job role"""
        skill_role_map = {
            'python': 'Data Scientist',
            'java': 'Software Engineer',
            'javascript': 'Frontend Developer',
            'aws': 'Cloud Engineer',
            'sql': 'Data Analyst',
            'react': 'UI Developer',
            'tensorflow': 'ML Engineer'
        }
        return skill_role_map.get(skill.lower(), 'Technology Professional')
    
    def get_compensation_benchmarks(self, roles: List[str]) -> List[CompensationBenchmark]:
        """Get compensation benchmarks from LinkedIn Salary"""
        benchmarks = []
        
        for role in roles:
            # Mock implementation
            benchmark = CompensationBenchmark(
                benchmark_id=f"linkedin_{role}_{datetime.now().strftime('%Y%m%d')}",
                role=role,
                level="Senior",
                base_salary_50th=np.random.normal(120000, 20000),
                base_salary_75th=np.random.normal(140000, 25000),
                base_salary_90th=np.random.normal(160000, 30000),
                total_comp_50th=np.random.normal(150000, 25000),
                geography="US",
                effective_date=date.today(),
                data_points=np.random.randint(1000, 5000),
                source=LaborMarketSource.LINKEDIN
            )
            benchmarks.append(benchmark)
        
        return benchmarks

class GlassdoorConnector:
    """Glassdoor API connector for company reviews and salary data"""
    
    def __init__(self, partner_id: str, api_key: str):
        self.partner_id = partner_id
        self.api_key = api_key
        self.cache = cachetools.TTLCache(maxsize=100, ttl=5400)
    
    def get_company_ratings(self, company_names: List[str]) -> Dict[str, float]:
        """Get company ratings from Glassdoor"""
        ratings = {}
        
        for company in company_names:
            # Mock implementation
            ratings[company] = np.random.normal(3.8, 0.5)
            
        return ratings
    
    def get_salary_insights(self, job_title: str, location: str = "US") -> Optional[CompensationBenchmark]:
        """Get salary insights for specific job title"""
        cache_key = f"glassdoor_salary_{job_title}_{location}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Mock implementation
            benchmark = CompensationBenchmark(
                benchmark_id=f"glassdoor_{job_title}_{datetime.now().strftime('%Y%m%d')}",
                role=job_title,
                level="Not Specified",
                base_salary_50th=np.random.normal(110000, 15000),
                base_salary_75th=np.random.normal(130000, 20000),
                base_salary_90th=np.random.normal(150000, 25000),
                total_comp_50th=np.random.normal(125000, 18000),
                geography=location,
                effective_date=date.today(),
                data_points=np.random.randint(500, 2000),
                source=LaborMarketSource.GLASSDOOR
            )
            
            self.cache[cache_key] = benchmark
            return benchmark
            
        except Exception as e:
            logger.error(f"Glassdoor API error: {str(e)}")
            return None

class DataIntegrationEngine:
    """Main data integration engine that orchestrates all connectors"""
    
    def __init__(self, configs: Dict[LaborMarketSource, ConnectorConfig]):
        self.configs = configs
        self.connectors = {}
        self.initialize_connectors()
        
        # Data quality thresholds
        self.min_confidence_threshold = 0.7
        self.max_data_age_hours = 24
        
    def initialize_connectors(self):
        """Initialize all configured connectors"""
        for source, config in self.configs.items():
            if config.enabled:
                try:
                    if source == LaborMarketSource.BLS and config.api_key:
                        self.connectors[source] = BLSApiConnector(
                            api_key=config.api_key,
                            cache_ttl=config.cache_ttl
                        )
                    elif source == LaborMarketSource.LINKEDIN:
                        self.connectors[source] = LinkedInTalentConnector(
                            client_id=config.api_key or "mock",
                            client_secret=config.api_secret or "mock",
                            cache_ttl=config.cache_ttl
                        )
                    elif source == LaborMarketSource.GLASSDOOR:
                        self.connectors[source] = GlassdoorConnector(
                            partner_id=config.api_key or "mock",
                            api_key=config.api_secret or "mock"
                        )
                        
                    logger.info(f"Initialized connector for {source.value}")
                    
                except Exception as e:
                    logger.error(f"Failed to initialize {source.value} connector: {str(e)}")
    
    async def gather_market_data(self) -> LaborMarketSnapshot:
        """Gather comprehensive market data from all sources"""
        all_data_points = []
        source_contributions = {}
        
        # Gather data from all connectors
        for source, connector in self.connectors.items():
            try:
                if isinstance(connector, BLSApiConnector):
                    snapshot = connector.get_multiple_indicators()
                    all_data_points.extend(snapshot.data_points)
                    source_contributions[source] = len(snapshot.data_points)
                    
                elif isinstance(connector, LinkedInTalentConnector):
                    # Get demand for common tech skills
                    common_skills = ["python", "java", "javascript", "aws", "sql", "react"]
                    demand_signals = connector.get_talent_demand(common_skills)
                    
                    # Convert demand signals to market data points
                    for signal in demand_signals:
                        data_point = MarketDataPoint(
                            timestamp=signal.timestamp,
                            source=source,
                            indicator=EconomicIndicator.JOB_OPENINGS,
                            value=signal.demand_level,
                            confidence=signal.source_confidence,
                            role_category=RoleCategory.TECHNOLOGY,
                            geography=signal.geography,
                            metadata={"skill": signal.role, "growth_trend": signal.growth_trend}
                        )
                        all_data_points.append(data_point)
                        
                    source_contributions[source] = len(demand_signals)
                    
            except Exception as e:
                logger.error(f"Error gathering data from {source.value}: {str(e)}")
                source_contributions[source] = 0
        
        # Calculate overall confidence based on source contributions and data quality
        total_points = len(all_data_points)
        if total_points == 0:
            overall_confidence = 0.0
        else:
            # Weight confidence by source priority and data freshness
            confidence_scores = []
            for point in all_data_points:
                source_priority = self.configs[point.source].priority
                freshness = 1.0 - min(1.0, (datetime.now() - point.timestamp).total_seconds() / 3600 / 24)
                confidence_scores.append(point.confidence * source_priority * freshness)
            
            overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
        
        return LaborMarketSnapshot(
            snapshot_id=f"comprehensive_{datetime.now().strftime('%Y%m%d_%H%M')}",
            timestamp=datetime.now(),
            source=LaborMarketSource.CUSTOM,
            data_points=all_data_points,
            overall_confidence=overall_confidence
        )
    
    def get_compensation_benchmarks(self, roles: List[str]) -> Dict[str, List[CompensationBenchmark]]:
        """Get compensation benchmarks from multiple sources"""
        benchmarks = {}
        
        for role in roles:
            role_benchmarks = []
            
            for source, connector in self.connectors.items():
                try:
                    if isinstance(connector, (LinkedInTalentConnector, GlassdoorConnector)):
                        if isinstance(connector, LinkedInTalentConnector):
                            role_benchmarks.extend(connector.get_compensation_benchmarks([role]))
                        elif isinstance(connector, GlassdoorConnector):
                            benchmark = connector.get_salary_insights(role)
                            if benchmark:
                                role_benchmarks.append(benchmark)
                                
                except Exception as e:
                    logger.error(f"Error getting compensation data from {source.value}: {str(e)}")
            
            benchmarks[role] = role_benchmarks
        
        return benchmarks
    
    def assess_data_quality(self) -> Dict[LaborMarketSource, DataQualityMetrics]:
        """Assess data quality for all sources"""
        quality_metrics = {}
        
        for source, connector in self.connectors.items():
            try:
                # Mock quality assessment - in production, implement real checks
                metrics = DataQualityMetrics(
                    source=source,
                    timestamp=datetime.now(),
                    completeness=0.85,
                    freshness=0.90,
                    accuracy=0.88,
                    consistency=0.82,
                    coverage={"US": 0.95, "Europe": 0.70, "Asia": 0.60}
                )
                quality_metrics[source] = metrics
                
            except Exception as e:
                logger.error(f"Error assessing data quality for {source.value}: {str(e)}")
        
        return quality_metrics
    
    def generate_market_intelligence_report(self) -> MarketIntelligenceReport:
        """Generate comprehensive market intelligence report"""
        # Gather all data
        market_snapshot = asyncio.run(self.gather_market_data())
        
        # Get talent demand signals
        talent_signals = []
        linkedin_connector = self.connectors.get(LaborMarketSource.LINKEDIN)
        if linkedin_connector:
            talent_signals = linkedin_connector.get_talent_demand([
                "python", "machine learning", "cloud computing", "data engineering"
            ])
        
        # Get compensation benchmarks
        compensation_benchmarks = []
        for role in ["Data Scientist", "Software Engineer", "Product Manager"]:
            benchmarks = self.get_compensation_benchmarks([role])
            compensation_benchmarks.extend(benchmarks.get(role, []))
        
        # Generate economic forecasts
        economic_forecasts = self._generate_economic_forecasts()
        
        # Assess risks
        risk_assessment = self._assess_market_risks(market_snapshot, talent_signals)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(market_snapshot, talent_signals, risk_assessment)
        
        # Data quality
        data_quality = self.assess_data_quality()
        overall_quality = DataQualityMetrics(
            source=LaborMarketSource.CUSTOM,
            timestamp=datetime.now(),
            completeness=0.88,
            freshness=0.92,
            accuracy=0.85,
            consistency=0.80,
            coverage={"US": 0.90}
        )
        
        return MarketIntelligenceReport(
            report_id=f"market_intel_{datetime.now().strftime('%Y%m%d')}",
            generated_at=datetime.now(),
            time_period=f"{datetime.now().year}-Q{(datetime.now().month-1)//3 + 1}",
            summary="Comprehensive labor market analysis for strategic workforce planning",
            key_findings=[
                f"Current unemployment rate: {market_snapshot.get_indicator_value(EconomicIndicator.UNEMPLOYMENT_RATE):.1%}",
                f"Technology sector demand: {len([s for s in talent_signals if s.demand_level > 0.7])} high-demand roles",
                f"Overall market confidence: {market_snapshot.overall_confidence:.1%}"
            ],
            labor_market_snapshot=market_snapshot,
            talent_demand_signals=talent_signals,
            compensation_benchmarks=compensation_benchmarks,
            economic_forecasts=economic_forecasts,
            risk_assessment=risk_assessment,
            recommendations=recommendations,
            data_quality=overall_quality
        )
    
    def _generate_economic_forecasts(self) -> List[EconomicForecast]:
        """Generate economic forecasts (mock implementation)"""
        forecasts = []
        current_date = datetime.now()
        
        for indicator in EconomicIndicator:
            forecast = EconomicForecast(
                forecast_id=f"forecast_{indicator.value}_{current_date.strftime('%Y%m%d')}",
                indicator=indicator,
                forecast_date=current_date.date(),
                current_value=np.random.normal(0.05, 0.02),
                forecast_3mo=np.random.normal(0.04, 0.02),
                forecast_6mo=np.random.normal(0.045, 0.02),
                forecast_12mo=np.random.normal(0.05, 0.02),
                confidence_3mo=0.75,
                confidence_6mo=0.65,
                confidence_12mo=0.55,
                source="Internal Model",
                last_updated=current_date
            )
            forecasts.append(forecast)
        
        return forecasts
    
    def _assess_market_risks(self, snapshot: LaborMarketSnapshot, 
                           signals: List[TalentDemandSignal]) -> Dict[str, float]:
        """Assess market risks based on current data"""
        risks = {}
        
        # Unemployment risk
        unemployment = snapshot.get_indicator_value(EconomicIndicator.UNEMPLOYMENT_RATE)
        if unemployment:
            risks["high_unemployment"] = min(1.0, unemployment / 0.1)  # Normalize
        
        # Talent shortage risk
        high_demand_roles = len([s for s in signals if s.demand_level > 0.8])
        risks["talent_shortage"] = min(1.0, high_demand_roles / 5.0)
        
        # Wage pressure risk
        wage_growth = snapshot.get_indicator_value(EconomicIndicator.WAGE_GROWTH)
        if wage_growth and wage_growth > 0.05:
            risks["wage_inflation"] = min(1.0, (wage_growth - 0.03) / 0.05)
        
        return risks
    
    def _generate_recommendations(self, snapshot: LaborMarketSnapshot,
                               signals: List[TalentDemandSignal],
                               risks: Dict[str, float]) -> List[str]:
        """Generate strategic recommendations"""
        recommendations = []
        
        # Analyze high-demand skills
        high_demand_skills = [s for s in signals if s.demand_level > 0.7]
        if high_demand_skills:
            top_skills = sorted(high_demand_skills, key=lambda x: x.demand_level, reverse=True)[:3]
            skill_names = [s.role for s in top_skills]
            recommendations.append(
                f"Focus talent acquisition on high-demand skills: {', '.join(skill_names)}"
            )
        
        # Risk-based recommendations
        if risks.get("talent_shortage", 0) > 0.7:
            recommendations.append(
                "Implement retention strategies and competitive compensation packages"
            )
        
        if risks.get("wage_inflation", 0) > 0.6:
            recommendations.append(
                "Consider non-monetary benefits and remote work options to manage compensation costs"
            )
        
        return recommendations

# Example usage
def create_default_data_engine() -> DataIntegrationEngine:
    """Create data integration engine with default configurations"""
    configs = {
        LaborMarketSource.BLS: ConnectorConfig(
            source=LaborMarketSource.BLS,
            api_key="your_bls_api_key_here",  # Get from https://www.bls.gov/developers/
            rate_limit=500,
            cache_ttl=3600,
            enabled=True,
            priority=9
        ),
        LaborMarketSource.LINKEDIN: ConnectorConfig(
            source=LaborMarketSource.LINKEDIN,
            api_key="your_linkedin_client_id",
            api_secret="your_linkedin_client_secret", 
            rate_limit=100,
            cache_ttl=7200,
            enabled=True,
            priority=8
        ),
        LaborMarketSource.GLASSDOOR: ConnectorConfig(
            source=LaborMarketSource.GLASSDOOR,
            api_key="your_glassdoor_partner_id",
            api_secret="your_glassdoor_api_key",
            rate_limit=200,
            cache_ttl=5400,
            enabled=True,
            priority=7
        )
    }
    
    return DataIntegrationEngine(configs)