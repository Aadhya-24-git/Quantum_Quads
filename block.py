from flask import Flask, render_template_string, request, redirect, url_for, session
import hashlib, time, random

app = Flask(__name__)
app.secret_key = "ayurveda_ehr_secret"

# ---------------- Blockchain ----------------
blockchain = []

def create_block(patient_id, doctor_id, action, details):
    prev_hash = blockchain[-1]["hash"] if blockchain else "0"
    block = {
        "index": len(blockchain) + 1,
        "timestamp": time.ctime(),
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "action": action,
        "details": details,
        "prev_hash": prev_hash
    }
    block_string = f"{block['index']}{block['timestamp']}{block['patient_id']}{block['doctor_id']}{block['action']}{block['details']}{prev_hash}"
    block["hash"] = hashlib.sha256(block_string.encode()).hexdigest()
    blockchain.append(block)
    return block

# ---------------- Dummy Data ----------------
patients = {}  # patient_id -> {phone, email, appointments}
doctors = {"DOC123": {"name": "Dr. Sharma", "appointments": []}}
management = {"HOSP001": {"name": "Hospital Admin"}}

# ---------------- Templates (inline) ----------------
home_html = """
<!DOCTYPE html>
<html>
<head>
<title>Ayurvedic EHR Portal</title>
<style>
body {font-family: Arial; background: linear-gradient(to bottom, #d8f3dc, #fefae0); color: #1b4332; text-align:center;}
h1 {font-size: 3em; margin-bottom:20px;}
a.button {display:inline-block; margin:10px; padding:20px 30px; font-size:1.5em; border-radius:15px; text-decoration:none; color:white;}
a.patient {background:#40916c;} a.doctor {background:#2d6a4f;} a.management {background:#52b788;}
</style>
</head>
<body>
<h1>🪔 Ayurvedic EHR Portal</h1>
<a href="/login/patient" class="button patient">👤 Patient</a>
<a href="/login/doctor" class="button doctor">👨‍⚕️ Doctor</a>
<a href="/login/management" class="button management">🏥 Hospital</a>
</body>
</html>
"""

login_html = """
<!DOCTYPE html>
<html>
<head>
<title>{{role.title()}} Login</title>
<style>
body {font-family: Arial; background:#f0efeb; color:#1b4332; text-align:center; padding-top:50px;}
input {padding:10px; margin:5px; border-radius:8px; border:1px solid #ccc;}
button {padding:10px 20px; border:none; border-radius:10px; background:#40916c; color:white; font-size:1em;}
p {font-weight:bold;}
</style>
</head>
<body>
<h2>{{role.title()}} Login/Register</h2>
{% if message %}<p style="color:green">{{message}}</p>{% endif %}
{% if error %}<p style="color:red">{{error}}</p>{% endif %}
<form method="POST">
    {% if register %}
        Phone: <input type="text" name="phone" required><br>
        Email: <input type="email" name="email" required><br>
        <button type="submit">Register</button>
    {% else %}
        {{role.title()}} ID: <input type="text" name="userid" required><br>
        <button type="submit">Login</button>
    {% endif %}
</form>
{% if role=="patient" %}
<a href="/login/patient?register=1">Register as new patient</a><br>
{% endif %}
<a href="/">Back</a>
</body>
</html>
"""

patient_dashboard_html = """
<!DOCTYPE html>
<html>
<head>
<title>Patient Dashboard</title>
<style>
body {font-family: Arial; background: linear-gradient(to bottom, #d8f3dc, #fefae0); color:#1b4332; text-align:center;}
h2 {font-size:2em;} input, select {padding:10px; margin:5px; border-radius:8px; border:1px solid #ccc;}
button {padding:10px 20px; border:none; border-radius:10px; background:#40916c; color:white; font-size:1em;}
.card {background:white; margin:10px auto; padding:15px; border-radius:15px; max-width:500px; box-shadow:0 4px 8px rgba(0,0,0,0.2);}
</style>
</head>
<body>
<h2>👤 Patient Dashboard</h2>
<p>ID: {{pid}}</p>
<h3>Book Appointment</h3>
<form method="POST">
History: <input type="text" name="history" required><br>
Symptoms: <input type="text" name="symptoms" required><br>
Date: <input type="date" name="date" required><br>
<button type="submit">Book Appointment</button>
</form>

<h3>Feedback</h3>
<form action="/feedback" method="POST">
Feedback: <input type="text" name="feedback" required>
<button type="submit">Send Feedback</button>
</form>

<h3>My Records</h3>
{% for block in records %}
<div class="card">
<b>Action:</b> {{block.action}}<br>
<b>Details:</b> {{block.details}}<br>
<b>Doctor:</b> {{block.doctor_id}}<br>
<b>Time:</b> {{block.timestamp}}<br>
<b>Hash:</b> {{block.hash}}<br>
</div>
{% endfor %}
<a href="/logout">Logout</a>
</body>
</html>
"""

