import pandas as pd
import numpy as np

from utils.logger import get_logger

logger = get_logger(__name__)

class CongestionIndexBuilder:
    """
    Transforms raw port dwell times into a normalized 'Port Congestion Index' (PCI).
    Uses rolling Z-Scores to identify anomalous shipping bottlenecks.
    """
    def __init__(self, rolling_window_days: int = 30):
        self.rolling_window = rolling_window_days

    def compute_pci(self, df_daily_stats: pd.DataFrame) -> pd.DataFrame:
        """
        Computes the Z-scored congestion index for each port.
        
        Args:
            df_daily_stats (pd.DataFrame): DataFrame with columns ['date', 'anchorage_port', 'avg_dwell_hours']
            
        Returns:
            pd.DataFrame: DataFrame with the new 'congestion_index' (Z-score) column.
        """
        if df_daily_stats.empty:
            logger.warning("Empty daily stats provided. Cannot compute PCI.")
            return pd.DataFrame()

        # Ensure datetime and sorting
        df_daily_stats['date'] = pd.to_datetime(df_daily_stats['date'])
        df_daily_stats = df_daily_stats.sort_values(by=['anchorage_port', 'date'])
        
        logger.info(f"Computing {self.rolling_window}-day rolling Z-score for Port Congestion Index...")
        
        def calculate_zscore(group):
            # Calculate rolling mean and standard deviation
            rolling_mean = group['avg_dwell_hours'].rolling(window=self.rolling_window, min_periods=5).mean()
            rolling_std = group['avg_dwell_hours'].rolling(window=self.rolling_window, min_periods=5).std()
            
            # Avoid division by zero
            rolling_std = rolling_std.replace(0, np.nan)
            
            # Z-Score: (Current - Mean) / StdDev
            group['congestion_index'] = (group['avg_dwell_hours'] - rolling_mean) / rolling_std
            
            # Fill early NaNs with 0 (neutral) signal
            group['congestion_index'] = group['congestion_index'].fillna(0)
            return group

        # Apply transformation per port
        df_pci = df_daily_stats.groupby('anchorage_port', group_keys=False).apply(calculate_zscore)
        
        logger.info("Congestion Index computation successfully completed.")
        return df_pci

if __name__ == "__main__":
    # Smoke Test
    dates = pd.date_range(start='2025-01-01', periods=60)
    mock_data = pd.DataFrame({
        'date': list(dates) * 2,
        'anchorage_port': ['Port of Long Beach'] * 60 + ['Port of Shanghai'] * 60,
        # Normal wait time of ~24 hours with some noise, then a spike for Long Beach
        'avg_dwell_hours': np.concatenate([
            np.random.normal(24, 2, 50), np.random.normal(72, 10, 10), # Spike at end
            np.random.normal(12, 1, 60) # Stable
        ])
    })
    
    builder = CongestionIndexBuilder(rolling_window_days=30)
    res = builder.compute_pci(mock_data)
    
    print("\n--- Recent PCI for Long Beach ---")
    print(res[res['anchorage_port'] == 'Port of Long Beach'].tail())
