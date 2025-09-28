"""
Comprehensive Data Validation and Deduplication Utilities
For use across all ETL processes and data loads in TDB system.
"""

import pandas as pd
import logging
from collections import defaultdict, Counter
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class DataValidationError(Exception):
    """Custom exception for data validation errors"""
    pass

class DataDeduplicator:
    """
    Comprehensive data deduplication utility for TDB data processing.
    Handles various data types and deduplication strategies.
    """
    
    @staticmethod
    def deduplicate_by_key(records: List[Dict], key_fields: List[str], strategy: str = 'keep_last') -> Tuple[List[Dict], Dict]:
        """
        Deduplicate records by specified key fields.
        
        Args:
            records: List of record dictionaries
            key_fields: List of field names that form the unique key
            strategy: 'keep_first', 'keep_last', or 'keep_most_recent_date'
        
        Returns:
            Tuple of (deduplicated_records, deduplication_stats)
        """
        logger.info(f"Deduplicating {len(records)} records by key {key_fields} using strategy '{strategy}'")
        
        if not records:
            return records, {'original_count': 0, 'duplicates_removed': 0, 'final_count': 0}
        
        # Group records by key
        grouped = defaultdict(list)
        for record in records:
            try:
                key = tuple(record[field] for field in key_fields)
                grouped[key].append(record)
            except KeyError as e:
                logger.warning(f"Record missing key field {e}: {record}")
                continue
        
        # Apply deduplication strategy
        deduplicated = []
        duplicates_removed = 0
        
        for key, group_records in grouped.items():
            if len(group_records) == 1:
                deduplicated.append(group_records[0])
            else:
                # Multiple records with same key
                duplicates_removed += len(group_records) - 1
                
                if strategy == 'keep_first':
                    deduplicated.append(group_records[0])
                elif strategy == 'keep_last':
                    deduplicated.append(group_records[-1])
                elif strategy == 'keep_most_recent_date':
                    # Find date fields and keep most recent
                    date_fields = ['date', 'created_at', 'updated_at', 'financial_data_as_of_date']
                    date_field = None
                    
                    for field in date_fields:
                        if field in group_records[0]:
                            date_field = field
                            break
                    
                    if date_field:
                        group_records.sort(key=lambda x: pd.to_datetime(x[date_field]), reverse=True)
                        deduplicated.append(group_records[0])
                    else:
                        # Fallback to keep_last
                        logger.warning(f"No date field found for key {key}, using keep_last strategy")
                        deduplicated.append(group_records[-1])
                else:
                    raise DataValidationError(f"Unknown deduplication strategy: {strategy}")
        
        stats = {
            'original_count': len(records),
            'duplicates_removed': duplicates_removed,
            'final_count': len(deduplicated),
            'unique_keys': len(grouped),
            'duplicate_rate': duplicates_removed / len(records) * 100 if records else 0
        }
        
        logger.info(f"✅ Deduplication complete: {stats}")
        return deduplicated, stats

    @staticmethod
    def find_duplicates(records: List[Dict], key_fields: List[str]) -> Dict[str, Any]:
        """
        Find and analyze duplicates without removing them.
        
        Returns:
            Dictionary with duplicate analysis
        """
        if not records:
            return {'duplicate_keys': [], 'duplicate_count': 0, 'analysis': {}}
        
        # Group by key and find duplicates
        key_counts = Counter()
        duplicate_examples = defaultdict(list)
        
        for record in records:
            try:
                key = tuple(record[field] for field in key_fields)
                key_counts[key] += 1
                if key_counts[key] <= 3:  # Keep up to 3 examples
                    duplicate_examples[key].append(record)
            except KeyError:
                continue
        
        duplicates = {k: v for k, v in key_counts.items() if v > 1}
        
        return {
            'duplicate_keys': list(duplicates.keys()),
            'duplicate_count': len(duplicates),
            'total_duplicate_records': sum(duplicates.values()) - len(duplicates),
            'examples': dict(list(duplicate_examples.items())[:5]),
            'analysis': {
                'most_duplicated_key': max(duplicates.items(), key=lambda x: x[1]) if duplicates else None,
                'duplicate_rate': len(duplicates) / len(set(key_counts.keys())) * 100 if key_counts else 0
            }
        }

class DataValidator:
    """
    Comprehensive data validation for TDB data quality assurance.
    """
    
    @staticmethod
    def validate_required_fields(records: List[Dict], required_fields: List[str]) -> Dict[str, Any]:
        """Validate that all records have required fields"""
        missing_fields = defaultdict(int)
        records_with_issues = []
        
        for i, record in enumerate(records):
            for field in required_fields:
                if field not in record or record[field] is None:
                    missing_fields[field] += 1
                    if len(records_with_issues) < 10:  # Keep first 10 examples
                        records_with_issues.append((i, field, record))
        
        return {
            'valid': len(missing_fields) == 0,
            'missing_fields': dict(missing_fields),
            'examples': records_with_issues,
            'total_issues': sum(missing_fields.values())
        }
    
    @staticmethod
    def validate_data_types(records: List[Dict], field_types: Dict[str, str]) -> Dict[str, Any]:
        """Validate data types for specified fields"""
        type_errors = defaultdict(list)
        
        for i, record in enumerate(records):
            for field, expected_type in field_types.items():
                if field in record and record[field] is not None:
                    value = record[field]
                    
                    try:
                        if expected_type == 'float':
                            float(value)
                        elif expected_type == 'int':
                            int(value)
                        elif expected_type == 'date':
                            pd.to_datetime(value)
                        elif expected_type == 'string':
                            str(value)
                    except (ValueError, TypeError) as e:
                        if len(type_errors[field]) < 5:  # Keep first 5 examples
                            type_errors[field].append({
                                'record_index': i,
                                'value': value,
                                'error': str(e)
                            })
        
        return {
            'valid': len(type_errors) == 0,
            'type_errors': dict(type_errors),
            'total_errors': sum(len(errors) for errors in type_errors.values())
        }
    
    @staticmethod
    def validate_business_rules(records: List[Dict], rules: List[Dict]) -> Dict[str, Any]:
        """
        Validate custom business rules.
        
        Args:
            rules: List of rule dictionaries with 'name', 'condition', 'description'
        """
        rule_violations = defaultdict(list)
        
        for rule in rules:
            rule_name = rule['name']
            condition = rule['condition']
            
            for i, record in enumerate(records):
                try:
                    # Evaluate condition (simple string-based evaluation)
                    # In production, use a safer evaluation method
                    if not eval(condition, {'record': record, 'pd': pd}):
                        if len(rule_violations[rule_name]) < 10:  # Keep first 10 examples
                            rule_violations[rule_name].append({
                                'record_index': i,
                                'record': record,
                                'rule_description': rule['description']
                            })
                except Exception as e:
                    logger.warning(f"Error evaluating rule {rule_name}: {e}")
        
        return {
            'valid': len(rule_violations) == 0,
            'rule_violations': dict(rule_violations),
            'total_violations': sum(len(violations) for violations in rule_violations.values())
        }

