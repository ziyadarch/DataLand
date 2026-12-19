"""Static park model: the dimensions every source shares. Keys here never change."""
import pandas as pd

ZONES = ["Main Street", "Data Lake Bay", "Pipeline Peak", "Stream Valley", "Warehouse Wharf"]

RIDES = pd.DataFrame(
    [
        (1, "Batch Coaster", "Pipeline Peak", 120, 1.2),
        (2, "Stream Rapids", "Stream Valley", 80, 1.0),
        (3, "Lakehouse Drop", "Data Lake Bay", 60, 0.9),
        (4, "Schema Spinner", "Main Street", 40, 0.6),
        (5, "Kafka Carousel", "Stream Valley", 50, 0.5),
        (6, "Shuffle Swings", "Warehouse Wharf", 30, 0.4),
        (7, "Index Express", "Main Street", 100, 0.8),
        (8, "Join Junction", "Warehouse Wharf", 70, 0.7),
    ],
    columns=["ride_id", "ride_name", "zone", "capacity_per_hour", "popularity"],
)

OUTLETS = pd.DataFrame(
    [
        (1, "Byte Burgers", "food", "Main Street"),
        (2, "Parquet Pizza", "food", "Data Lake Bay"),
        (3, "Cache Coffee", "drinks", "Main Street"),
        (4, "Commit Candy", "snacks", "Stream Valley"),
        (5, "Gift Shop", "retail", "Main Street"),
        (6, "Merge Merch", "retail", "Warehouse Wharf"),
    ],
    columns=["outlet_id", "outlet_name", "category", "zone"],
)

TICKET_TYPES = pd.DataFrame(
    [
        (1, "adult", 250.0, 0.60),
        (2, "child", 150.0, 0.25),
        (3, "senior", 120.0, 0.05),
        (4, "vip", 600.0, 0.10),
    ],
    columns=["ticket_type_id", "ticket_type", "price", "share"],
)

OUTLET_AVG_SPEND = {"food": 60.0, "drinks": 20.0, "snacks": 25.0, "retail": 120.0}
