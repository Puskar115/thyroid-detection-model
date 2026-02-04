from flask import Flask, render_template, request, jsonify
from datetime import datetime
from geopy.distance import geodesic
from werkzeug.utils import secure_filename
import joblib
import os
import requests

# --- MODULE IMPORTS ---
import scraper
import cv_utils

app = Flask(__name__)

# --- CONFIGURATION ---
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
RESCUER_BASE = (23.4123, 85.4399)
reports_db = []

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- LOAD AI MODELS ---
AI_ENABLED = False
if os.path.exists('model_urgency.pkl'):
    try:
        clf_urgency = joblib.load('model_urgency.pkl')
        clf_category = joblib.load('model_category.pkl')
        AI_ENABLED = True
    except:
        print("⚠️ AI Models not found. Using keyword fallback.")

# --- HELPER FUNCTIONS ---


def classify_intelligent(text):
    if AI_ENABLED:
        try:
            return clf_urgency.predict([text])[0], clf_category.predict([text])[0]
        except:
            pass

    # Fallback Logic
    text = text.lower()
    if "trapped" in text or "fire" in text or "bleed" in text or "die" in text:
        return "CRITICAL", "Search and Rescue"
    if "food" in text or "water" in text or "pain" in text:
        return "HIGH", "Medical/Supplies"
    return "MEDIUM", "General"


def get_location_from_ip(ip_address):
    try:
        if ip_address in ["127.0.0.1", "::1"]:
            return 23.4123, 85.4399
        response = requests.get(
            f'http://ip-api.com/json/{ip_address}', timeout=3)
        data = response.json()
        return (data['lat'], data['lon']) if data['status'] == 'success' else (0, 0)
    except:
        return 0, 0


def calculate_severity_score(urgency, message, report_count, has_media, cv_score=0):
    """
    BALANCED SCORING ENGINE v4.0
    Strictly follows User Hierarchy:
    - Critical: Life Threatening (Murder, Rape, Kill, Urgent Death)
    - High: High Harm (Serious Injury, Disaster)
    - Medium: Animal Harm, Property Damage
    - Low: Random/Noise
    """
    msg = message.lower()
    score = 10  # Default Low Baseline

    # 1. TIER 1: CRITICAL (90-100) - Life Threatening / Extreme Violence
    if any(x in msg for x in ["murder", "rape", "kill", "dying", "death", "dead", "fatal", "suicide", "terrorist", "shooter", "gun", "knife", "stab", "kidnap", "hostage", "crushed", "buried alive", "heart attack", "stroke", "unconscious", "not breathing", "massive fire", "explosion", "blast"]):
        score = 95

    # 2. TIER 2: HIGH (70-89) - High Harm / Serious Danger
    elif any(x in msg for x in ["broken", "fracture", "bleeding", "blood", "severe pain", "head injury", "burn", "fire", "flames", "trapped", "flood", "drowning", "water rising", "building collapse", "roof fall", "gas leak", "chemical", "poison", "snake bite", "electric shock", "urgent", "emergency"]):
        score = 75
        if "urgent" in msg or "emergency" in msg:
            score += 10  # Push to high 80s if explicit urgency

    # 3. TIER 3: MEDIUM (40-69) - Animals, Property, Minor Injury
    elif any(x in msg for x in ["dog", "cat", "cow", "animal", "pet", "bird", "leg hurt", "hand hurt", "cut", "bruise", "limping", "stuck", "lost", "car", "bike", "accident", "damage", "wall crack", "tree fallen", "road block", "no power", "no water", "food"]):
        score = 50
        if "animal" in msg or "dog" in msg or "cat" in msg:
            score = 55  # Slightly higher within medium

    # 4. TIER 4: LOW (0-39) - Noise, Greetings, Testing
    else:
        score = 10  # Default for random text
        if any(x in msg for x in ["hello", "hi", "test", "check", "safe", "ok", "fine", "weather", "nice", "yo"]):
            score = 5  # Force very low

    # 5. Multipliers (Only boost if it's already a real issue, not noise)
    if score > 20:
        if has_media:
            score += 5
        if report_count > 1:
            score += (report_count * 3)

        # CV Override: Only if High Confidence Fire/Chaos
        if cv_score > 70:
            score = max(score, cv_score)

    return max(0, min(100, int(score)))