class ETLDataProcessor:
    """
    High-level ETL data processing with built-in validation and deduplication.
    """
    
    def __init__(self, enable_validation: bool = True):
        self.enable_validation = enable_validation
        self.deduplicator = DataDeduplicator()
        self.validator = DataValidator()
    
    def process_data_batch(self, records: List[Dict], config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a batch of data with validation and deduplication.
        
        Args:
            records: List of data records
            config: Processing configuration including validation rules
        
        Returns:
            Processing results with cleaned data and statistics
        """
        logger.info(f"Processing batch of {len(records)} records")
        
        results = {
            'original_count': len(records),
            'processed_records': records,
            'validation_results': {},
            'deduplication_results': {},
            'errors': []
        }
        
        try:
            # Step 1: Validation
            if self.enable_validation and 'validation' in config:
                val_config = config['validation']
                
                # Required fields validation
                if 'required_fields' in val_config:
                    val_result = self.validator.validate_required_fields(
                        records, val_config['required_fields']
                    )
                    results['validation_results']['required_fields'] = val_result
                    
                    if not val_result['valid']:
                        logger.warning(f"Required fields validation failed: {val_result['missing_fields']}")
                
                # Data type validation
                if 'field_types' in val_config:
                    type_result = self.validator.validate_data_types(
                        records, val_config['field_types']
                    )
                    results['validation_results']['data_types'] = type_result
                    
                    if not type_result['valid']:
                        logger.warning(f"Data type validation failed: {type_result['total_errors']} errors")
                
                # Business rules validation
                if 'business_rules' in val_config:
                    rules_result = self.validator.validate_business_rules(
                        records, val_config['business_rules']
                    )
                    results['validation_results']['business_rules'] = rules_result
                    
                    if not rules_result['valid']:
                        logger.warning(f"Business rules validation failed: {rules_result['total_violations']} violations")
            
            # Step 2: Deduplication
            if 'deduplication' in config:
                dedup_config = config['deduplication']
                key_fields = dedup_config['key_fields']
                strategy = dedup_config.get('strategy', 'keep_last')
                
                # Find duplicates first (for reporting)
                duplicate_analysis = self.deduplicator.find_duplicates(records, key_fields)
                results['duplicate_analysis'] = duplicate_analysis
                
                if duplicate_analysis['duplicate_count'] > 0:
                    logger.warning(f"Found {duplicate_analysis['duplicate_count']} duplicate keys")
                    
                    # Perform deduplication
                    deduplicated_records, dedup_stats = self.deduplicator.deduplicate_by_key(
                        records, key_fields, strategy
                    )
                    
                    results['processed_records'] = deduplicated_records
                    results['deduplication_results'] = dedup_stats
                    
                    logger.info(f"Deduplication removed {dedup_stats['duplicates_removed']} duplicate records")
            
            # Step 3: Final validation
            results['final_count'] = len(results['processed_records'])
            results['processing_success'] = True
            
            logger.info(f"✅ Batch processing complete: {results['original_count']} → {results['final_count']} records")
            
        except Exception as e:
            logger.error(f"Error processing batch: {e}")
            results['errors'].append(str(e))
            results['processing_success'] = False
        
        return results

# Example configuration templates
ANALYTICS_DATA_CONFIG = {
    'validation': {
        'required_fields': ['ticker', 'date', 'price_usd'],
        'field_types': {
            'ticker': 'string',
            'date': 'date', 
            'price_usd': 'float',
            'market_cap_usd': 'float',
            'pe_ratio': 'float'
        },
        'business_rules': [
            {
                'name': 'positive_price',
                'condition': 'record.get("price_usd", 0) > 0',
                'description': 'Price must be positive'
            },
            {
                'name': 'reasonable_pe_ratio', 
                'condition': 'record.get("pe_ratio") is None or (0 < record.get("pe_ratio", 0) < 1000)',
                'description': 'P/E ratio must be between 0 and 1000'
            }
        ]
    },
    'deduplication': {
        'key_fields': ['ticker', 'date'],
        'strategy': 'keep_most_recent_date'
    }
}

FINANCIAL_DATA_CONFIG = {
    'validation': {
        'required_fields': ['company_id', 'period_end', 'statement_type'],
        'field_types': {
            'company_id': 'string',
            'period_end': 'date',
            'statement_type': 'string'
        }
    },
    'deduplication': {
        'key_fields': ['company_id', 'period_end', 'statement_type'],
        'strategy': 'keep_last'
    }
}