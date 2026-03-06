import pandas as pd
import numpy as np
from typing import Dict, Any

from utils.logger import get_logger

logger = get_logger(__name__)

class LogisticsRetailHedge:
    """
    Backtesting engine that evaluates the performance of the Port Congestion Alpha.
    Strategy: 
      If Congestion Index > 1.5 (High Delay):
        - Go LONG logistics/shipping companies (pricing power increases).
        - Go SHORT retail/import companies (inventory shortage, higher freight costs).
    """
    def __init__(self, Z_SCORE_THRESHOLD: float = 1.5):
        self.threshold = Z_SCORE_THRESHOLD
        
        # Hardcoded sector classification for demo purposes
        # In production this would come from a metadata database (e.g., GICS codes)
        self.sector_map = {
            'WMT': 'Retail',
            'TGT': 'Retail',
            'BABA': 'Retail',
            'JD': 'Retail',
            'MAERSK.B': 'Logistics',
            'ZIM': 'Logistics',
            'UPS': 'Logistics',
            'DHL': 'Logistics',
            'ASML': 'Tech',       # Added from Rotterdam logic
            'VWS.CO': 'Industrial' # Added from Rotterdam logic
        }

    def generate_target_weights(self, df_signals: pd.DataFrame) -> pd.DataFrame:
        """
        Calculates the portfolio weight for each ticker on each date based on the PCI signal.
        
        Args:
            df_signals (pd.DataFrame): Output from TickerCorrelationEngine
            
        Returns:
            pd.DataFrame: Contains ['date', 'ticker', 'target_weight']
        """
        logger.info(f"Generating target portfolio weights with threshold Z > {self.threshold}...")
        
        weights = []
        
        for _, row in df_signals.iterrows():
            date = row['date']
            ticker = row['ticker']
            pci = row['supply_chain_signal']
            sector = self.sector_map.get(ticker, 'Unknown')
            
            weight = 0.0
            
            # Simple Trading Rule
            if pci > self.threshold:
                if sector == 'Logistics':
                    weight = 1.0  # Go Long
                elif sector == 'Retail':
                    weight = -1.0 # Go Short
            elif pci < -self.threshold:
                if sector == 'Logistics':
                    weight = -0.5 # Mean reversion (freight rates drop)
                elif sector == 'Retail':
                    weight = 1.0  # Smooth supply chain, good for margins

            weights.append({
                'date': date,
                'ticker': ticker,
                'sector': sector,
                'pci_signal': pci,
                'target_weight': weight
            })
            
        return pd.DataFrame(weights)

    def calculate_metrics(self, df_returns: pd.DataFrame) -> Dict[str, float]:
        """
        Calculates standard quantitative performance metrics.
        Assumes daily returns are provided in a 'strategy_return' column.
        """
        if 'strategy_return' not in df_returns.columns:
            logger.error("Missing 'strategy_return' column in data.")
            return {}

        returns = df_returns['strategy_return']
        
        cum_ret = (1 + returns).prod() - 1
        ann_ret = cum_ret * (252 / len(returns)) if len(returns) > 0 else 0
        
        volatility = returns.std() * np.sqrt(252)
        sharpe = ann_ret / volatility if volatility > 0 else 0
        
        # Max Drawdown
        cum_returns = (1 + returns).cumprod()
        running_max = np.maximum.accumulate(cum_returns)
        drawdown = cum_returns / running_max - 1
        max_dd = drawdown.min()
        
        stats = {
            'Cumulative_Return': cum_ret,
            'Annualized_Return': ann_ret,
            'Annualized_Volatility': volatility,
            'Sharpe_Ratio': sharpe,
            'Max_Drawdown': max_dd
        }
        
        logger.info("\n--- Portfolio Performance ---")
        for k, v in stats.items():
            logger.info(f"{k}: {v:.4f}")
            
        return stats

if __name__ == "__main__":
    # Smoke Test
    engine = LogisticsRetailHedge()
    mock_signals = pd.DataFrame({
        'date': ['2026-03-01', '2026-03-01', '2026-03-02', '2026-03-02'],
        'ticker': ['MAERSK.B', 'WMT', 'MAERSK.B', 'WMT'],
        'supply_chain_signal': [2.1, 2.1, 0.5, 0.5] # Long Beach Congested on March 1
    })
    
    weights = engine.generate_target_weights(mock_signals)
    print("\n--- Target Portfolio Weights ---")
    print(weights)
