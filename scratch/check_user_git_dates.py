import subprocess

users = [
    (8771523080, 7),
    (829340907, 1),
    (6802440927, 3),
    (136861781, 1),
    (8331716896, 3),
    (5453275202, 3),
    (1017551195, 1),
    (6294415862, 3),
    (8407485012, 1),
    (876024093, 3),
    (1233072676, 3),
    (6259201140, 3),
    (8737116544, 1),
    (1496387205, 3),
    (8014153230, 1),
    (8188275889, 3),
    (5374417847, 3),
    (1509493493, 2),
    (1752951850, 3)
]

print("Scanning git commits for user IDs...")
for uid, days in users:
    cmd = f'git log -S "{uid}" --format="%ai" bot.py'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    dates = [d.strip() for d in res.stdout.strip().split('\n') if d.strip()]
    if dates:
        # The last one is the oldest commit date (when they were first added)
        oldest_date = dates[-1]
        print(f"User: {uid} | Days: {days} | Added Date: {oldest_date}")
    else:
        print(f"User: {uid} | Days: {days} | Added Date: (Not found - likely added in current uncommitted session)")
