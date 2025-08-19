# Suspicious Activity Detection System

A real-time video surveillance system that uses AI to detect suspicious activities using computer vision and deep learning.

## Features

- Real-time video processing from webcam
- AI-powered activity recognition using Slow R50 model
- Detection of suspicious activities like fighting, stealing, assaulting, etc.
- Web-based interface with live video feed
- WebSocket communication for real-time alerts

## Project Structure

```
hawk/
├── backend/          # Python FastAPI backend
│   ├── main.py       # Main server code
│   └── requirements.txt
└── frontend/         # React frontend
    ├── src/
    │   └── App.js    # Main React component
    └── package.json
```

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:

   ```bash
   cd backend
   ```

2. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:

   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Run the backend server:
   ```bash
   python main.py
   ```

The backend will start on `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:

   ```bash
   cd frontend
   ```

2. Install dependencies:

   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

The frontend will start on `http://localhost:3000`

## Usage

1. Open your browser and go to `http://localhost:3000`
2. Allow camera access when prompted
3. The system will start processing video frames in real-time
4. Suspicious activities will be detected and displayed as alerts

## Technical Details

- **Backend**: FastAPI with WebSocket support
- **Frontend**: React with react-webcam
- **AI Model**: Slow R50 pre-trained on Kinetics-400 dataset
- **Video Processing**: 8-frame clips at 5 FPS
- **Detection**: Real-time classification of 400+ activity classes

## Suspicious Activities Detected

The system monitors for activities such as:

- Fighting, punching, kicking, wrestling, boxing
- Stealing, pickpocketing, burglary, robbery
- Assaulting, attacking, chasing
- Arresting, handcuffing, police activities

## Troubleshooting

- Make sure both backend and frontend are running
- Check that your camera is accessible
- Ensure all dependencies are properly installed
- Check console logs for any error messages

## Requirements

- Python 3.8+
- Node.js 14+
- Webcam access
- Sufficient RAM for video processing (4GB+ recommended)
