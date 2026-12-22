"""
app.py
CAP - Smart Hostel Attendance Management System
Flask backend: camera-frame intake, recognition pipeline, recognition-state
API (polled by the ESP32), and the web dashboard.
"""
import os
from datetime import datetime, timedelta

from flask import Flask, jsonify, request, render_template

from models import db, Student, AttendanceRecord
import recognition as rec

BASE_DIR = os.path.dirname(__file__)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
    BASE_DIR, "cap.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

# In-memory recognition state, polled by the ESP32 over Wi-Fi.
# status: "idle" | "recognized" | "unknown"
recognition_state = {
    "status": "idle",
    "student": None,
    "confidence": None,
    "updated_at": datetime.utcnow().isoformat(),
}

# Minimum seconds between two recorded attendance events for the same
# student, to avoid logging many rows while a person lingers in frame.
DEDUPE_WINDOW_SECONDS = 30


def _set_state(status, student=None, confidence=None):
    recognition_state["status"] = status
    recognition_state["student"] = student.name if student else None
    recognition_state["confidence"] = confidence
    recognition_state["updated_at"] = datetime.utcnow().isoformat()


def _recently_recorded(student_id: int) -> bool:
    cutoff = datetime.utcnow() - timedelta(seconds=DEDUPE_WINDOW_SECONDS)
    existing = (
        AttendanceRecord.query.filter_by(student_id=student_id)
        .filter(AttendanceRecord.timestamp >= cutoff)
        .first()
    )
    return existing is not None


@app.route("/api/frame", methods=["POST"])
def process_frame():
    """Receive a camera frame, run detection + recognition, update state."""
    if "frame" not in request.files:
        return jsonify({"error": "no 'frame' file in request"}), 400

    image = rec.decode_image(request.files["frame"])
    if image is None:
        return jsonify({"error": "could not decode image"}), 400

    face_row = rec.detect_face(image)
    if face_row is None:
        _set_state("idle")
        return jsonify(recognition_state)

    students = Student.query.all()
    student, score = rec.recognize_face(image, face_row, students)

    if student is None:
        _set_state("unknown", confidence=score)
        return jsonify(recognition_state)

    if not _recently_recorded(student.id):
        record = AttendanceRecord(
            student_id=student.id, status="recognized", confidence=score
        )
        db.session.add(record)
        db.session.commit()

    _set_state("recognized", student=student, confidence=score)
    return jsonify(recognition_state)


@app.route("/api/state", methods=["GET"])
def get_state():
    """Polled periodically by the ESP32 over Wi-Fi."""
    return jsonify(recognition_state)


@app.route("/api/students", methods=["GET"])
def list_students():
    return jsonify([s.to_dict() for s in Student.query.all()])


@app.route("/api/students/register", methods=["POST"])
def register_student():
    """
    Register a new student: multipart form with fields
      name, roll_number, room_number (optional), and a 'photo' file.
    """
    name = request.form.get("name")
    roll_number = request.form.get("roll_number")
    room_number = request.form.get("room_number", "")

    if not name or not roll_number:
        return jsonify({"error": "name and roll_number are required"}), 400
    if "photo" not in request.files:
        return jsonify({"error": "no 'photo' file in request"}), 400

    image = rec.decode_image(request.files["photo"])
    if image is None:
        return jsonify({"error": "could not decode image"}), 400

    face_row = rec.detect_face(image)
    if face_row is None:
        return jsonify({"error": "no face detected in registration photo"}), 422

    embedding = rec.extract_embedding(image, face_row)

    student = Student(
        name=name,
        roll_number=roll_number,
        room_number=room_number,
        face_embedding=rec.embedding_to_bytes(embedding),
    )
    db.session.add(student)
    db.session.commit()
    return jsonify(student.to_dict()), 201


@app.route("/api/attendance", methods=["GET"])
def attendance_api():
    limit = int(request.args.get("limit", 50))
    return jsonify([r.to_dict() for r in AttendanceRecord.recent(limit)])


@app.route("/dashboard")
@app.route("/")
def dashboard():
    records = AttendanceRecord.recent(50)
    total_students = Student.query.count()
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    todays_count = AttendanceRecord.query.filter(
        AttendanceRecord.timestamp >= today_start
    ).count()
    return render_template(
        "dashboard.html",
        attendance_records=records,
        total_students=total_students,
        todays_count=todays_count,
        current_status=recognition_state["status"],
    )


def init_db():
    with app.app_context():
        db.create_all()


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
