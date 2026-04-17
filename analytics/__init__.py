"""
Analytics Package
Contains statistics tracking and performance analysis tools
"""

from .statistics_tracker import (
    StatisticsTracker,
    ChartGenerator
)

__all__ = [
    'StatisticsTracker',
    'ChartGenerator'
]

__version__ = '1.0.0'