doctor_dashboard_html = """
<!DOCTYPE html>
<html>
<head>
<title>Doctor Dashboard</title>
<style>
body {font-family: Arial; background:#f0efeb; color:#1b4332; text-align:center;}
h2 {font-size:2em;} input {padding:10px; margin:5px; border-radius:8px; border:1px solid #ccc;}
button {padding:10px 20px; border:none; border-radius:10px; background:#2d6a4f; color:white; font-size:1em;}
.card {background:white; margin:10px auto; padding:15px; border-radius:15px; max-width:500px; box-shadow:0 4px 8px rgba(0,0,0,0.2);}
</style>
</head>
<body>
<h2>👨‍⚕️ Doctor Dashboard</h2>
<p>Name: {{doctor.name}}</p>
<h3>Appointments</h3>
{% for idx, appt in enumerate(doctor.appointments) %}
<div class="card">
<b>Patient:</b> {{appt['patient_id']}}<br>
<b>History:</b> {{appt['history']}}<br>
<b>Symptoms:</b> {{appt['symptoms']}}<br>
<b>Date:</b> {{appt['date']}}<br>
<form method="POST">
<input type="hidden" name="index" value="{{idx}}">
Prescription: <input type="text" name="prescription" required>
<button type="submit">Submit</button>
</form>
</div>
{% endfor %}
<a href="/logout">Logout</a>
</body>
</html>
"""

management_dashboard_html = """
<!DOCTYPE html>
<html>
<head>
<title>Hospital Management</title>
<style>
body {font-family: Arial; background:#d8f3dc; color:#1b4332; text-align:center;}
h2 {font-size:2em;}
.card {background:white; margin:10px auto; padding:15px; border-radius:15px; max-width:600px; box-shadow:0 4px 8px rgba(0,0,0,0.2); text-align:left;}
</style>
</head>
<body>
<h2>🏥 Hospital Management Dashboard</h2>
<h3>All Blockchain Records</h3>
{% for block in blockchain %}
<div class="card">
<b>Index:</b> {{block.index}}<br>
<b>Action:</b> {{block.action}}<br>
<b>Patient:</b> {{block.patient_id}}<br>
<b>Doctor:</b> {{block.doctor_id}}<br>
<b>Details:</b> {{block.details}}<br>
<b>Timestamp:</b> {{block.timestamp}}<br>
<b>Hash:</b> {{block.hash}}<br>
<b>Previous Hash:</b> {{block.prev_hash}}<br>
</div>
{% endfor %}
<a href="/logout">Logout</a>
</body>
</html>
"""

# ---------------- Routes ----------------
@app.route("/")
def home():
    return render_template_string(home_html)

@app.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    error = None
    message = None
    register = False
    if role=="patient" and request.args.get("register"):
        register = True
    if request.method=="POST":
        if register:
            phone = request.form.get("phone")
            email = request.form.get("email")
            pid = "PAT" + str(random.randint(1000,9999))
            patients[pid] = {"phone":phone,"email":email,"appointments":[]}
            message = f"Registered! Your Patient ID: {pid}"
            return render_template_string(login_html, role=role, message=message, register=False)
        userid = request.form.get("userid")
        if role=="patient" and userid in patients:
            session["role"] = "patient"
            session["userid"] = userid
            return redirect(url_for("patient_dashboard"))
        elif role=="doctor" and userid in doctors:
            session["role"] = "doctor"
            session["userid"] = userid
            return redirect(url_for("doctor_dashboard"))
        elif role=="management" and userid in management:
            session["role"] = "management"
            session["userid"] = userid
            return redirect(url_for("management_dashboard"))
        else:
            error = "Invalid ID!"
    return render_template_string(login_html, role=role, error=error, message=message, register=register)

@app.route("/patient_dashboard", methods=["GET","POST"])
def patient_dashboard():
    if "role" not in session or session["role"]!="patient":
        return redirect(url_for("home"))
    pid = session["userid"]
    records = [b for b in blockchain if b["patient_id"]==pid]
    if request.method=="POST":
        history = request.form.get("history")
        symptoms = request.form.get("symptoms")
        date = request.form.get("date")
        appt_details = {"history":history,"symptoms":symptoms,"date":date,"patient_id":pid}
        create_block(pid, "DOC123", "Appointment", appt_details)
        doctors["DOC123"]["appointments"].append(appt_details)
        patients[pid]["appointments"].append(appt_details)
    return render_template_string(patient_dashboard_html, pid=pid, records=records)

@app.route("/feedback", methods=["POST"])
def feedback():
    if "role" in session and session["role"]=="patient":
        pid = session["userid"]
        fb = request.form.get("feedback")
        create_block(pid, "DOC123", "Feedback", {"feedback":fb})
    return redirect(url_for("patient_dashboard"))

@app.route("/doctor_dashboard", methods=["GET","POST"])
def doctor_dashboard():
    if "role" not in session or session["role"]!="doctor":
        return redirect(url_for("home"))
    did = session["userid"]
    doc = doctors[did]
    if request.method=="POST":
        idx = int(request.form.get("index"))
        prescription = request.form.get("prescription")
        if prescription:
            appt = doc["appointments"][idx]
            create_block(appt.get("patient_id"), did, "Prescription", {"prescription":prescription})
            appt["prescription"] = prescription
    return render_template_string(doctor_dashboard_html, doctor=doc)

@app.route("/management_dashboard")
def management_dashboard():
    if "role" not in session or session["role"]!="management":
        return redirect(url_for("home"))
    return render_template_string(management_dashboard_html, blockchain=blockchain)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# ---------------- Run App ----------------
if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
