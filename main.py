import streamlit as st 
import pandas as pd
from services.auth.login_wall import render_login_wall
from services.state.session_defaults import initial_session_defaults
from services.config.workout_config import EXERCISE_OPTIONS
import os 
import requests
from datetime import datetime, timezone, timedelta
from services.ui.style_loader import load_css, inject_local_font, inject_webrtc_styles
from services.persistence.exercise_repository import init_db
from streamlit_webrtc import webrtc_streamer, WebRtcMode
import time
from services.vision.exercise_video_processor import VideoProcessorClass
from services.tracking.metrics import sync_metrics_update
from services.persistence.exercise_repository import get_users_exercises, add_exercise
from google import genai
from services.coaching.llm import LLMCoach
from services.coaching.tts import TextToSpeech
from services.coaching.voice_pipeline import VoicePipeline, autoplay_audio
from dotenv import load_dotenv

load_dotenv()

def main():
    st.set_page_config(
        page_title='AI Real-Time GYM Coach', 
        page_icon="🏋️‍♂️",
        initial_sidebar_state='expanded',
        layout='centered'
    )

    load_css(os.path.join(os.getcwd(), "static", "style.css"))
    inject_local_font(os.path.join(os.getcwd(), "static", "AdobeClean.otf"), "AdobeClean")

    init_db()

    if not render_login_wall():
        return

    initial_session_defaults()

    if "voice_pipeline" not in st.session_state:
        try:
            api_key = os.environ.get("GEMINI_API_KEY", "")

            if not api_key and hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
                api_key = st.secrets["GEMINI_API_KEY"]
            
            genai_client = genai.Client(api_key=api_key)
            llm_coach = LLMCoach(genai_client)
            tts = TextToSpeech()
            st.session_state.voice_pipeline = VoicePipeline(llm_coach, tts)
        except Exception as e:
            st.session_state.voice_pipeline = None
            st.error(f"Voice pipeline failed to start: {e}")
    
    workout_started = st.session_state.get('workout_started', False)

    with st.sidebar:
        st.title("AI Coach")

        if st.session_state.username:
            st.caption(f"Login as {st.session_state.username}")
    
        st.divider()

        st.subheader("Workout Plan")

        if not workout_started:
            plan_exercise = st.selectbox("Exercise", options=EXERCISE_OPTIONS, key="plan_exercise")

            plan_sets = st.number_input("Sets", min_value=1, max_value=50, key="plan_sets", step=1)

            plan_reps = st.number_input("Reps per Set", min_value=1, max_value=50, key="plan_reps", step=1)

            st.markdown("")

            start_session_button = st.button("Start Session", width='stretch', key="start_session_button")
            if start_session_button:
                st.session_state.reset_video_processor = True
                st.session_state.exercise_type = plan_exercise
                st.session_state.target_sets = int(plan_sets)
                st.session_state.reps_per_set = int(plan_reps)

                # Reset all workout-specific state from any previous session.
                st.session_state.update(
                    {
                        "reps": 0,
                        "sets_completed": 0,
                        "current_set_reps": 0,
                        "workout_complete": False,

                        "last_saved_sets_completed": 0,
                        "last_notified_sets_completed": 0,
                        "last_notified_workout_complete": False,
                        "set_cycle_started_at": time.time(),

                        "knee_angle": 0,
                        "back_angle": 0,
                        "elbow_angle": 0,
                        "front_knee_angle": 0,
                        "torso_angle": 0,

                        "depth_status": "N/A",
                        "body_alignment": "N/A",
                        "hip_status": "N/A",
                        "shoulder_status": "N/A",
                        "swing_status": "N/A",
                        "extension_status": "N/A",
                        "back_arch_status": "N/A",
                        "balance_status": "N/A",

                        "audio_to_play": None,
                        "coach_feedback": None,
                        "workout_started": True,
                    }
                )

                if st.session_state.voice_pipeline:
                    result = st.session_state.voice_pipeline.process_event(
                        event="workout_started",
                        exercise=plan_exercise,
                        metrics={},
                    )

                    if result:
                        (
                            st.session_state.audio_to_play,
                            st.session_state.coach_feedback,
                        ) = result

                st.rerun()
                
        
        else:
            exercise = st.session_state.get("exercise_type")
            sets = st.session_state.get('target_sets')
            reps = st.session_state.get('reps_per_set')

            st.info(f"**{exercise}** -- {sets} sets / {reps} reps")
            end_session_button = st.button("End Workout", width='stretch', key="end_session_button")

            if end_session_button:
                total_reps = st.session_state.get("reps", 0)
                reps_per_set = st.session_state.get("reps_per_set", 0)
                saved_sets = st.session_state.get("last_saved_sets_completed", 0)

                saved_reps = saved_sets * reps_per_set
                partial_reps = max(0, total_reps - saved_reps)

                if partial_reps > 0 and not st.session_state.get("workout_complete", False):
                    now_ts = time.time()
                    started_at = st.session_state.get("set_cycle_started_at", now_ts)
                    partial_time = now_ts - started_at

                    add_exercise(
                        st.session_state.get("user_id", 0),
                        st.session_state.get("exercise_type", ""),
                        partial_reps,
                        0,
                        partial_time,
                    )

                st.session_state["workout_started"] = False
                st.rerun()

        if workout_started:
            st.divider() 
            exercise = st.session_state.get("exercise_type")
            total_reps = st.session_state.get("reps")
            current_set_reps = st.session_state.get("current_set_reps")
            reps_per_set = st.session_state.get("reps_per_set")
            sets_completed = st.session_state.get("sets_completed")
            target_sets = st.session_state.get("target_sets")

            st.subheader("Progress")

            st.metric("Total Reps", f"{total_reps}")
            st.metric("Current Set Reps", f"{current_set_reps} / {reps_per_set}")
            st.metric("Sets Completed", f"{sets_completed} / {target_sets}")

            st.divider()

            if exercise == "Squats":
                st.subheader("Squat Metrics")
                st.metric("Knee Angle", f"{st.session_state.knee_angle}°")
                st.metric("Back Angle", f"{st.session_state.back_angle}°")
                st.metric("Depth Status", st.session_state.depth_status)

            elif exercise == "Push-ups":
                st.subheader("Push-up Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Body Alignment", st.session_state.body_alignment)
                st.metric("Hip Position", st.session_state.hip_status)

            elif exercise == "Bicep Curls":
                st.subheader("Curl Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Shoulder Stability", st.session_state.shoulder_status)
                st.metric("Swing Detection", st.session_state.swing_status)

            elif exercise == "Shoulder Press":
                st.subheader("Shoulder Press Metrics")
                st.metric("Elbow Angle", f"{st.session_state.elbow_angle}°")
                st.metric("Arm Extension", st.session_state.extension_status)
                st.metric("Back Arch", st.session_state.back_arch_status)

            elif exercise == "Lunges":
                st.subheader("Lunge Metrics")
                st.metric("Front Knee Angle", f"{st.session_state.front_knee_angle}°")
                st.metric("Torso Angle", f"{st.session_state.torso_angle}°")
                st.metric("Balance Status", st.session_state.balance_status)

    st.title("AI Real-Time Gym Trainer")       
    st.markdown("#### Real-time pose detection with proactive AI Voice Coaching")

    if st.session_state.get("audio_to_play"):
        autoplay_audio(st.session_state.audio_to_play)

    if st.session_state.get("coach_feedback"):
        st.markdown("")
        st.success(f"🤖 **Coach:** {st.session_state.coach_feedback}")
    
    if not workout_started:
        st.markdown(
            """
            <div style="
                border: 10px dashed #444;
                border-radius: 0px;
                padding: 48px 32px;
                text-align: center;
                color: #888;
                margin-top: 32px;
                margin-bottom: 32px;
            ">
                <h2 style="color:#ccc; margin-bottom:8px;">👈 Set your workout plan</h2>
                <p style="font-size:1.05rem;">
                    Choose your exercise, sets and reps in the sidebar,<br>
                    then click <strong>Start Workout</strong> to activate the camera and AI coach.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        ice_servers = get_turn_ice_servers()
        context = webrtc_streamer(
            key="exercise-analysis",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessorClass,
            rtc_configuration={
                "iceServers": ice_servers
            },
            media_stream_constraints={
                "video": True,
                "audio": False
            },
            async_processing=True
        )

        if st.session_state.get("reset_video_processor"):
            processor = getattr(context, "video_processor", None)

            if processor:
                processor.reset_workout(st.session_state.exercise_type)
                st.session_state.reset_video_processor = False

        sync_metrics_update(context)

        if context.state.playing:
            time.sleep(0.5)
            st.rerun()

        inject_webrtc_styles()

    st.divider()

    st.markdown("#### Workout History")

    user_id = st.session_state.get('user_id', 0)

    if isinstance(user_id, int):
        history_rows = get_users_exercises(user_id)

        arr = [
            {
                "Exercise": row['exercise_name'],
                "Reps": row['reps'],
                "Sets": row['sets'],
                "Time (sec)": row['time'],
                "Date": row['created_at'],
            }
            for row in history_rows
        ]

        df = pd.DataFrame(arr)

        if not df.empty:
            local_tz = datetime.now().astimezone().tzinfo
            df["Date"] = (
                pd.to_datetime(df["Date"], utc=True)
                .dt.tz_convert(local_tz)
                .dt.date
            )
            agg_df = df.groupby(["Exercise", "Date"]).agg({
                "Reps":"sum",
                "Sets":"sum",
                "Time (sec)":"sum"
            }).reset_index()
            agg_df.index+=1
            st.table(agg_df, border="horizontal")
        else:
            st.info("No workout history found.")


def get_turn_ice_servers():

    # Check whether valid credentials already exist
    expires_at = st.session_state.get("turn_expires_at")

    if (
        "turn_ice_servers" in st.session_state
        and expires_at is not None
        and datetime.now(timezone.utc) < expires_at - timedelta(seconds=60)
    ):
        return st.session_state["turn_ice_servers"]

    # Get API token securely from Streamlit Secrets
    api_token = st.secrets["TURNIX_API_TOKEN"]

    # Request temporary ICE credentials from Turnix
    response = requests.post(
        "https://turnix.io/api/v1/credentials/ice",
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        json={
            "ttl": 3600
        },
        timeout=10
    )

    response.raise_for_status()

    data = response.json()

    # Store the ICE servers in session state
    st.session_state["turn_ice_servers"] = data["iceServers"]

    # Store credential expiry time
    st.session_state["turn_expires_at"] = datetime.fromisoformat(
        data["expiresAt"].replace("Z", "+00:00")
    )

    return data["iceServers"]
if __name__ == "__main__":
    main()