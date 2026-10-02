with open(r"C:\Users\TOLA168\.gemini\antigravity\brain\af32ca76-7d8c-4edb-a68c-e07b20f12e18\.system_generated\steps\6245\content.md", "r", encoding="utf-8") as f:
    content = f.read()
    if "Zz27Zw" in content:
        print("Found Zz27Zw in content!")
        # Find the line/context containing Zz27Zw
        idx = content.find("Zz27Zw")
        print(content[idx-100:idx+100])
    else:
        print("Not found Zz27Zw in content!")
