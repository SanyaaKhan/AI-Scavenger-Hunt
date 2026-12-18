# AI Scavenger Hunt

A webcam scavenger-hunt game built for the AI Lab course (Sapienza University of Rome, 2026). The game gives you a riddle about an everyday object. You show that object to your webcam, and an object-detection model checks whether you found it.

I worked on this with my teammates Owes Mehboob, Mehnoor Syeda and Krishlaye Dang. I mainly worked on the NLP part: the riddle generation in `backend/nlp.py`. I used AI coding assistants while building the NLP part.

The project combines two areas of the course:

- **NLP:** a language model writes the riddle for the hidden object.
- **Computer vision:** a pre-trained YOLO model recognises the object in the webcam image.

## How it works

1. One to four players enter their names and pick an environment (home, kitchen, living room, classroom or office). The players take turns.
2. For each round the server picks an object from a catalogue of 21 everyday objects and generates a riddle about it.
3. The browser sends webcam frames to the server. The server runs YOLOv8n (Ultralytics, trained on the COCO dataset) on each frame.
4. If the detected label matches the riddle's object, the round is solved and the player scores a point. If the 45 seconds run out, the answer is revealed.
5. Each player gets 3 rounds. At the end the players are ranked by score, and by total time if the score is the same.

Details of the implementation:

- **Riddles** (`backend/nlp.py`): the riddle comes from Groq (`llama-3.1-8b-instant`) if `GROQ_API_KEY` is set, otherwise from OpenAI (`gpt-4o-mini`) if `OPENAI_API_KEY` is set, otherwise from a built-in list of riddles. A filter replaces the object's name and detector label with "mystery object", so a riddle cannot give the answer away.
- **Detection** (`backend/cv.py`): frames are resized to 320 px and detections below 25% confidence are dropped. The label "person" and any object outside the game's catalogue are ignored. The five most confident detections are kept.
- **Game rules** (`backend/game.py`): a round is solved when the target label is seen in `MATCH_FRAMES_REQUIRED` consecutive checks (default 1). Game state is kept in memory, with one server session per player.
- **Web page** (`static/`): plain HTML, CSS and JavaScript. It asks for the number of players and their names, takes a webcam frame every 260 ms, scales it to 320 px and sends it to the server, and shows the timer, the live detection and the final leaderboard.
- **API** (`backend/app.py`): FastAPI endpoints for health, environments, starting a game, the next round, detection, timeout and session state.

## Run it locally

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS/Linux: cp .env.example .env
uvicorn backend.app:app --reload
```

Open http://127.0.0.1:8000. The first start downloads the `yolov8n.pt` model weights. Without any API key the game still works, using the built-in riddles.

## Settings

All settings are environment variables (see `.env.example`): `GROQ_API_KEY`, `GROQ_MODEL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `YOLO_MODEL`, `DETECTION_CONFIDENCE`, `DETECTION_IMAGE_SIZE`, `MATCH_FRAMES_REQUIRED`, `DETECTION_MAX_RESULTS`, `NEXT_ROUND_DELAY_MS`. Never commit your `.env` file.

## Limits

- Sessions live in memory and are lost when the server restarts.
- The server allows requests from any origin (CORS is open). This is a course demo, not a production setup.
- Only the 21 objects in `backend/object_catalog.py` can be the target.

## Team

Team project for the AI Lab course by Sanya Khan, Owes Mehboob, Mehnoor Syeda and Krishlaye Dang.