def find_cluster(lat, lon, category):
    for index, report in enumerate(reports_db):
        if report.get('status') == 'Resolved':
            continue
        if abs(report['lat'] - lat) < 0.0001 and abs(report['lon'] - lon) < 0.0001:
            if report['category'] == category:
                return index
    return None


def assign_team(category, message):
    msg = message.lower()
    if "fire" in msg or "burn" in msg:
        return "🚒 FIRE BRIGADE"
    if "boat" in msg or "drown" in msg or "flood" in msg:
        return "🚤 FLOOD RESPONSE UNIT"
    if "gun" in msg or "fight" in msg or "thief" in msg or "murder" in msg:
        return "🚓 POLICE / SWAT"
    if "gas" in msg or "leak" in msg:
        return "☣️ HAZMAT TEAM"
    if category == "Medical/Supplies":
        return "🚑 AMBULANCE"
    elif category == "Search and Rescue":
        return "⛑️ NDRF"
    elif category == "Evacuation":
        return "🚁 EVACUATION SQUAD"
    return "🚓 GENERAL PATROL"


def get_first_aid_advice(category, message):
    msg = message.lower()
    if "bleed" in msg or "cut" in msg:
        return ("🩸 CONTROL BLEEDING", "1. Apply direct pressure.<br>2. Elevate injury.<br>3. Don't remove soaked cloth.")
    if "burn" in msg or "fire" in msg:
        return ("🔥 BURN TREATMENT", "1. Cool with running water (10 mins).<br>2. NO ICE.<br>3. Cover with clean cloth.")
    if "break" in msg or "fracture" in msg:
        return ("🦴 FRACTURE CARE", "1. Do not move limb.<br>2. Splint with stick.<br>3. Apply ice pack.")
    if "flood" in msg:
        return ("🌊 FLOOD SAFETY", "1. Get to roof (not attic).<br>2. Avoid moving water.<br>3. Stay visible.")
    if "trapped" in msg:
        return ("🏚️ TRAPPED", "1. Cover mouth.<br>2. Tap on pipes.<br>3. Don't shout (save oxygen).")
    return ("⚠️ STAY SAFE", "1. Conserve battery.<br>2. Stay visible.<br>3. Wait for help.")

# --- ROUTES ---


@app.route('/')
def index(): return render_template('index.html')


@app.route('/dashboard')
def dashboard(): return render_template('dashboard.html')


@app.route('/rescuer')
def rescuer_ui(): return render_template('rescuer.html')


