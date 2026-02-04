import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
import joblib

# --- 1. BALANCED DATASET ---
data = [
    # === CRITICAL DISASTERS (Keep these) ===
    ("Help! My house is on fire!", "CRITICAL", "Fire"),
    ("Building collapsed, people trapped", "CRITICAL", "Search and Rescue"),
    ("Flood water entering first floor", "CRITICAL", "Flood"),
    ("Severe chest pain, heart attack", "CRITICAL", "Medical/Supplies"),
    ("Gunshots fired, active shooter", "CRITICAL", "Violence"),
    ("Baby cannot breathe, choking", "CRITICAL", "Medical/Supplies"),
    ("We are trapped under debris", "CRITICAL", "Search and Rescue"),
    ("Gas leak, smell is strong", "CRITICAL", "Fire"),
    ("Bleeding heavily from leg", "CRITICAL", "Medical/Supplies"),
    ("Car accident, flipped over", "CRITICAL", "Medical/Supplies"),
    ("Drowning in river", "CRITICAL", "Flood"),
    
    # === HIGH URGENCY ===
    ("Need insulin immediately", "HIGH", "Medical/Supplies"),
    ("Water rising fast", "HIGH", "Flood"),
    ("Rioters burning cars", "HIGH", "Violence"),
    ("Short circuit sparks", "HIGH", "Fire"),
    ("No food for 3 days", "HIGH", "Medical/Supplies"),
    
    # === MEDIUM URGENCY ===
    ("Power cut in the area", "MEDIUM", "General"),
    ("Need directions to shelter", "MEDIUM", "Evacuation"),
    ("My phone battery is low", "MEDIUM", "General"),
    ("Road blocked by tree", "MEDIUM", "General"),
    ("Need fresh water packets", "MEDIUM", "Medical/Supplies"),

    # === LOW URGENCY / NOISE (THE FIX) ===
    # We teach the AI that greetings and random text are NOT emergencies
    ("Hello", "LOW", "General"),
    ("Hi there", "LOW", "General"),
    ("Good morning", "LOW", "General"),
    ("Is this working?", "LOW", "General"),
    ("Test message", "LOW", "General"),
    ("Testing 123", "LOW", "General"),
    ("How are you?", "LOW", "General"),
    ("Nice weather today", "LOW", "General"),
    ("I am safe now", "LOW", "General"),
    ("Just checking the app", "LOW", "General"),
    ("What is this?", "LOW", "General"),
    ("Cool design", "LOW", "General"),
    ("My name is John", "LOW", "General"),
    ("Yo", "LOW", "General"),
    ("Ok", "LOW", "General"),
    ("Thank you", "LOW", "General"),
    ("Thanks for help", "LOW", "General"),
    ("Where is the settings menu?", "LOW", "General"),
    ("Can I order pizza?", "LOW", "General"),
    ("Not an emergency", "LOW", "General"),
    ("False alarm", "LOW", "General"),
    ("I pressed this by mistake", "LOW", "General"),
    ("Sorry wrong number", "LOW", "General"),
    ("Start", "LOW", "General"),
    ("Stop", "LOW", "General"),
    ("Login", "LOW", "General"),
    ("Signup", "LOW", "General"),
    ("Hey", "LOW", "General"),
    ("Sup", "LOW", "General"),
    ("I am fine", "LOW", "General"),
    ("We are okay", "LOW", "General"),
    ("Mark me safe", "LOW", "General"),
    ("All clear here", "LOW", "General"),
    ("Rain stopped", "LOW", "Flood"),
    ("Fire is out", "LOW", "Fire"),
]

# --- 2. PREPARE DATA ---
df = pd.DataFrame(data, columns=["text", "urgency", "category"])

print(f"🧠 Training on {len(df)} balanced scenarios...")

# --- 3. TRAIN MODELS ---
# Using Tfidf (Words -> Numbers) and Linear SVC (Best for short text)
model_urgency = make_pipeline(TfidfVectorizer(), SVC(kernel='linear', probability=True))
model_urgency.fit(df['text'], df['urgency'])

model_category = make_pipeline(TfidfVectorizer(), SVC(kernel='linear', probability=True))
model_category.fit(df['text'], df['category'])

# --- 4. SANITY CHECK ---
print("\n--- 🧪 SANITY CHECK ---")
checks = ["Hello", "Fire in the building", "Testing 123", "I am bleeding"]
for c in checks:
    pred = model_urgency.predict([c])[0]
    print(f"'{c}' -> {pred}")

# --- 5. SAVE ---
joblib.dump(model_urgency, 'model_urgency.pkl')
joblib.dump(model_category, 'model_category.pkl')
print("\n✅ Models saved. 'Hello' should now be LOW.")