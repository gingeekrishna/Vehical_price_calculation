"""
Vehicle Price Prediction Model Trainer

Demonstrates machine learning best practices including:
- Data preprocessing and feature engineering
- Model training with cross-validation
- Hyperparameter optimization
- Model evaluation and validation
- Model persistence to S3
"""

import os
import pickle
import logging
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Any, Tuple, Optional
import joblib

import boto3
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler, LabelEncoder
import xgboost as xgb

from ..vehicle_sdk.models import ModelConfig, VehicleData
from ..vehicle_sdk.utils import DataProcessor, FeatureEngineer
from ..vehicle_sdk.exceptions import ModelTrainingError

logger = logging.getLogger(__name__)


class VehiclePriceModelTrainer:
    """
    Trains machine learning models for vehicle price prediction.
    
    Features:
    - Multiple algorithm support (RandomForest, XGBoost, Linear Regression)
    - Automated hyperparameter tuning
    - Cross-validation
    - Model evaluation and comparison
    - AWS S3 integration for model storage
    """
    
    def __init__(self, 
                 aws_region: str = "us-east-1",
                 s3_bucket: str = None,
                 model_prefix: str = "models/"):
        """
        Initialize the model trainer.
        
        Args:
            aws_region: AWS region for S3 storage
            s3_bucket: S3 bucket for model storage
            model_prefix: Prefix for model files in S3
        """
        self.aws_region = aws_region
        self.s3_bucket = s3_bucket
        self.model_prefix = model_prefix
        
        # Initialize AWS client
        self.s3_client = boto3.client('s3', region_name=aws_region)
        
        # Initialize preprocessing components
        self.data_processor = DataProcessor()
        self.feature_engineer = FeatureEngineer()
        
        # Model configurations
        self.model_configs = {
            'random_forest': {
                'model_class': RandomForestRegressor,
                'params': {
                    'n_estimators': [100, 200, 300],
                    'max_depth': [10, 20, None],
                    'min_samples_split': [2, 5, 10],
                    'min_samples_leaf': [1, 2, 4]
                },
                'default_params': {
                    'n_estimators': 200,
                    'max_depth': 20,
                    'min_samples_split': 5,
                    'random_state': 42
                }
            },
            'xgboost': {
                'model_class': xgb.XGBRegressor,
                'params': {
                    'n_estimators': [100, 200, 300],
                    'max_depth': [3, 6, 9],
                    'learning_rate': [0.01, 0.1, 0.2],
                    'subsample': [0.8, 0.9, 1.0]
                },
                'default_params': {
                    'n_estimators': 200,
                    'max_depth': 6,
                    'learning_rate': 0.1,
                    'random_state': 42
                }
            },
            'linear_regression': {
                'model_class': LinearRegression,
                'params': {},
                'default_params': {}
            }
        }
        
        logger.info(f"VehiclePriceModelTrainer initialized for region {aws_region}")
    
    def load_data(self, data_source: str) -> pd.DataFrame:
        """
        Load training data from various sources.
        
        Args:
            data_source: Path to data file or S3 URI
            
        Returns:
            Loaded DataFrame
        """
        try:
            if data_source.startswith('s3://'):
                # Load from S3
                bucket_name = data_source.split('/')[2]
                key = '/'.join(data_source.split('/')[3:])
                
                response = self.s3_client.get_object(Bucket=bucket_name, Key=key)
                
                if data_source.endswith('.csv'):
                    df = pd.read_csv(response['Body'])
                elif data_source.endswith('.parquet'):
                    df = pd.read_parquet(response['Body'])
                else:
                    raise ValueError(f"Unsupported file format: {data_source}")
            else:
                # Load from local file
                if data_source.endswith('.csv'):
                    df = pd.read_csv(data_source)
                elif data_source.endswith('.parquet'):
                    df = pd.read_parquet(data_source)
                else:
                    raise ValueError(f"Unsupported file format: {data_source}")
            
            logger.info(f"Loaded data with shape {df.shape} from {data_source}")
            return df
            
        except Exception as e:
            raise ModelTrainingError(f"Failed to load data from {data_source}: {str(e)}")
    
    def prepare_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, list]:
        """
        Prepare data for model training.
        
        Args:
            df: Raw data DataFrame
            
        Returns:
            Tuple of (features, target, feature_names)
        """
        try:
            # Basic data cleaning
            df = df.dropna(subset=['price'])  # Remove rows without target
            df = df[df['price'] > 0]  # Remove invalid prices
            
            # Remove outliers (simple method)
            Q1 = df['price'].quantile(0.25)
            Q3 = df['price'].quantile(0.75)
            IQR = Q3 - Q1
            df = df[(df['price'] >= Q1 - 1.5 * IQR) & (df['price'] <= Q3 + 1.5 * IQR)]
            
            # Process each row
            features_list = []
            for _, row in df.iterrows():
                try:
                    # Convert row to VehicleData (this is simplified)
                    # In practice, you'd need proper mapping from DataFrame columns
                    vehicle_data = self._row_to_vehicle_data(row)
                    
                    # Process and engineer features
                    processed_data = self.data_processor.process_vehicle_data(vehicle_data)
                    features = self.feature_engineer.engineer_features(processed_data)
                    features_list.append(features)
                    
                except Exception as e:
                    logger.warning(f"Failed to process row: {str(e)}")
                    continue
            
            if not features_list:
                raise ModelTrainingError("No valid features could be extracted from data")
            
            X = np.array(features_list)
            y = df['price'].values[:len(features_list)]
            feature_names = self.feature_engineer.get_feature_names()
            
            logger.info(f"Prepared data: {X.shape[0]} samples, {X.shape[1]} features")
            return X, y, feature_names
            
        except Exception as e:
            raise ModelTrainingError(f"Data preparation failed: {str(e)}")
    
    def _row_to_vehicle_data(self, row: pd.Series) -> VehicleData:
        """Convert DataFrame row to VehicleData object."""
        # This is a simplified conversion - in practice you'd need proper mapping
        from ..vehicle_sdk.models import FuelType, Transmission, VehicleCondition
        
        return VehicleData(
            make=row.get('make', 'Unknown'),
            model=row.get('model', 'Unknown'),
            year=int(row.get('year', 2020)),
            mileage=float(row.get('mileage', 0)),
            fuel_type=FuelType(row.get('fuel_type', 'gasoline')),
            transmission=Transmission(row.get('transmission', 'automatic')),
            engine_size=float(row.get('engine_size', 2.0)),
            condition=VehicleCondition(row.get('condition', 'good')),
            location=row.get('location', 'Unknown'),
            previous_owners=int(row.get('previous_owners', 1)),
            accident_history=bool(row.get('accident_history', False)),
            service_history=float(row.get('service_history', 1.0)),
            features=row.get('features', '').split(',') if row.get('features') else []
        )
    
    def train_model(self, 
                   model_config: ModelConfig,
                   X: np.ndarray,
                   y: np.ndarray,
                   optimize_hyperparameters: bool = True) -> Dict[str, Any]:
        """
        Train a machine learning model.
        
        Args:
            model_config: Model configuration
            X: Feature matrix
            y: Target values
            optimize_hyperparameters: Whether to perform hyperparameter optimization
            
        Returns:
            Dictionary with trained model and metrics
        """
        try:
            model_type = model_config.model_type
            
            if model_type not in self.model_configs:
                raise ValueError(f"Unsupported model type: {model_type}")
            
            config = self.model_configs[model_type]
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=model_config.validation_split, 
                random_state=model_config.random_state
            )
            
            # Initialize model
            if optimize_hyperparameters and config['params']:
                logger.info(f"Optimizing hyperparameters for {model_type}")
                
                # Grid search for hyperparameter optimization
                model = config['model_class']()
                grid_search = GridSearchCV(
                    model, 
                    config['params'],
                    cv=5,
                    scoring='neg_mean_squared_error',
                    n_jobs=-1,
                    verbose=1
                )
                grid_search.fit(X_train, y_train)
                
                best_model = grid_search.best_estimator_
                best_params = grid_search.best_params_
                
                logger.info(f"Best parameters: {best_params}")
                
            else:
                # Use default parameters
                best_params = config['default_params']
                best_model = config['model_class'](**best_params)
                best_model.fit(X_train, y_train)
            
            # Cross-validation
            cv_scores = cross_val_score(
                best_model, X_train, y_train, 
                cv=5, scoring='neg_mean_squared_error'
            )
            
            # Make predictions
            y_pred_train = best_model.predict(X_train)
            y_pred_test = best_model.predict(X_test)
            
            # Calculate metrics
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y_train, y_pred_train)),
                'test_rmse': np.sqrt(mean_squared_error(y_test, y_pred_test)),
                'train_mae': mean_absolute_error(y_train, y_pred_train),
                'test_mae': mean_absolute_error(y_test, y_pred_test),
                'train_r2': r2_score(y_train, y_pred_train),
                'test_r2': r2_score(y_test, y_pred_test),
                'cv_rmse_mean': np.sqrt(-cv_scores.mean()),
                'cv_rmse_std': np.sqrt(cv_scores.std())
            }
            
            logger.info(f"Model training completed. Test RMSE: {metrics['test_rmse']:.2f}")
            logger.info(f"Model training completed. Test R²: {metrics['test_r2']:.3f}")
            
            return {
                'model': best_model,
                'metrics': metrics,
                'best_params': best_params,
                'feature_names': self.feature_engineer.get_feature_names(),
                'training_data_shape': X_train.shape,
                'test_data_shape': X_test.shape
            }
            
        except Exception as e:
            raise ModelTrainingError(f"Model training failed: {str(e)}")
    
    def evaluate_model(self, model, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, float]:
        """
        Evaluate model performance on test data.
        
        Args:
            model: Trained model
            X_test: Test features
            y_test: Test targets
            
        Returns:
            Dictionary of evaluation metrics
        """
        try:
            y_pred = model.predict(X_test)
            
            metrics = {
                'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
                'mae': mean_absolute_error(y_test, y_pred),
                'r2': r2_score(y_test, y_pred),
                'mape': np.mean(np.abs((y_test - y_pred) / y_test)) * 100
            }
            
            return metrics
            
        except Exception as e:
            raise ModelTrainingError(f"Model evaluation failed: {str(e)}")
    
    def save_model(self, 
                   model,
                   model_name: str,
                   metadata: Dict[str, Any]) -> str:
        """
        Save trained model to S3.
        
        Args:
            model: Trained model object
            model_name: Name for the model
            metadata: Model metadata
            
        Returns:
            S3 key of saved model
        """
        try:
            # Prepare model package
            model_package = {
                'model': model,
                'metadata': metadata,
                'timestamp': datetime.now().isoformat(),
                'data_processor': self.data_processor,
                'feature_engineer': self.feature_engineer
            }
            
            # Serialize model
            model_bytes = pickle.dumps(model_package)
            
            # Upload to S3
            s3_key = f"{self.model_prefix}{model_name}.pkl"
            
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=model_bytes,
                ContentType='application/octet-stream'
            )
            
            logger.info(f"Model saved to s3://{self.s3_bucket}/{s3_key}")
            return s3_key
            
        except Exception as e:
            raise ModelTrainingError(f"Failed to save model: {str(e)}")
    
    def train_and_save_model(self, 
                           config: ModelConfig,
                           data_source: str) -> Dict[str, Any]:
        """
        Complete training pipeline: load data, train model, evaluate, and save.
        
        Args:
            config: Model configuration
            data_source: Path to training data
            
        Returns:
            Training results with metrics and model location
        """
        try:
            logger.info(f"Starting training pipeline for {config.model_name}")
            
            # Load and prepare data
            df = self.load_data(data_source)
            X, y, feature_names = self.prepare_data(df)
            
            # Train model
            training_result = self.train_model(config, X, y, optimize_hyperparameters=True)
            
            # Prepare metadata
            metadata = {
                'model_name': config.model_name,
                'model_type': config.model_type,
                'version': datetime.now().strftime('%Y%m%d_%H%M%S'),
                'metrics': training_result['metrics'],
                'best_params': training_result['best_params'],
                'feature_names': feature_names,
                'training_samples': training_result['training_data_shape'][0],
                'num_features': training_result['training_data_shape'][1],
                'data_source': data_source
            }
            
            # Save model
            s3_key = self.save_model(
                training_result['model'],
                config.model_name,
                metadata
            )
            
            result = {
                'model_name': config.model_name,
                'model_s3_key': s3_key,
                'metrics': training_result['metrics'],
                'metadata': metadata,
                'status': 'success'
            }
            
            logger.info(f"Training pipeline completed successfully for {config.model_name}")
            return result
            
        except Exception as e:
            logger.error(f"Training pipeline failed: {str(e)}")
            return {
                'model_name': config.model_name,
                'status': 'failed',
                'error': str(e)
            }


