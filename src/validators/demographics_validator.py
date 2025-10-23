import logging
from typing import List
from src.models.demographics import DemographicsResult

logger = logging.getLogger(__name__)

class DemographicsValidator:
    """Temporal consistency validation for demographics"""
    
    @staticmethod
    def validate_gender_consistency(
        history: List[DemographicsResult], 
        new_prediction: DemographicsResult,
        threshold: float = 0.5  # Lowered from 0.7
    ) -> bool:
        """Reject gender if inconsistent with history - Emergency: more lenient"""
        if len(history) < 5:  # Increased from 3
            return True
        
        recent = history[-10:]
        gender_counts = {}
        
        for pred in recent:
            if pred.gender and pred.gender in ['Male', 'Female']:
                gender_counts[pred.gender] = gender_counts.get(pred.gender, 0) + 1
        
        if not gender_counts:
            return True
        
        total = sum(gender_counts.values())
        dominant_gender = max(gender_counts, key=gender_counts.get)
        dominant_ratio = gender_counts[dominant_gender] / total
        
        if dominant_ratio >= threshold:
            if new_prediction.gender != dominant_gender:
                logger.warning(
                    f"Rejected: history={dominant_gender} ({dominant_ratio:.1%}), "
                    f"new={new_prediction.gender}"
                )
                return False
        return True
    
    @staticmethod
    def validate_confidence(
        prediction: DemographicsResult,
        min_gender_conf: float = 0.3,  # Emergency: lowered from 0.8
        min_age_conf: float = 0.0     # Emergency: age confidence not required
    ) -> bool:
        """Filter low confidence predictions - Emergency: more lenient"""
        return prediction.gender_confidence >= min_gender_conf
