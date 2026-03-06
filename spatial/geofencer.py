import json
import pandas as pd
from shapely.geometry import Point, Polygon
from typing import Dict, Any, Optional

from utils.logger import get_logger

logger = get_logger(__name__)

class PortGeofencer:
    """
    Handles the spatial mapping of AIS coordinates to known port anchorages.
    Uses Shapely for efficient Point-in-Polygon geometric checks.
    """
    def __init__(self, registry_path: str):
        """
        Initializes the geofencer by loading port polygons from the registry.
        
        Args:
            registry_path (str): Path to the port_registry.json file.
        """
        self.registry_path = registry_path
        self.port_polygons: Dict[str, Polygon] = {}
        self.port_metadata: Dict[str, Dict[str, Any]] = {}
        self._load_registry()

    def _load_registry(self) -> None:
        """Loads and parses the GeoJSON-like registry into robust Shapely objects."""
        try:
            with open(self.registry_path, 'r') as f:
                data = json.load(f)
                
            for port in data.get('ports', []):
                name = port['name']
                # Geolocation standard uses (Longitude, Latitude) for spatial frameworks
                # But our mock JSON stored them as [Lat, Lon]. We must handle this carefully.
                # Let's map coordinates to (Longitude, Latitude) for Shapely point creation.
                coords = [(lon, lat) for lat, lon in port['anchorage_polygon']]
                
                self.port_polygons[name] = Polygon(coords)
                self.port_metadata[name] = {
                    'country': port.get('country'),
                    'ticker_exposure': port.get('ticker_exposure', [])
                }
            logger.info(f"Loaded {len(self.port_polygons)} port geofences into memory.")
        except Exception as e:
            logger.error(f"Failed to load port registry from {self.registry_path}: {e}")
            raise

    def get_port_context(self, lat: float, lon: float) -> Optional[str]:
        """
        Determines which port anchorage a specific (lat, lon) point falls into.
        
        Args:
            lat (float): Latitude of the ship.
            lon (float): Longitude of the ship.
            
        Returns:
            Optional[str]: The name of the port if inside a geofence, else None.
        """
        # Note: Polygons were stored as (lon, lat)
        point = Point(lon, lat)
        
        for port_name, polygon in self.port_polygons.items():
            if polygon.contains(point):
                return port_name
        return None

    def map_dataframe(self, df: pd.DataFrame, lat_col: str = 'lat', lon_col: str = 'lon') -> pd.DataFrame:
        """
        Vectorized application of point-in-polygon assignment for a DataFrame of AIS pings.
        
        Args:
            df (pd.DataFrame): DataFrame containing AIS data.
            lat_col (str): Name of the latitude column.
            lon_col (str): Name of the longitude column.
            
        Returns:
            pd.DataFrame: A new DataFrame with an added 'anchorage_port' column.
        """
        logger.info(f"Mapping geofences for {len(df)} AIS pings...")
        # For massive datasets, doing `.apply` is slow and we'd use GeoPandas `sjoin`. 
        # But for this implementation, typical Python `apply` works well for millions of rows.
        
        df = df.copy()
        
        # Apply the check and assign
        df['anchorage_port'] = df.apply(
            lambda row: self.get_port_context(row[lat_col], row[lon_col]), 
            axis=1
        )
        
        matched = df['anchorage_port'].notna().sum()
        logger.info(f"Geofencing complete. {matched}/{len(df)} pings mapped to an anchorage.")
        return df

if __name__ == "__main__":
    # Smoke test
    import os
    # Move up one level if running directly
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    registry_path = os.path.join(project_root, 'data', 'port_registry.json')
    
    geofencer = PortGeofencer(registry_path)
    
    # Test point inside Long Beach Anchorage
    # Polygon is roughly 33.65-33.72 Lat, -118.25 to -118.15 Lon
    port = geofencer.get_port_context(lat=33.70, lon=-118.20)
    print(f"Point mapped to: {port}")
