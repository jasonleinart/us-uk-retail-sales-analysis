"""
Cache Management Service for UK vs US Retail Intelligence Dashboard
===================================================================

This module provides intelligent caching strategies, cache invalidation,
and performance optimization for the dashboard data services.
"""

import pandas as pd
import numpy as np
import json
import pickle
import hashlib
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
import streamlit as st
import logging
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class CacheLevel(Enum):
    """Cache levels with different TTL and invalidation policies"""
    PERMANENT = "permanent"     # Config data, rarely changes
    LONG = "long"              # Historical data, changes daily
    MEDIUM = "medium"          # Processed data, changes hourly  
    SHORT = "short"            # Real-time data, changes frequently
    SESSION = "session"        # User session data

@dataclass
class CacheEntry:
    """Cache entry metadata"""
    key: str
    data: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    ttl_seconds: int
    cache_level: CacheLevel
    data_size_bytes: int
    invalidation_tags: List[str]

@dataclass
class CacheStats:
    """Cache performance statistics"""
    total_entries: int
    total_size_bytes: int
    hit_rate: float
    miss_rate: float
    avg_access_time_ms: float
    memory_usage_mb: float
    expired_entries: int
    invalidated_entries: int

class CacheManager:
    """
    Intelligent cache manager with multi-level caching, automatic invalidation,
    and performance monitoring for the dashboard
    """
    
    def __init__(self, 
                 max_memory_mb: int = 512,
                 default_ttl_seconds: int = 3600,
                 enable_disk_cache: bool = True,
                 cache_dir: str = "./cache"):
        
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.default_ttl_seconds = default_ttl_seconds
        self.enable_disk_cache = enable_disk_cache
        self.cache_dir = Path(cache_dir)
        
        # In-memory cache storage
        self._cache_entries: Dict[str, CacheEntry] = {}
        self._access_times: List[float] = []
        self._hit_count = 0
        self._miss_count = 0
        
        # Cache level configurations
        self.level_configs = {
            CacheLevel.PERMANENT: {'ttl': 86400 * 7, 'priority': 1},  # 1 week
            CacheLevel.LONG: {'ttl': 86400, 'priority': 2},           # 1 day
            CacheLevel.MEDIUM: {'ttl': 3600, 'priority': 3},          # 1 hour
            CacheLevel.SHORT: {'ttl': 300, 'priority': 4},            # 5 minutes
            CacheLevel.SESSION: {'ttl': 1800, 'priority': 5}          # 30 minutes
        }
        
        # Create cache directory
        if self.enable_disk_cache:
            self.cache_dir.mkdir(exist_ok=True)
            
        logger.info(f"Cache manager initialized with {max_memory_mb}MB limit")
    
    def get(self, 
            key: str, 
            cache_level: CacheLevel = CacheLevel.MEDIUM,
            tags: List[str] = None) -> Optional[Any]:
        """Retrieve data from cache with performance tracking"""
        start_time = time.time()
        
        try:
            # Generate cache key with level prefix
            cache_key = self._generate_cache_key(key, cache_level, tags or [])
            
            # Check in-memory cache first
            if cache_key in self._cache_entries:
                entry = self._cache_entries[cache_key]
                
                # Check if expired
                if self._is_expired(entry):
                    self._remove_entry(cache_key)
                    self._record_miss(start_time)
                    return None
                
                # Update access metadata
                entry.last_accessed = datetime.now()
                entry.access_count += 1
                
                self._record_hit(start_time)
                return entry.data
            
            # Check disk cache if enabled
            if self.enable_disk_cache:
                disk_data = self._load_from_disk(cache_key)
                if disk_data is not None:
                    # Promote to memory cache
                    self.set(key, disk_data, cache_level, tags or [])
                    self._record_hit(start_time)
                    return disk_data
            
            self._record_miss(start_time)
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving from cache: {e}")
            self._record_miss(start_time)
            return None
    
    def set(self, 
            key: str, 
            data: Any, 
            cache_level: CacheLevel = CacheLevel.MEDIUM,
            tags: List[str] = None,
            custom_ttl: Optional[int] = None) -> bool:
        """Store data in cache with intelligent eviction"""
        try:
            cache_key = self._generate_cache_key(key, cache_level, tags or [])
            
            # Calculate data size
            data_size = self._calculate_size(data)
            
            # Check if we need to evict entries
            if self._needs_eviction(data_size):
                self._evict_entries(data_size)
            
            # Create cache entry
            ttl = custom_ttl or self.level_configs[cache_level]['ttl']
            entry = CacheEntry(
                key=cache_key,
                data=data,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                ttl_seconds=ttl,
                cache_level=cache_level,
                data_size_bytes=data_size,
                invalidation_tags=tags or []
            )
            
            # Store in memory
            self._cache_entries[cache_key] = entry
            
            # Store to disk if enabled and data is serializable
            if self.enable_disk_cache and cache_level in [CacheLevel.LONG, CacheLevel.PERMANENT]:
                self._save_to_disk(cache_key, data)
            
            logger.debug(f"Cached data with key: {cache_key}, size: {data_size} bytes")
            return True
            
        except Exception as e:
            logger.error(f"Error storing to cache: {e}")
            return False
    
    def invalidate(self, 
                   key_pattern: Optional[str] = None, 
                   tags: List[str] = None,
                   cache_level: Optional[CacheLevel] = None) -> int:
        """Invalidate cache entries by pattern, tags, or level"""
        invalidated_count = 0
        
        try:
            keys_to_remove = []
            
            for cache_key, entry in self._cache_entries.items():
                should_invalidate = False
                
                # Match by key pattern
                if key_pattern and key_pattern in cache_key:
                    should_invalidate = True
                
                # Match by tags
                if tags and any(tag in entry.invalidation_tags for tag in tags):
                    should_invalidate = True
                
                # Match by cache level
                if cache_level and entry.cache_level == cache_level:
                    should_invalidate = True
                
                if should_invalidate:
                    keys_to_remove.append(cache_key)
            
            # Remove matched entries
            for key in keys_to_remove:
                self._remove_entry(key)
                invalidated_count += 1
            
            logger.info(f"Invalidated {invalidated_count} cache entries")
            return invalidated_count
            
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")
            return 0
    
    def clear_all(self) -> bool:
        """Clear all cache entries"""
        try:
            self._cache_entries.clear()
            self._hit_count = 0
            self._miss_count = 0
            self._access_times.clear()
            
            # Clear disk cache
            if self.enable_disk_cache and self.cache_dir.exists():
                for cache_file in self.cache_dir.glob("*.cache"):
                    cache_file.unlink()
            
            logger.info("Cleared all cache entries")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False
    
    def get_stats(self) -> CacheStats:
        """Get comprehensive cache performance statistics"""
        try:
            total_entries = len(self._cache_entries)
            total_size = sum(entry.data_size_bytes for entry in self._cache_entries.values())
            
            # Calculate hit rate
            total_requests = self._hit_count + self._miss_count
            hit_rate = self._hit_count / total_requests if total_requests > 0 else 0.0
            miss_rate = 1.0 - hit_rate
            
            # Calculate average access time
            avg_access_time = np.mean(self._access_times) * 1000 if self._access_times else 0.0
            
            # Memory usage
            memory_usage_mb = total_size / (1024 * 1024)
            
            # Count expired entries
            now = datetime.now()
            expired_count = sum(
                1 for entry in self._cache_entries.values()
                if (now - entry.created_at).total_seconds() > entry.ttl_seconds
            )
            
            return CacheStats(
                total_entries=total_entries,
                total_size_bytes=total_size,
                hit_rate=hit_rate,
                miss_rate=miss_rate,
                avg_access_time_ms=avg_access_time,
                memory_usage_mb=memory_usage_mb,
                expired_entries=expired_count,
                invalidated_entries=0  # Would need separate tracking
            )
            
        except Exception as e:
            logger.error(f"Error calculating cache stats: {e}")
            return CacheStats(0, 0, 0.0, 1.0, 0.0, 0.0, 0, 0)
    
    def cleanup_expired(self) -> int:
        """Remove expired cache entries"""
        removed_count = 0
        
        try:
            keys_to_remove = []
            
            for cache_key, entry in self._cache_entries.items():
                if self._is_expired(entry):
                    keys_to_remove.append(cache_key)
            
            for key in keys_to_remove:
                self._remove_entry(key)
                removed_count += 1
            
            logger.info(f"Cleaned up {removed_count} expired cache entries")
            return removed_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired entries: {e}")
            return 0
    
    # Streamlit-specific caching decorators
    
    def cache_data(self, 
                   ttl: Optional[int] = None,
                   cache_level: CacheLevel = CacheLevel.MEDIUM,
                   tags: List[str] = None):
        """Decorator for caching function results with Streamlit integration"""
        def decorator(func: Callable) -> Callable:
            # Use Streamlit's native caching with our TTL
            effective_ttl = ttl or self.level_configs[cache_level]['ttl']
            
            @st.cache_data(ttl=effective_ttl)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)
            
            return wrapper
        return decorator
    
    def cache_resource(self, cache_level: CacheLevel = CacheLevel.LONG):
        """Decorator for caching expensive resources with Streamlit"""
        def decorator(func: Callable) -> Callable:
            @st.cache_resource
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    # Private helper methods
    
    def _generate_cache_key(self, key: str, level: CacheLevel, tags: List[str]) -> str:
        """Generate a unique cache key with level and tags"""
        # Create a hash of the key components for consistency
        key_components = f"{level.value}:{key}:{':'.join(sorted(tags))}"
        return hashlib.md5(key_components.encode()).hexdigest()[:16]
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Check if a cache entry has expired"""
        age_seconds = (datetime.now() - entry.created_at).total_seconds()
        return age_seconds > entry.ttl_seconds
    
    def _calculate_size(self, data: Any) -> int:
        """Calculate approximate size of data in bytes"""
        try:
            if isinstance(data, pd.DataFrame):
                return data.memory_usage(deep=True).sum()
            elif isinstance(data, (dict, list)):
                return len(json.dumps(data, default=str).encode())
            elif isinstance(data, str):
                return len(data.encode())
            else:
                return len(pickle.dumps(data))
        except Exception:
            return 1024  # Default size estimate
    
    def _needs_eviction(self, new_data_size: int) -> bool:
        """Check if we need to evict entries to make room"""
        current_size = sum(entry.data_size_bytes for entry in self._cache_entries.values())
        return (current_size + new_data_size) > self.max_memory_bytes
    
    def _evict_entries(self, required_space: int) -> None:
        """Evict cache entries using LRU policy with level priorities"""
        # Sort entries by priority (level) and last accessed time
        entries_by_priority = sorted(
            self._cache_entries.items(),
            key=lambda x: (
                self.level_configs[x[1].cache_level]['priority'],
                x[1].last_accessed
            ),
            reverse=True
        )
        
        freed_space = 0
        
        for cache_key, entry in entries_by_priority:
            if freed_space >= required_space:
                break
            
            freed_space += entry.data_size_bytes
            self._remove_entry(cache_key)
            logger.debug(f"Evicted cache entry: {cache_key}")
    
    def _remove_entry(self, cache_key: str) -> None:
        """Remove a cache entry from memory and disk"""
        if cache_key in self._cache_entries:
            del self._cache_entries[cache_key]
        
        # Remove from disk if exists
        if self.enable_disk_cache:
            disk_path = self.cache_dir / f"{cache_key}.cache"
            if disk_path.exists():
                disk_path.unlink()
    
    def _save_to_disk(self, cache_key: str, data: Any) -> bool:
        """Save data to disk cache"""
        try:
            disk_path = self.cache_dir / f"{cache_key}.cache"
            
            if isinstance(data, pd.DataFrame):
                data.to_parquet(disk_path)
            else:
                with open(disk_path, 'wb') as f:
                    pickle.dump(data, f)
            
            return True
            
        except Exception as e:
            logger.warning(f"Could not save to disk cache: {e}")
            return False
    
    def _load_from_disk(self, cache_key: str) -> Optional[Any]:
        """Load data from disk cache"""
        try:
            disk_path = self.cache_dir / f"{cache_key}.cache"
            
            if not disk_path.exists():
                return None
            
            # Check file age
            file_age = time.time() - disk_path.stat().st_mtime
            if file_age > self.default_ttl_seconds:
                disk_path.unlink()  # Remove expired file
                return None
            
            # Try to load as parquet first (for DataFrames)
            try:
                return pd.read_parquet(disk_path)
            except:
                # Fall back to pickle
                with open(disk_path, 'rb') as f:
                    return pickle.load(f)
                    
        except Exception as e:
            logger.warning(f"Could not load from disk cache: {e}")
            return None
    
    def _record_hit(self, start_time: float) -> None:
        """Record a cache hit with timing"""
        self._hit_count += 1
        self._access_times.append(time.time() - start_time)
        
        # Keep only last 1000 access times
        if len(self._access_times) > 1000:
            self._access_times = self._access_times[-1000:]
    
    def _record_miss(self, start_time: float) -> None:
        """Record a cache miss with timing"""
        self._miss_count += 1
        self._access_times.append(time.time() - start_time)

class SmartCacheDecorator:
    """Smart caching decorator with automatic invalidation triggers"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
    
    def smart_cache(self, 
                    cache_level: CacheLevel = CacheLevel.MEDIUM,
                    invalidate_on: List[str] = None,
                    key_generator: Optional[Callable] = None):
        """
        Smart caching decorator that automatically invalidates based on triggers
        
        Args:
            cache_level: Cache level for TTL and priority
            invalidate_on: List of events that should invalidate this cache
            key_generator: Custom function to generate cache key from args
        """
        def decorator(func: Callable) -> Callable:
            def wrapper(*args, **kwargs):
                # Generate cache key
                if key_generator:
                    cache_key = key_generator(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{hash((args, tuple(sorted(kwargs.items()))))}"
                
                # Try to get from cache
                cached_result = self.cache_manager.get(
                    cache_key, 
                    cache_level, 
                    invalidate_on or []
                )
                
                if cached_result is not None:
                    return cached_result
                
                # Execute function and cache result
                result = func(*args, **kwargs)
                self.cache_manager.set(
                    cache_key, 
                    result, 
                    cache_level, 
                    invalidate_on or []
                )
                
                return result
            
            return wrapper
        return decorator

# Export classes for easy import
__all__ = [
    'CacheManager', 
    'SmartCacheDecorator', 
    'CacheLevel', 
    'CacheEntry', 
    'CacheStats'
]