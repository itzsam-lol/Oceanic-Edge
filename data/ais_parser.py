import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_mock_ais_data(port_name, coord_range, num_ships=5):
    """
    Generates dummy AIS pings for a specific port area.
    """
    data = []
    start_time = datetime.now() - timedelta(days=7)
    
    ship_ids = [f"SHIP_{i:03d}" for i in range(num_ships)]
    
    for ship_id in ship_ids:
        # Each ship gets ~50 pings
        for i in range(50):
            timestamp = start_time + timedelta(hours=i*3)
            # Create a 'path' - moves slightly or stays stationary
            is_anchored = np.random.choice([True, False], p=[0.7, 0.3])
            
            lat = coord_range['lat'][0] + np.random.uniform(-0.02, 0.02)
            lon = coord_range['lon'][0] + np.random.uniform(-0.02, 0.02)
            
            speed = 0.1 if is_anchored else np.random.uniform(5.0, 15.0)
            
            data.append({
                "timestamp": timestamp.isoformat(),
                "ship_id": ship_id,
                "lat": lat,
                "lon": lon,
                "speed_knots": speed,
                "heading": np.random.randint(0, 360),
                "port_context": port_name
            })
            
    return pd.DataFrame(data)

if __name__ == "__main__":
    # Example: Long Beach Area
    lb_coords = {'lat': [33.7], 'lon': [-118.2]}
    df = generate_mock_ais_data("Port of Long Beach", lb_coords)
    df.to_csv("data/sample_ais_pings.csv", index=False)
    print(f"Generated {len(df)} mock AIS pings for testing.")
