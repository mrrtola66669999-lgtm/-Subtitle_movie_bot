with open("bot.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

start_idx = None
end_idx = None
for idx, line in enumerate(lines):
    if "# Enforce quota check" in line:
        start_idx = idx
    if "keys_to_try.append((k, False))" in line and start_idx is not None and idx > start_idx:
        end_idx = idx + 1 # Include this line

print(f"Start index: {start_idx}, End index: {end_idx}")
if start_idx is not None and end_idx is not None:
    for i in range(start_idx, end_idx):
        print(f"{i}: {lines[i]}", end="")
