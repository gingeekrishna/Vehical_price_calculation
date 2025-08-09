"""
Utility classes for data processing and feature engineering.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
from datetime import datetime
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.impute import SimpleImputer

from .models import VehicleData, FuelType, Transmission, VehicleCondition
from .exceptions import DataProcessingError


class DataProcessor:
    """
    Handles data preprocessing for vehicle price prediction.
    """
    
    def __init__(self):
        """Initialize data processor with encoders and scalers."""
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.imputer = SimpleImputer(strategy='median')
        self._is_fitted = False
    
    def process_vehicle_data(self, vehicle_data: VehicleData) -> Dict[str, Any]:
        """
        Process raw vehicle data into format suitable for ML models.
        
        Args:
            vehicle_data: Raw vehicle data
            
        Returns:
            Processed data dictionary
        """
        try:
            processed = {
                # Basic information
                'make': vehicle_data.make.lower().strip(),
                'model': vehicle_data.model.lower().strip(),
                'year': vehicle_data.year,
                'mileage': vehicle_data.mileage,
                'engine_size': vehicle_data.engine_size,
                'previous_owners': vehicle_data.previous_owners,
                'service_history': vehicle_data.service_history,
                
                # Categorical variables
                'fuel_type': vehicle_data.fuel_type.value,
                'transmission': vehicle_data.transmission.value,
                'condition': vehicle_data.condition.value,
                'location': vehicle_data.location.lower().strip(),
                
                # Boolean variables
                'accident_history': int(vehicle_data.accident_history),
                
                # Features
                'feature_count': len(vehicle_data.features),
                'has_luxury_features': self._has_luxury_features(vehicle_data.features),
                'has_safety_features': self._has_safety_features(vehicle_data.features),
                'has_tech_features': self._has_tech_features(vehicle_data.features)
            }
            
            return processed
            
        except Exception as e:
            raise DataProcessingError(f"Failed to process vehicle data: {str(e)}")
    
    def _has_luxury_features(self, features: List[str]) -> int:
        """Check if vehicle has luxury features."""
        luxury_features = {'leather_seats', 'sunroof', 'heated_seats', 'premium_audio'}
        return int(any(feature.lower() in luxury_features for feature in features))
    
    def _has_safety_features(self, features: List[str]) -> int:
        """Check if vehicle has safety features."""
        safety_features = {'airbags', 'abs', 'traction_control', 'blind_spot_monitoring'}
        return int(any(feature.lower() in safety_features for feature in features))
    
    def _has_tech_features(self, features: List[str]) -> int:
        """Check if vehicle has technology features."""
        tech_features = {'gps', 'bluetooth', 'backup_camera', 'adaptive_cruise'}
        return int(any(feature.lower() in tech_features for feature in features))
    
    def fit_encoders(self, data: pd.DataFrame) -> None:
        """
        Fit label encoders and scalers on training data.
        
        Args:
            data: Training data DataFrame
        """
        categorical_columns = ['make', 'fuel_type', 'transmission', 'condition', 'location']
        
        for col in categorical_columns:
            if col in data.columns:
                le = LabelEncoder()
                le.fit(data[col].astype(str))
                self.label_encoders[col] = le
        
        # Fit scaler on numerical columns
        numerical_cols = data.select_dtypes(include=[np.number]).columns
        self.scaler.fit(data[numerical_cols])
        
        self._is_fitted = True
    
    def encode_categorical(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Encode categorical variables using fitted encoders.
        
        Args:
            data: Processed data dictionary
            
        Returns:
            Data with encoded categorical variables
        """
        encoded_data = data.copy()
        
        for col, encoder in self.label_encoders.items():
            if col in encoded_data:
                try:
                    # Handle unseen categories
                    if encoded_data[col] in encoder.classes_:
                        encoded_data[col] = encoder.transform([encoded_data[col]])[0]
                    else:
                        # Use most common class for unseen categories
                        encoded_data[col] = encoder.transform([encoder.classes_[0]])[0]
                except Exception:
                    encoded_data[col] = 0  # Default encoding
        
        return encoded_data