def main():
    """
    Main function for training models.
    Can be called from command line or Kubernetes jobs.
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Train vehicle price prediction models')
    parser.add_argument('--model-name', required=True, help='Name of the model')
    parser.add_argument('--model-type', required=True, 
                       choices=['random_forest', 'xgboost', 'linear_regression'],
                       help='Type of model to train')
    parser.add_argument('--data-source', required=True, help='Path to training data')
    parser.add_argument('--s3-bucket', required=True, help='S3 bucket for model storage')
    parser.add_argument('--aws-region', default='us-east-1', help='AWS region')
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Create trainer
    trainer = VehiclePriceModelTrainer(
        aws_region=args.aws_region,
        s3_bucket=args.s3_bucket
    )
    
    # Create model configuration
    config = ModelConfig(
        model_name=args.model_name,
        model_type=args.model_type,
        hyperparameters={},
        feature_columns=[],  # Will be determined from data
    )
    
    # Train and save model
    result = trainer.train_and_save_model(config, args.data_source)
    
    if result['status'] == 'success':
        print(f"Model training successful!")
        print(f"Model saved to: {result['model_s3_key']}")
        print(f"Test RMSE: {result['metrics']['test_rmse']:.2f}")
        print(f"Test R²: {result['metrics']['test_r2']:.3f}")
    else:
        print(f"Model training failed: {result['error']}")
        exit(1)


if __name__ == "__main__":
    main()
