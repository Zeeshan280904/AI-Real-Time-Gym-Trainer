# 🏋️ AI Real-Time Gym Trainer

> Turn a webcam into a real-time workout coach.

**AI Real-Time Gym Trainer** is a Streamlit application that uses computer vision to recognize exercise movement, count reps and sets, surface form metrics, maintain workout history, and deliver contextual AI coaching with generated voice feedback.

🔗 **Live demo:** [Add your deployed app URL here](https://your-deployment-url-here)

---

## Why this project?

Most workout trackers require manual logging. This project explores a more immediate interaction: a user selects a workout plan, enables their webcam, and receives live visual feedback while the application tracks progress automatically.

The app combines real-time pose landmarks, exercise-specific state machines, session-aware progress tracking, SQLite persistence, Gemini-powered coaching, and text-to-speech output in a single workflow.

## Highlights

- **5 supported exercises:** squats, push-ups, bicep curls, shoulder press, and lunges.
- **33 pose landmarks** analyzed through MediaPipe Pose Landmarker.
- **Live workout accounting:** automatic rep counts, current-set progress, completed sets, and workout completion detection.
- **Exercise-specific form signals:** depth, joint angles, body alignment, hip position, posture, balance, and swing detection.
- **Contextual AI coaching:** feedback for workout start, set completion, workout completion, missing pose, and form corrections.
- **Voice coaching:** Gemini response text converted to MP3 through gTTS.
- **Multi-user workout history:** per-user daily aggregation of reps, sets, and active workout time.
- **Real-time webcam processing:** powered by Streamlit WebRTC and OpenCV overlays.

## Supported exercise metrics

| Exercise | Live metrics and checks |
| --- | --- |
| Squats | Knee angle, back angle, depth status |
| Push-ups | Elbow angle, body alignment, hip position |
| Bicep Curls | Elbow angle, elbow stability, torso swing |
| Shoulder Press | Elbow angle, arm extension, back arch |
| Lunges | Front-knee angle, torso angle, balance |

## How it works

```text
Webcam
  ↓
Streamlit WebRTC video stream
  ↓
MediaPipe Pose Landmarker (33 landmarks)
  ↓
Exercise-specific detector + rep state machine
  ↓
Live metrics, set tracking, workout history
  ↓
Gemini coaching → gTTS voice feedback
```

Each detector uses movement stages and joint-angle thresholds to avoid counting a static pose as repeated reps. For example, a squat is counted only after a detected descent followed by a return to the standing threshold.

## Tech stack

| Area | Technology |
| --- | --- |
| Front end | Streamlit |
| Live video | streamlit-webrtc / WebRTC |
| Pose estimation | MediaPipe Pose Landmarker |
| Image processing | OpenCV + NumPy |
| AI coaching | Google Gemini API (`google-genai`) |
| Voice output | gTTS |
| Data storage | SQLite |
| Data presentation | Pandas |

## Project structure

```text
.
├── main.py                           # Streamlit entry point and dashboard
├── core/
│   └── base_exercise.py              # Shared angle and landmark utilities
├── detectors/                        # Exercise-specific rep/form logic
│   ├── squat.py
│   ├── pushup.py
│   ├── biceps_curl.py
│   ├── shoulder_press.py
│   └── lunges.py
├── services/
│   ├── auth/                         # Username-based session entry
│   ├── coaching/                     # Gemini and text-to-speech pipeline
│   ├── config/                       # Exercise options and coach prompt
│   ├── persistence/                  # SQLite repository
│   ├── state/                        # Streamlit session defaults
│   ├── tracking/                     # Reps, sets, progress, persistence
│   ├── ui/                           # CSS, fonts, WebRTC styling
│   └── vision/                       # MediaPipe video processor
├── ml_models/
│   └── pose_landmarker_full.task     # Pose Landmarker model asset
├── static/                           # Application styles and font
├── requirements.txt
└── data.db                           # Local runtime database (gitignored)
```

## Run locally

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd "Real Time AI Gym Trainer"
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Gemini API key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

> Keep `.env` private. It is intentionally excluded from Git.

### 5. Start the application

```bash
streamlit run main.py
```

Allow browser camera permission when prompted.

## Workflow

1. Enter a username.
2. Select an exercise, target sets, and reps per set.
3. Start the workout session.
4. Allow camera access and perform the selected movement.
5. Monitor form metrics and progress in real time.
6. Receive AI feedback at meaningful workout events.
7. Review aggregated workout history for the active user.

## Data and privacy

- The app stores usernames, exercise names, reps, sets, elapsed time, and timestamps in a local SQLite database.
- The app does **not** intentionally store camera video frames or recordings.
- `data.db` is suitable for local development. For a public multi-user deployment, use a managed database with proper authentication and access control.

## Deployment notes

Before deploying publicly:

- Configure `GEMINI_API_KEY` through your hosting platform's secret manager.
- Serve the app over **HTTPS**; browsers require a secure context for remote camera access.
- Include a TURN server in addition to STUN for reliable WebRTC connections across restrictive networks.
- Replace username-only access with real authentication before storing data for external users.
- Use a persistent managed database rather than local SQLite for multi-user production deployments.

## Future improvements

- User authentication and protected workout histories
- Cloud database and analytics dashboard
- Configurable rep thresholds and calibration flow
- More exercises and personalized workout plans
- Smoother landmark filtering and adaptive performance modes
- Wearable-device and heart-rate integrations
- Downloadable workout reports

## Disclaimer

This project is a computer-vision fitness prototype, not medical or professional training advice. Users should exercise within their ability and consult a qualified professional when needed.

---