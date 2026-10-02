import time
from datetime import datetime

ts = 1786959141
print(f"Timestamp: {ts}")
print(f"Human-readable: {datetime.fromtimestamp(ts)}")
print(f"Current time: {time.time()}")
print(f"Current human-readable: {datetime.fromtimestamp(time.time())}")
