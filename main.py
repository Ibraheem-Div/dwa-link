import os 
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, add_request, add_reply, get_all_requests_with_replies, create_user, get_user, get_dashboard_stats, delete_user
from werkzeug.utils import secure_filename

#انشاء تطبيق فلاسك و فولدر الصور 
app = Flask(__name__)
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.secret_key = "dwalink_secret_key_for_demo"

# حسابات تجريبية 
def seed_demo_users():
    create_user("admin", generate_password_hash("admin123"), "admin", "مدير النظام")
    create_user("ibrahim", generate_password_hash("1234"), "patient", "إبراهيم")
    create_user("pharmacy_x", generate_password_hash("1234"), "pharmacy", "صيدلية X")

#الكود لفتح الصفحه الرئيسيه 

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_user(username)

        if user and check_password_hash(user["password_hash"], password):
            session["user"] = user["display_name"]
            session["role"] = user["role"]
            if user["role"] == "patient":
                return redirect(url_for("patient"))
            elif user["role"] == "pharmacy":
                return redirect(url_for("pharmacy"))
            return redirect(url_for("admin"))
        else:
            error = "اسم المستخدم أو كلمة المرور غير صحيحة"

    return render_template("index.html", error=error)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        display_name = request.form.get("display_name", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "patient")

        if not username or not display_name or not password:
            error = "من فضلك املأ جميع الحقول"
        elif role not in ("patient", "pharmacy"):
            error = "نوع الحساب غير صحيح"
        else:
            ok = create_user(username, generate_password_hash(password), role, display_name)
            if ok:
                session["user"] = display_name
                session["role"] = role
                return redirect(url_for("patient" if role == "patient" else "pharmacy"))
            else:
                error = "اسم المستخدم مستخدم بالفعل، اختر اسماً آخر"

    return render_template("register.html", error=error)



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


#مسار admin
@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    stats = get_dashboard_stats()
    return render_template("admin.html", stats=stats)

@app.route("/admin/delete_user/<int:user_id>", methods=["POST"])
def admin_delete_user(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("index"))
    delete_user(user_id)
    return redirect(url_for("admin"))

#مسار المريض 
@app.route("/patient", methods=["GET", "POST"])
def patient():
    if session.get("role") != "patient":
       return redirect(url_for("index"))
    
    if request.method == "POST":
        patient_name = request.form.get("patient_name", "مريض")
        area = request.form.get("area", "أبو صوير")
        medicine = request.form.get("medicine", "")
        notes = request.form.get("notes", "")

        file = request.files.get("image")
        image_filename = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(UPLOAD_FOLDER, filename))
            image_filename = filename

        if medicine or image_filename:
            add_request(patient_name, area, medicine, notes, image_filename)

        return redirect(url_for("patient"))

    data = get_all_requests_with_replies()
    
    return render_template("patient.html", data=data)
    


#مسار اصيدلي 
@app.route("/pharmacy", methods=["GET", "POST"])
def pharmacy():
    if session.get("role") != "pharmacy":
        return redirect(url_for("index"))
    
    if request.method == "POST":
        request_id = request.form.get("request_id")
        pharmacy_name = request.form.get("pharmacy_name", "صيدلية النور")
        status = request.form.get("status", "موجود")
        price = request.form.get("price", "")
        address = request.form.get("address", "")

        if request_id:
            add_reply(request_id, pharmacy_name, status, price, address)

        return redirect(url_for("pharmacy"))

    data = get_all_requests_with_replies()
  
    return render_template("pharmacy.html", data=data)


#رابط الاي بي اي 
@app.route("/api/data")
def api_data():
    raw_data = get_all_requests_with_replies()
    result = []
    for item in raw_data:
        req = dict(item["req"])
        reps = [dict(r) for r in item["replies"]]
        result.append({"req": req, "replies": reps})
    return jsonify(result)


#تشغيل السيرفر 

if __name__ == "__main__":
    init_db()
    seed_demo_users()
    app.run(debug=True)