"""
register_student.py
Command-line helper to register a student directly against the database,
without going through the /api/students/register HTTP endpoint.

Usage:
    python register_student.py --name "Sabari Murugesh S" --roll 26IT132 \
        --room "B-204" --photo ./sample_faces/sabari.jpg
"""
import argparse

from app import app, init_db
from models import db, Student
import recognition as rec


def main():
    parser = argparse.ArgumentParser(description="Register a student face in CAP.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--roll", required=True, dest="roll_number")
    parser.add_argument("--room", default="", dest="room_number")
    parser.add_argument("--photo", required=True, help="Path to a clear frontal photo")
    args = parser.parse_args()

    init_db()

    with open(args.photo, "rb") as f:
        image_bytes = f.read()
    image = rec.decode_image(image_bytes)
    if image is None:
        raise SystemExit(f"Could not read image: {args.photo}")

    face_row = rec.detect_face(image)
    if face_row is None:
        raise SystemExit("No face detected in the supplied photo.")

    embedding = rec.extract_embedding(image, face_row)

    with app.app_context():
        existing = Student.query.filter_by(roll_number=args.roll_number).first()
        if existing:
            raise SystemExit(f"Roll number {args.roll_number} is already registered.")

        student = Student(
            name=args.name,
            roll_number=args.roll_number,
            room_number=args.room_number,
            face_embedding=rec.embedding_to_bytes(embedding),
        )
        db.session.add(student)
        db.session.commit()
        print(f"Registered {student.name} ({student.roll_number}) with id={student.id}")


if __name__ == "__main__":
    main()
