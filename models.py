"""
models.py
SQLAlchemy models for CAP - Smart Hostel Attendance Management System.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Student(db.Model):
    __tablename__ = "student"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(40), unique=True, nullable=False)
    room_number = db.Column(db.String(20))
    # SFace feature embedding stored as raw bytes (numpy float32 array)
    face_embedding = db.Column(db.LargeBinary, nullable=False)
    registered_on = db.Column(db.DateTime, default=datetime.utcnow)

    attendance_records = db.relationship(
        "AttendanceRecord", backref="student", lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "roll_number": self.roll_number,
            "room_number": self.room_number,
            "registered_on": self.registered_on.isoformat(),
        }


class AttendanceRecord(db.Model):
    __tablename__ = "attendance_record"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="recognized")
    confidence = db.Column(db.Float, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "student": self.student.name,
            "roll_number": self.student.roll_number,
            "timestamp": self.timestamp.isoformat(),
            "status": self.status,
            "confidence": self.confidence,
        }

    @staticmethod
    def recent(limit=50):
        return (
            AttendanceRecord.query.order_by(AttendanceRecord.timestamp.desc())
            .limit(limit)
            .all()
        )