class FeatureEngineer:
    """
    Handles feature engineering for vehicle price prediction.
    """
    
    def __init__(self):
        """Initialize feature engineer."""
        self.feature_names = []
    
    def engineer_features(self, processed_data: Dict[str, Any]) -> List[float]:
        """
        Engineer features from processed vehicle data.
        
        Args:
            processed_data: Processed vehicle data
            
        Returns:
            List of engineered features
        """
        try:
            features = []
            current_year = datetime.now().year
            
            # Age of vehicle
            vehicle_age = current_year - processed_data['year']
            features.append(vehicle_age)
            
            # Mileage per year
            if vehicle_age > 0:
                mileage_per_year = processed_data['mileage'] / vehicle_age
            else:
                mileage_per_year = processed_data['mileage']
            features.append(mileage_per_year)
            
            # Basic features
            features.extend([
                processed_data['mileage'],
                processed_data['engine_size'],
                processed_data['previous_owners'],
                processed_data['service_history'],
                processed_data['accident_history'],
                processed_data['feature_count'],
                processed_data['has_luxury_features'],
                processed_data['has_safety_features'],
                processed_data['has_tech_features']
            ])
            
            # Encoded categorical features
            categorical_features = ['make', 'fuel_type', 'transmission', 'condition', 'location']
            for feature in categorical_features:
                if feature in processed_data:
                    features.append(processed_data[feature])
                else:
                    features.append(0)  # Default value
            
            # Interaction features
            features.append(vehicle_age * processed_data['mileage'])  # Age-mileage interaction
            features.append(processed_data['engine_size'] * processed_data['has_luxury_features'])  # Engine-luxury interaction
            
            # Depreciation factor
            depreciation_factor = self._calculate_depreciation_factor(vehicle_age)
            features.append(depreciation_factor)
            
            # Market segment encoding
            market_segment = self._determine_market_segment(processed_data)
            features.append(market_segment)
            
            return features
            
        except Exception as e:
            raise DataProcessingError(f"Feature engineering failed: {str(e)}")
    
    def _calculate_depreciation_factor(self, age: int) -> float:
        """
        Calculate depreciation factor based on vehicle age.
        
        Args:
            age: Vehicle age in years
            
        Returns:
            Depreciation factor (0-1 scale)
        """
        # Standard automotive depreciation curve
        if age <= 0:
            return 1.0
        elif age <= 1:
            return 0.8  # 20% depreciation in first year
        elif age <= 5:
            return 0.8 * (0.85 ** (age - 1))  # 15% per year for years 2-5
        else:
            return 0.8 * (0.85 ** 4) * (0.9 ** (age - 5))  # 10% per year after 5 years
    
    def _determine_market_segment(self, data: Dict[str, Any]) -> int:
        """
        Determine market segment for the vehicle.
        
        Args:
            data: Processed vehicle data
            
        Returns:
            Market segment code (0-4)
        """
        # Simplified market segmentation
        luxury_brands = {'bmw', 'mercedes', 'audi', 'lexus', 'acura'}
        economy_brands = {'honda', 'toyota', 'nissan', 'hyundai', 'kia'}
        performance_brands = {'porsche', 'ferrari', 'lamborghini', 'maserati'}
        
        brand = data.get('make', '').lower()
        
        if brand in performance_brands:
            return 4  # Performance/Exotic
        elif brand in luxury_brands:
            return 3  # Luxury
        elif data.get('engine_size', 0) > 3.0:
            return 2  # Full-size/Truck
        elif brand in economy_brands:
            return 0  # Economy
        else:
            return 1  # Mid-market
    
    def get_feature_names(self) -> List[str]:
        """
        Get list of feature names in order.
        
        Returns:
            List of feature names
        """
        return [
            'vehicle_age',
            'mileage_per_year', 
            'mileage',
            'engine_size',
            'previous_owners',
            'service_history',
            'accident_history',
            'feature_count',
            'has_luxury_features',
            'has_safety_features',
            'has_tech_features',
            'make_encoded',
            'fuel_type_encoded',
            'transmission_encoded',
            'condition_encoded',
            'location_encoded',
            'age_mileage_interaction',
            'engine_luxury_interaction',
            'depreciation_factor',
            'market_segment'
        ]


class DataValidator:
    """
    Validates data quality and consistency.
    """
    
    @staticmethod
    def validate_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate a DataFrame for data quality issues.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Validation report dictionary
        """
        report = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_values': {},
            'duplicates': df.duplicated().sum(),
            'data_types': {},
            'outliers': {},
            'issues': []
        }
        
        # Check missing values
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            if missing_count > 0:
                report['missing_values'][col] = {
                    'count': missing_count,
                    'percentage': (missing_count / len(df)) * 100
                }
        
        # Check data types
        for col in df.columns:
            report['data_types'][col] = str(df[col].dtype)
        
        # Check for outliers in numerical columns
        numerical_cols = df.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
            if len(outliers) > 0:
                report['outliers'][col] = {
                    'count': len(outliers),
                    'percentage': (len(outliers) / len(df)) * 100
                }
        
        # Generate issues summary
        if report['missing_values']:
            report['issues'].append('Missing values detected')
        if report['duplicates'] > 0:
            report['issues'].append('Duplicate rows detected')
        if report['outliers']:
            report['issues'].append('Outliers detected')
        
        if not report['issues']:
            report['issues'].append('No major data quality issues detected')
        
        return report
