import pandas as pd
import numpy as np
from typing import Dict, Optional

from utils.logger import get_logger

logger = get_logger(__name__)

class DwellTimeEngine:
    """
    Calculates the 'Dwell Time' of ships in port anchorages using spatiotemporal AIS data.
    """
    def __init__(self, speed_threshold_knots: float = 1.0):
        """
        Args:
            speed_threshold_knots (float): The speed below which a ship is considered 'anchored' or 'dwelling'.
        """
        self.speed_threshold = speed_threshold_knots

    def calculate_dwell_duration(self, df_ais: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregates continuous waiting periods for ships within port geofences.
        
        Args:
            df_ais (pd.DataFrame): DataFrame with columns ['ship_id', 'timestamp', 'speed_knots', 'anchorage_port'].
            
        Returns:
            pd.DataFrame: A summary DataFrame showing total dwell time per ship per port.
        """
        logger.info(f"Processing {len(df_ais)} AIS records for dwell time calculation...")
        
        # Ensure timestamp is datetime
        df_ais['timestamp'] = pd.to_datetime(df_ais['timestamp'])
        
        # Filter for ships that are actually in an anchorage and moving slowly
        df_dwelling = df_ais[
            (df_ais['anchorage_port'].notna()) & 
            (df_ais['speed_knots'] <= self.speed_threshold)
        ].copy()
        
        if df_dwelling.empty:
            logger.warning("No dwelling recorded in this period. All ships moving or outside ports.")
            return pd.DataFrame()

        # Sort chronologically to correctly identify continuous periods
        df_dwelling = df_dwelling.sort_values(by=['ship_id', 'timestamp'])
        
        # Group by Ship and Port, and calculate the time difference between the first and last ping
        # in that specific continuous event.
        # For a simplified aggregation:
        summary = df_dwelling.groupby(['anchorage_port', 'ship_id']).agg(
            arrival_time=('timestamp', 'min'),
            departure_time=('timestamp', 'max'),
            ping_count=('timestamp', 'count')
        ).reset_index()
        
        # Calculate dwell time in hours
        summary['dwell_time_hours'] = (summary['departure_time'] - summary['arrival_time']).dt.total_seconds() / 3600.0
        
        logger.info(f"Calculated dwell times for {len(summary)} distinct ship anchorage events.")
        return summary

    def get_port_congestion_stats(self, df_summary: pd.DataFrame) -> pd.DataFrame:
        """
        Rolls up ship-level dwell times into a port-level congestion metric.
        
        Args:
            df_summary (pd.DataFrame): The output from calculate_dwell_duration.
            
        Returns:
            pd.DataFrame: Port-level averages and total wait times.
        """
        if df_summary.empty:
            return pd.DataFrame()
            
        congestion = df_summary.groupby('anchorage_port').agg(
            ships_in_queue=('ship_id', 'nunique'),
            avg_dwell_hours=('dwell_time_hours', 'mean'),
            max_dwell_hours=('dwell_time_hours', 'max')
        ).reset_index()
        
        logger.info(f"Generated congestion stats for {len(congestion)} ports.")
        return congestion

if __name__ == "__main__":
    # Smoke test with mock data
    import os
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ais_path = os.path.join(project_root, 'data', 'sample_ais_pings.csv')
    
    if os.path.exists(ais_path):
        engine = DwellTimeEngine()
        df = pd.read_csv(ais_path)
        # Mock the 'anchorage_port' column since we didn't run the geofencer
        df['anchorage_port'] = df['port_context'] 
        
        summary = engine.calculate_dwell_duration(df)
        stats = engine.get_port_congestion_stats(summary)
        print("\n--- Port Congestion Output ---")
        print(stats)
