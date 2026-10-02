import subprocess

target_ids = [1967360139, 1260455071, 47657271, 648541281]
for uid in target_ids:
    print(f"\n--- Git Log search for User ID: {uid} ---")
    cmd = f'git log -S "{uid}" --oneline'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(res.stdout.strip())
