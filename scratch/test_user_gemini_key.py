import os
import google.generativeai as genai

api_key = "AQ.Ab8RN6KM9y3OByKrgeboCU3jD5Wf5Zlxy-CW7_QEzBU7uYhF5g"
genai.configure(api_key=api_key.strip())

try:
    model = genai.GenerativeModel("gemini-3.5-flash")
    response = model.generate_content("Hello! Respond with the word 'SUCCESS' if you receive this.")
    print("RESPONSE TEXT:", response.text)
except Exception as e:
    import traceback
    print("ERROR OCCURRED:")
    print(str(e))
    traceback.print_exc()
