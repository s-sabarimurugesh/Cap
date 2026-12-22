# CAP – Smart Hostel Attendance Management System

Prototype built by Team **The Outlaws** (Kavien V R, Bharathkumar D, Praveen K,
Kavin M, Sabari Murugesh S) at KPR Institute of Engineering and Technology —
**Second Prize, 24-Hour Hardware Hackathon**, theme *Smart Campus and Buildings*.

CAP pairs a face-recognition web backend with an ESP32-based hardware
indicator: a camera checks whether an approaching person is a registered
student, logs the attendance event, and an ESP32 lights a green LED + beep
(recognized) or a red LED (unknown).

## Architecture

```
Camera → Flask backend → OpenCV (YuNet detect + SFace recognize)
                 │                         │
                 ▼                         ▼
        SQLite (SQLAlchemy)       Recognition-state API
                 │                         │
                 ▼                         ▼
          Web dashboard              ESP32-WROOM-32 → Green/Red LED + buzzer
```

## Repo layout

```
cap/
├── app.py                     # Flask app: routes + recognition-state API
├── models.py                  # SQLAlchemy models (Student, AttendanceRecord)
├── recognition.py             # YuNet detection + SFace recognition wrapper
├── register_student.py        # CLI tool to enroll a student from a photo
├── requirements.txt
├── models/                    # put the .onnx model files here (not committed)
├── templates/
│   └── dashboard.html
├── static/
│   ├── style.css
│   └── dashboard.js
└── esp32_firmware/
    └── esp32_indicator.ino    # Arduino sketch for the ESP32 indicator
```

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Download the OpenCV Zoo models** into `models/`:
   - [face_detection_yunet_2023mar.onnx](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)
   - [face_recognition_sface_2021dec.onnx](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface)

3. **Run the backend**
   ```bash
   python app.py
   ```
   This creates `cap.db` (SQLite) on first run and serves the dashboard at
   `http://localhost:5000/dashboard`.

4. **Register a student** (needs a clear, front-facing photo):
   ```bash
   python register_student.py --name "Sabari Murugesh S" --roll 26IT132 \
       --room "B-204" --photo ./sample_faces/sabari.jpg
   ```
   or POST to `/api/students/register` with `name`, `roll_number`,
   `room_number`, and a `photo` file.

5. **Feed camera frames** to `/api/frame` (multipart POST, field name
   `frame`) from any client — a webcam capture loop, a script using
   `cv2.VideoCapture`, etc. Each call updates the recognition state and
   logs an attendance row when a registered student is matched.

6. **Flash the ESP32**: open `esp32_firmware/esp32_indicator.ino` in the
   Arduino IDE, install the `ArduinoJson` library, set `WIFI_SSID`,
   `WIFI_PASSWORD`, and `STATE_URL` (your backend's LAN IP), then upload.
   Wire GPIO25/26/27 to the green LED, red LED, and buzzer as described
   in the firmware comments.

## API summary

| Endpoint                        | Method | Purpose                                   |
|----------------------------------|--------|--------------------------------------------|
| `/api/frame`                    | POST   | Submit a camera frame for detection/recognition |
| `/api/state`                    | GET    | Current recognition state (polled by ESP32) |
| `/api/students`                 | GET    | List registered students                   |
| `/api/students/register`        | POST   | Register a new student + face embedding    |
| `/api/attendance`               | GET    | Recent attendance records                  |
| `/dashboard`                    | GET    | Web dashboard                              |

## Known limitations (hackathon prototype)

- No anti-spoofing / liveness detection.
- No auth on the dashboard or APIs — add before any real deployment.
- Tested on a single camera and a small registered-student set.
- SQLite has no encryption/access control; embeddings and attendance
  records are sensitive data and would need proper protection for
  institutional use (see the report's Appendix H).

## Future scope

Mobile push notifications, cloud sync across hostel blocks, anti-spoofing,
multi-camera support, attendance analytics, offline buffering with sync,
and a dedicated mobile app.

## License

For academic/hackathon use. Add a license of your choice before publishing
publicly if you want to set reuse terms.
