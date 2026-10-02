with open(r"C:\Users\TOLA168\.gemini\antigravity\brain\af32ca76-7d8c-4edb-a68c-e07b20f12e18\.system_generated\steps\6245\content.md", "r", encoding="utf-8") as f:
    content = f.read()
    if "Zy88bw" in content:
        print("Found Zy88bw in content!")
        idx = content.find("Zy88bw")
        print(content[idx-100:idx+100])
    else:
        print("Not found Zy88bw in content!")