@app.route('/api/scan_social', methods=['POST'])
def scan_social_media():
    try:
        new_data = scraper.run_scraper_pipeline()
        count = 0
        for item in new_data:
            item['id'] = len(reports_db) + 1
            item['status'] = 'Pending'
            item['report_count'] = 1
            item['messages'] = [item['message']]
            item['last_user'] = item['user']
            item['team'] = assign_team(item['category'], item['message'])

            cv_score = 0
            if item.get('media_url'):
                cv_score = cv_utils.analyze_image_from_url(item['media_url'])

            item['severity_score'] = calculate_severity_score(
                item['urgency'], item['message'], 1, item['media_url'] is not None, cv_score
            )
            reports_db.append(item)
            count += 1

        return jsonify({"status": "success", "message": f"Scanned {count} posts.", "data": new_data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/sos', methods=['POST'])
def receive_sos():
    try:
        message = request.form.get('message', '')
        lat = float(request.form.get('lat', 0))
        lon = float(request.form.get('lon', 0))

        media_url = None
        if 'media' in request.files:
            file = request.files['media']
            if file.filename != '':
                filename = secure_filename(
                    f"{datetime.now().timestamp()}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                media_url = f"/static/uploads/{filename}"

        client_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        loc_source = "GPS"
        if lat == 0 or lon == 0:
            lat, lon = get_location_from_ip(client_ip)
            loc_source = "IP_Est"

        urgency, category = classify_intelligent(message)
        team = assign_team(category, message)
        tip_title, tip_body = get_first_aid_advice(category, message)

        user_id = client_ip
        cluster_index = find_cluster(lat, lon, category)

        # --- MERGE LOGIC ---
        if cluster_index is not None:
            reports_db[cluster_index]['message'] = message
            reports_db[cluster_index]['timestamp'] = datetime.now().strftime(
                "%H:%M:%S")
            reports_db[cluster_index]['report_count'] += 1
            reports_db[cluster_index]['messages'].append(message)
            reports_db[cluster_index]['last_user'] = user_id

            if media_url:
                reports_db[cluster_index]['media_url'] = media_url

            # Recalculate with Balanced Logic
            new_score = calculate_severity_score(
                reports_db[cluster_index]['urgency'],
                message,
                reports_db[cluster_index]['report_count'],
                True,
                0
            )
            reports_db[cluster_index]['severity_score'] = new_score

            # Correct Labels based on New Score
            if new_score >= 90:
                reports_db[cluster_index]['urgency'] = "CRITICAL"
            elif new_score >= 70:
                reports_db[cluster_index]['urgency'] = "HIGH"
            elif new_score >= 40:
                reports_db[cluster_index]['urgency'] = "MEDIUM"
            else:
                reports_db[cluster_index]['urgency'] = "LOW"

            return jsonify({
                "status": "merged", "message": f"Alert Updated. {team} notified.",
                "eta": 10, "team": team, "tip_title": tip_title, "tip_body": tip_body,
                "id": reports_db[cluster_index]['id']
            })

        # --- NEW REPORT LOGIC ---
        score = calculate_severity_score(
            urgency, message, 1, media_url is not None, 0)

        # Auto-correct urgency based on calculated score
        final_urgency = urgency
        if score >= 90:
            final_urgency = "CRITICAL"
        elif score >= 70:
            final_urgency = "HIGH"
        elif score >= 40:
            final_urgency = "MEDIUM"
        else:
            final_urgency = "LOW"

        try:
            dist = geodesic(RESCUER_BASE, (lat, lon)).km
            eta = int((dist / 40) * 60 + 10)
        except:
            eta = 999

        new_id = len(reports_db) + 1
        record = {
            "id": new_id, "message": message, "messages": [message],
            "lat": lat, "lon": lon, "urgency": final_urgency, "category": category,
            "severity_score": score, "report_count": 1, "last_user": user_id,
            "media_url": media_url, "timestamp": datetime.now().strftime("%H:%M:%S"),
            "status": "Pending", "source": loc_source, "team": team
        }
        reports_db.append(record)

        return jsonify({
            "status": "success", "message": "Signal Received.", "eta": eta,
            "team": team, "tip_title": tip_title, "tip_body": tip_body,
            "id": new_id
        })

    except Exception as e:
        print(f"SOS Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/reports', methods=['GET'])
def get_reports():
    return jsonify(sorted(reports_db, key=lambda x: x.get('severity_score', 0), reverse=True))


@app.route('/api/update_status', methods=['POST'])
def update_status():
    try:
        data = request.json
        for r in reports_db:
            if r['id'] == int(data.get('id')):
                r['status'] = data.get('status')
                return jsonify({"status": "success"})
        return jsonify({"error": "ID not found"}), 404
    except:
        return jsonify({"error": "Failed"}), 500


@app.route('/api/check_status/<int:report_id>', methods=['GET'])
def check_status(report_id):
    for r in reports_db:
        if r['id'] == report_id:
            return jsonify({"status": r['status'], "team": r.get('team')})
    return jsonify({"status": "Unknown"}), 404


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
