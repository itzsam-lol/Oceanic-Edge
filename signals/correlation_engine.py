import pandas as pd
import json

from utils.logger import get_logger

logger = get_logger(__name__)

class TickerCorrelationEngine:
    """
    Maps generated Port Congestion Indices (PCI) to specific tradable tickers 
    to create a Logistics-Retail Alpha factor.
    """
    def __init__(self, registry_path: str):
        self.registry_path = registry_path
        self.port_to_tickers = self._load_ticker_mappings()

    def _load_ticker_mappings(self) -> dict:
        """Loads the mapping of Ports to exposed Tickers."""
        mappings = {}
        try:
            with open(self.registry_path, 'r') as f:
                data = json.load(f)
            
            for port in data.get('ports', []):
                mappings[port['name']] = port.get('ticker_exposure', [])
            
            logger.info(f"Loaded ticker exposures for {len(mappings)} ports.")
            return mappings
        except Exception as e:
            logger.error(f"Failed to load registry: {e}")
            return {}

    def map_signals_to_tickers(self, df_pci: pd.DataFrame) -> pd.DataFrame:
        """
        Expands the Port signals into a Ticker-level signal DataFrame.
        
        Args:
            df_pci (pd.DataFrame): DataFrame with ['date', 'anchorage_port', 'congestion_index']
            
        Returns:
            pd.DataFrame: DataFrame with ['date', 'ticker', 'supply_chain_signal']
        """
        logger.info("Mapping Port Congestion -> Equity Tickers...")
        
        # We need a cross-sectional logic. If Port is congested (PCI > 0), 
        # what does it mean for the ticker?
        # A simple model: Retailers (WMT, TGT) have NEGATIVE exposure to congestion (delayed inventory).
        # Logistics (ZIM, MAERSK) have POSITIVE exposure (freight rates spike).
        # For simplicity in this demo, let's treat the 'supply_chain_signal' as 
        # purely the Port's congestion index. The backtest engine will decide Short/Long based on sector.
        
        records = []
        for _, row in df_pci.iterrows():
            port = row['anchorage_port']
            date = row['date']
            pci = row['congestion_index']
            
            tickers = self.port_to_tickers.get(port, [])
            for ticker in tickers:
                records.append({
                    'date': date,
                    'ticker': ticker,
                    'port_source': port,
                    'supply_chain_signal': pci  # The raw Z-Score
                })
                
        df_signals = pd.DataFrame(records)
        logger.info(f"Generated {len(df_signals)} ticker-level signal points.")
        return df_signals

if __name__ == "__main__":
    import os
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    registry_path = os.path.join(project_root, 'data', 'port_registry.json')
    
    engine = TickerCorrelationEngine(registry_path)
    mock_pci = pd.DataFrame({
        'date': ['2026-03-01', '2026-03-01'],
        'anchorage_port': ['Port of Long Beach', 'Port of Shanghai'],
        'congestion_index': [2.5, -0.5] # LB is congested, SH is flowing
    })
    
    signals = engine.map_signals_to_tickers(mock_pci)
    print("\n--- Ticker Signals ---")
    print(signals)
