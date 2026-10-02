from datetime import datetime, timezone, timedelta
ts = 1787553459
dt = datetime.fromtimestamp(ts, timezone(timedelta(hours=7)))
print(f"Timestamp: {ts}")
print(f"Local time (Cambodia): {dt.strftime('%Y-%m-%d %H:%M:%S')}")
