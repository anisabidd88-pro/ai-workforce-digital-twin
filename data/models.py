from pydantic import BaseModel, Field, validator
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from datetime import datetime, date
import pandas as pd
from typing_extensions import Literal

class LaborMarketSource(Enum):
    BLS = "bls"
    LINKEDIN = "linkedin"
    GLASSDOOR = "glassdoor"
    INDEED = "indeed"
    CUSTOM = "custom"

class EconomicIndicator(Enum):
    UNEMPLOYMENT_RATE = "unemployment_rate"
    JOB_OPENINGS = "job_openings"
    WAGE_GROWTH = "wage_growth"
    GDP_GROWTH = "gdp_growth"
    CONSUMER_CONFIDENCE = "consumer_confidence"

class RoleCategory(Enum):
    TECHNOLOGY = "technology"
    FINANCE = "finance"
    HEALTHCARE = "healthcare"
    MANUFACTURING = "manufacturing"
    RETAIL = "retail"
    PROFESSIONAL_SERVICES = "professional_services"

class SkillDomain(Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    LEADERSHIP = "leadership"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"

class MarketDataPoint(BaseModel):
    """Individual data point from labor market sources"""
    timestamp: datetime
    source: LaborMarketSource
    indicator: EconomicIndicator
    value: float
    confidence: float = Field(ge=0.0, le=1.0, default=0.9)
    role_category: Optional[RoleCategory] = None
    geography: str = "US"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @validator('value')
    def validate_value_range(cls, v, values):
        indicator = values.get('indicator')
        if indicator == EconomicIndicator.UNEMPLOYMENT_RATE and not (0 <= v <= 1):
            raise ValueError('Unemployment rate must be between 0 and 1')
        elif indicator == EconomicIndicator.WAGE_GROWTH and not (-0.5 <= v <= 0.5):
            raise ValueError('Wage growth must be between -50% and 50%')
        return v

class LaborMarketSnapshot(BaseModel):
    """Comprehensive labor market snapshot"""
    snapshot_id: str
    timestamp: datetime
    source: LaborMarketSource
    data_points: List[MarketDataPoint]
    overall_confidence: float = Field(ge=0.0, le=1.0)
    
    def get_indicator_value(self, indicator: EconomicIndicator, 
                          role_category: Optional[RoleCategory] = None) -> Optional[float]:
        """Get specific indicator value with filtering"""
        filtered_points = [
            dp for dp in self.data_points 
            if dp.indicator == indicator and (
                role_category is None or dp.role_category == role_category
            )
        ]
        if not filtered_points:
            return None
        
        # Weighted average by confidence
        total_weight = sum(dp.confidence for dp in filtered_points)
        if total_weight == 0:
            return None
            
        weighted_value = sum(dp.value * dp.confidence for dp in filtered_points)
        return weighted_value / total_weight

class TalentDemandSignal(BaseModel):
    """Real-time talent demand signals from multiple sources"""
    signal_id: str
    timestamp: datetime
    role: str
    skill_domain: SkillDomain
    demand_level: float = Field(ge=0.0, le=1.0)
    salary_benchmark: Optional[float] = None
    growth_trend: float = Field(ge=-1.0, le=1.0, default=0.0)  # -1 to +1 scale
    source_confidence: float = Field(ge=0.0, le=1.0)
    geography: str = "US"
    competitors: List[str] = Field(default_factory=list)
    
    @validator('demand_level')
    def validate_demand_level(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Demand level must be between 0 and 1')
        return v

class WorkforceSkill(BaseModel):
    """Standardized skill representation"""
    skill_id: str
    name: str
    domain: SkillDomain
    level: float = Field(ge=0.0, le=1.0)
    last_updated: datetime
    demand_trend: Optional[float] = None
    market_premium: Optional[float] = None  # Salary premium for this skill
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class CompensationBenchmark(BaseModel):
    """Compensation data from market sources"""
    benchmark_id: str
    role: str
    level: str
    base_salary_50th: float
    base_salary_75th: float
    base_salary_90th: float
    total_comp_50th: float
    geography: str
    effective_date: date
    data_points: int
    source: LaborMarketSource
    
    def get_competitive_ratio(self, current_salary: float, percentile: str = "50th") -> float:
        """Calculate how competitive current salary is vs benchmark"""
        benchmark_field = f"base_salary_{percentile}"
        benchmark_value = getattr(self, benchmark_field, self.base_salary_50th)
        
        if benchmark_value == 0:
            return 1.0
            
        return current_salary / benchmark_value

class EconomicForecast(BaseModel):
    """Economic forecasts for workforce planning"""
    forecast_id: str
    indicator: EconomicIndicator
    forecast_date: date
    current_value: float
    forecast_3mo: float
    forecast_6mo: float
    forecast_12mo: float
    confidence_3mo: float = Field(ge=0.0, le=1.0)
    confidence_6mo: float = Field(ge=0.0, le=1.0)
    confidence_12mo: float = Field(ge=0.0, le=1.0)
    source: str
    last_updated: datetime
    
    def get_forecast(self, months: int) -> Optional[float]:
        """Get forecast for specific time horizon"""
        forecast_map = {
            3: ('forecast_3mo', 'confidence_3mo'),
            6: ('forecast_6mo', 'confidence_6mo'),
            12: ('forecast_12mo', 'confidence_12mo')
        }
        
        if months not in forecast_map:
            return None
            
        field, confidence_field = forecast_map[months]
        return getattr(self, field), getattr(self, confidence_field)

class DataQualityMetrics(BaseModel):
    """Data quality assessment for external sources"""
    source: LaborMarketSource
    timestamp: datetime
    completeness: float = Field(ge=0.0, le=1.0)
    freshness: float = Field(ge=0.0, le=1.0)  # How recent is the data
    accuracy: float = Field(ge=0.0, le=1.0)
    consistency: float = Field(ge=0.0, le=1.0)
    coverage: Dict[str, float] = Field(default_factory=dict)  # Geographic/role coverage
    
    @property
    def overall_quality_score(self) -> float:
        """Calculate overall data quality score"""
        weights = {
            'completeness': 0.25,
            'freshness': 0.30,
            'accuracy': 0.25,
            'consistency': 0.20
        }
        
        return sum(
            getattr(self, metric) * weight 
            for metric, weight in weights.items()
        )

class ConnectorConfig(BaseModel):
    """Configuration for data connectors"""
    source: LaborMarketSource
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    base_url: Optional[str] = None
    rate_limit: int = Field(ge=1, default=100)  #requests per hour
    cache_ttl: int = Field(ge=60, default=3600)  # seconds
    enabled: bool = True
    priority: int = Field(ge=1, le=10, default=5)
    
    class Config:
        validate_assignment = True

class DataIntegrationResponse(BaseModel):
    """Standard response from data connectors"""
    success: bool
    data: Optional[Union[LaborMarketSnapshot, List[TalentDemandSignal], List[CompensationBenchmark]]] = None
    timestamp: datetime
    source: LaborMarketSource
    records_processed: int = 0
    error_message: Optional[str] = None
    quality_metrics: Optional[DataQualityMetrics] = None
    
    @validator('data')
    def validate_data_present_on_success(cls, v, values):
        if values.get('success') and v is None:
            raise ValueError('Data must be provided when success is True')
        return v

class MarketIntelligenceReport(BaseModel):
    """Comprehensive market intelligence report"""
    report_id: str
    generated_at: datetime
    time_period: str  # e.g., "2024-Q1"
    summary: str
    key_findings: List[str]
    labor_market_snapshot: LaborMarketSnapshot
    talent_demand_signals: List[TalentDemandSignal]
    compensation_benchmarks: List[CompensationBenchmark]
    economic_forecasts: List[EconomicForecast]
    risk_assessment: Dict[str, float]
    recommendations: List[str]
    data_quality: DataQualityMetrics
    
    def to_dataframe(self) -> pd.DataFrame:
        """Convert key metrics to pandas DataFrame for analysis"""
        data = {
            'timestamp': [self.generated_at],
            'unemployment_rate': [
                self.labor_market_snapshot.get_indicator_value(
                    EconomicIndicator.UNEMPLOYMENT_RATE
                )
            ],
            'wage_growth': [
                self.labor_market_snapshot.get_indicator_value(
                    EconomicIndicator.WAGE_GROWTH
                )
            ],
            'overall_confidence': [self.labor_market_snapshot.overall_confidence],
            'data_quality_score': [self.data_quality.overall_quality_score]
        }
        
        return pd.DataFrame(data)

class RealTimeAlert(BaseModel):
    """Real-time alerts for significant market changes"""
    alert_id: str
    trigger: str
    severity: Literal['low', 'medium', 'high', 'critical']
    description: str
    timestamp: datetime
    affected_metrics: List[str]
    recommended_actions: List[str]
    market_impact: float = Field(ge=0.0, le=1.0)
    
    @validator('severity')
    def validate_severity(cls, v):
        if v not in ['low', 'medium', 'high', 'critical']:
            raise ValueError('Severity must be one of: low, medium, high, critical')
        return v

# Response models for API endpoints
class DataHealthCheckResponse(BaseModel):
    """Health check response for data connectors"""
    overall_status: Literal['healthy', 'degraded', 'unhealthy']
    connectors: Dict[LaborMarketSource, str]  # source -> status
    last_successful_sync: Optional[datetime]
    data_freshness: Dict[str, float]  # metric -> freshness score
    issues: List[str] = Field(default_factory=list)

class MarketDataResponse(BaseModel):
    """Standardized market data API response"""
    request_id: str
    timestamp: datetime
    data: Union[LaborMarketSnapshot, List[TalentDemandSignal]]
    pagination: Optional[Dict[str, Any]] = None
    quality_warnings: List[str] = Field(default_factory=list)

class ForecastResponse(BaseModel):
    """Economic forecast API response"""
    indicator: EconomicIndicator
    forecasts: List[EconomicForecast]
    consensus_forecast: Optional[float] = None
    forecast_range: Dict[str, float] = Field(default_factory=dict)  # min, max values