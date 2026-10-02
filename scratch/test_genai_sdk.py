import google.generativeai as genai

key1 = "AQ.Ab8RN6LXsunVsBJ75m3I3VE2E6dlJ2nWshcJS6godQXk8C4H8w"
key2 = "AQ.Ab8RN6LgN4kOHXfD-NZJ5RFBIuUi_A2Bi4ILy0tUOTJBHv4I3A"

for k in [key1, key2]:
    print(f"\n--- Testing Key: {k[:20]}... ---")
    try:
        genai.configure(api_key=k)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content("Say hello in one word")
        print("SDK SUCCESS:", response.text)
    except Exception as e:
        print("SDK Error:", e)
