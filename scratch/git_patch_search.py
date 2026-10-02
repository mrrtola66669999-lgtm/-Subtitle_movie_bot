import subprocess

target_ids = [1967360139, 1260455071, 47657271, 648541281]
for uid in target_ids:
    print(f"\nSearching patch history for: {uid}")
    cmd = f'git log -p -G"{uid}" --oneline'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    lines = res.stdout.strip().split('\n')
    for l in lines:
        if l:
            print(f"  {l}")
