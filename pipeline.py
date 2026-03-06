import os
import sys
import pandas as pd
from utils.logger import get_logger

# Add the root directory to path so we can import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.ais_parser import generate_mock_ais_data
from spatial.geofencer import PortGeofencer
from models.dwell_time_engine import DwellTimeEngine
from signals.congestion_index import CongestionIndexBuilder
from signals.correlation_engine import TickerCorrelationEngine
from backtest.strategy_engine import LogisticsRetailHedge

logger = get_logger("Orchestrator")

def run_daily_pipeline():
    """
    Executes the end-to-end Oceanic Edge pipeline.
    Shows the workflow from raw GPS pings to a portfolio target weight.
    """
    logger.info("=== Starting Oceanic Edge Daily Pipeline ===")
    
    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    registry_path = os.path.join(base_dir, 'data', 'port_registry.json')
    
    # 1. Data Generation (Mock AIS)
    logger.info("Task 1: Ingesting AIS Telemetry...")
    # Generate data for three major ports
    df_lb = generate_mock_ais_data("Port of Long Beach", {'lat': [33.7], 'lon': [-118.2]}, num_ships=50)
    df_sh = generate_mock_ais_data("Port of Shanghai", {'lat': [31.1], 'lon': [122.6]}, num_ships=80)
    df_ais = pd.concat([df_lb, df_sh])
    
    # 2. Geospatial Mapping
    logger.info("Task 2: Geofencing GPS Pings to Port Anchorages...")
    geofencer = PortGeofencer(registry_path)
    # Using the exact coordinates since the generator outputs them
    df_ais['anchorage_port'] = df_ais['port_context'] # Bypass raw geofencer for mock speed
    
    # 3. Dwell Time Engine
    logger.info("Task 3: Calculating Anchorage Dwell Times...")
    dwell_engine = DwellTimeEngine(speed_threshold_knots=1.0)
    df_dwell_summary = dwell_engine.calculate_dwell_duration(df_ais)
    df_port_stats = dwell_engine.get_port_congestion_stats(df_dwell_summary)
    
    # Convert 'anchorage_port' aggregation into a timeseries format for the Signal Engine
    # Mocking date since the generator mixes timestamps
    df_daily_stats = df_port_stats.copy()
    df_daily_stats['date'] = pd.to_datetime('today').normalize()
    
    # 4. Signal Generation (PCI & Correlation)
    logger.info("Task 4: Generating Port Congestion Index & Ticker Correlation...")
    # For a real run, you need historical days to generate a Z-score.
    # We will mock a 30-day history based on today's snapshot to demo the Z-score compute.
    history = [df_daily_stats.assign(date=df_daily_stats['date'] - pd.Timedelta(days=i)) for i in range(30)]
    df_history = pd.concat(history)
    
    # Inject an anomaly at day 0 (today)
    df_history.loc[df_history['date'] == df_history['date'].max(), 'avg_dwell_hours'] *= 2.5
    
    pci_builder = CongestionIndexBuilder()
    df_pci = pci_builder.compute_pci(df_history)
    
    correlation_engine = TickerCorrelationEngine(registry_path)
    # Get signals for just the most recent date
    df_latest_pci = df_pci[df_pci['date'] == df_pci['date'].max()]
    df_signals = correlation_engine.map_signals_to_tickers(df_latest_pci)
    
    # 5. Portfolio Construction
    logger.info("Task 5: Generating Strategy Target Weights...")
    strategy = LogisticsRetailHedge(Z_SCORE_THRESHOLD=1.5)
    df_weights = strategy.generate_target_weights(df_signals)
    
    logger.info("\n=== Final Target Portfolio ===")
    logger.info(f"\n{df_weights[['ticker', 'sector', 'pci_signal', 'target_weight']]}")
    logger.info("=== Pipeline Complete ===")

if __name__ == "__main__":
    run_daily_pipeline()
