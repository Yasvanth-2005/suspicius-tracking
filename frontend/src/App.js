import React, { useRef, useState, useEffect } from "react";
import Webcam from "react-webcam";
import "./App.css";

function App() {
  const webcamRef = useRef(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const modeRef = useRef("live");

  const [alert, setAlert] = useState("Connecting...");
  const [ws, setWs] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [frameCount, setFrameCount] = useState(0);
  const [retryCount, setRetryCount] = useState(0);
  const [mode, setMode] = useState("live"); // 'live' | 'upload'
  const [uploadedUrl, setUploadedUrl] = useState(null);
  const maxRetries = 5;

  // Keep a ref in sync for use inside intervals
  useEffect(() => {
    modeRef.current = mode;
  }, [mode]);

  useEffect(() => {
    let intervalId = null;

    const connectWebSocket = () => {
      if (retryCount >= maxRetries) {
        setAlert("Max reconnection attempts reached. Please refresh the page.");
        setIsConnected(false);
        return;
      }

      const websocket = new WebSocket("ws://localhost:8000/ws");

      websocket.onopen = () => {
        console.log("WebSocket connected");
        setAlert("Connected to backend - Processing video...");
        setIsConnected(true);
        setRetryCount(0); // Reset retry count on successful connection

        // Start sending frames only when connected
        intervalId = setInterval(() => {
          if (websocket.readyState !== WebSocket.OPEN) return;

          if (modeRef.current === "live") {
            if (!webcamRef.current) return;
            const screenshot = webcamRef.current.getScreenshot();
            if (screenshot) {
              websocket.send(screenshot);
              setFrameCount((prev) => prev + 1);
            }
          } else {
            // upload mode - capture from video element using canvas
            const video = videoRef.current;
            const canvas = canvasRef.current;
            if (!video || !canvas) return;
            if (video.paused || video.ended) return;

            const targetWidth = 640;
            const targetHeight = 480;
            if (canvas.width !== targetWidth) canvas.width = targetWidth;
            if (canvas.height !== targetHeight) canvas.height = targetHeight;

            const ctx = canvas.getContext("2d");
            ctx.drawImage(video, 0, 0, targetWidth, targetHeight);
            const dataUrl = canvas.toDataURL("image/jpeg", 0.8);
            if (dataUrl) {
              websocket.send(dataUrl);
              setFrameCount((prev) => prev + 1);
            }
          }
        }, 250); // ~4 FPS to reduce load
      };

      websocket.onmessage = (event) => {
        console.log("Received:", event.data);
        setAlert(event.data);
      };

      websocket.onclose = () => {
        console.log("WebSocket disconnected");
        setAlert(
          `Disconnected from backend (Retry ${retryCount + 1}/${maxRetries})`
        );
        setIsConnected(false);

        // Clear the interval when disconnected
        if (intervalId) {
          clearInterval(intervalId);
          intervalId = null;
        }

        // Only try to reconnect if we haven't exceeded max retries
        if (retryCount < maxRetries) {
          setRetryCount((prev) => prev + 1);
          setTimeout(connectWebSocket, 3000);
        }
      };

      websocket.onerror = (error) => {
        console.error("WebSocket error:", error);
        setAlert(`WebSocket error - Retry ${retryCount + 1}/${maxRetries}`);
        setIsConnected(false);

        // Clear the interval on error
        if (intervalId) {
          clearInterval(intervalId);
          intervalId = null;
        }
      };

      setWs(websocket);
    };

    connectWebSocket();

    return () => {
      // Cleanup function
      if (intervalId) {
        clearInterval(intervalId);
      }
      if (ws) {
        ws.close();
      }
    };
  }, [retryCount]); // Remove ws from dependencies to prevent re-creation

  const handleReconnect = () => {
    setRetryCount(0);
    setAlert("Attempting to reconnect...");
    setIsConnected(false);
    setFrameCount(0);
    if (ws) {
      ws.close();
    }
    // The useEffect will handle the reconnection
  };

  const handleModeChange = (newMode) => {
    if (newMode === mode) return;
    setMode(newMode);
    setFrameCount(0);
    if (newMode === "live") {
      setAlert("Live mode: streaming from webcam");
    } else {
      setAlert("Upload mode: choose a video file to analyze");
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    if (uploadedUrl) {
      URL.revokeObjectURL(uploadedUrl);
    }
    const url = URL.createObjectURL(file);
    setUploadedUrl(url);
    setAlert("Video loaded. Press Play to start analysis.");
  };

  const handleVideoPlay = () => {
    setAlert("Analyzing uploaded video...");
  };

  const handleVideoPause = () => {
    setAlert("Video paused");
  };

  const handleVideoEnded = () => {
    setAlert("Finished processing uploaded video");
  };

  useEffect(() => {
    return () => {
      if (uploadedUrl) URL.revokeObjectURL(uploadedUrl);
    };
  }, [uploadedUrl]);

  return (
    <div
      style={{
        textAlign: "center",
        padding: "20px",
        fontFamily: "Arial, sans-serif",
      }}
    >
      <h1 style={{ color: "#333", marginBottom: "20px" }}>
        🎥 Suspicious Activity Detection
      </h1>

      {/* Mode Toggle */}
      <div style={{ marginBottom: "16px" }}>
        <button
          onClick={() => handleModeChange("live")}
          style={{
            padding: "8px 16px",
            marginRight: 8,
            borderRadius: 6,
            border: "1px solid #ccc",
            background: mode === "live" ? "#4caf50" : "#f5f5f5",
            color: mode === "live" ? "white" : "#333",
            cursor: "pointer",
          }}
        >
          Live
        </button>
        <button
          onClick={() => handleModeChange("upload")}
          style={{
            padding: "8px 16px",
            borderRadius: 6,
            border: "1px solid #ccc",
            background: mode === "upload" ? "#4caf50" : "#f5f5f5",
            color: mode === "upload" ? "white" : "#333",
            cursor: "pointer",
          }}
        >
          Upload Video
        </button>
      </div>

      {/* Preview Area */}
      <div style={{ marginBottom: "16px" }}>
        {mode === "live" ? (
          <Webcam
            audio={false}
            ref={webcamRef}
            screenshotFormat="image/jpeg"
            width={640}
            height={480}
            style={{ border: "3px solid #ddd", borderRadius: "8px" }}
          />
        ) : (
          <div>
            <div style={{ marginBottom: 12 }}>
              <input
                type="file"
                accept="video/*"
                onChange={handleFileChange}
                style={{ cursor: "pointer" }}
              />
            </div>
            {uploadedUrl ? (
              <video
                ref={videoRef}
                src={uploadedUrl}
                controls
                width={640}
                height={480}
                onPlay={handleVideoPlay}
                onPause={handleVideoPause}
                onEnded={handleVideoEnded}
                style={{ border: "3px solid #ddd", borderRadius: "8px" }}
              />
            ) : (
              <div
                style={{
                  width: 640,
                  height: 480,
                  border: "3px dashed #bbb",
                  borderRadius: 8,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "#777",
                }}
              >
                Select a video to begin
              </div>
            )}
          </div>
        )}
      </div>

      {/* Hidden canvas for frame extraction in upload mode */}
      <canvas ref={canvasRef} style={{ display: "none" }} />

      {/* Status Box */}
      <div
        style={{
          padding: "15px",
          backgroundColor: isConnected ? "#e8f5e8" : "#ffe8e8",
          borderRadius: "8px",
          marginBottom: "10px",
          border: `2px solid ${isConnected ? "#4caf50" : "#f44336"}`,
        }}
      >
        <strong>Status:</strong> {alert}
      </div>

      <div style={{ fontSize: "14px", color: "#666", marginBottom: "10px" }}>
        Frames processed: {frameCount} | Connection:{" "}
        {isConnected ? "🟢 Connected" : "🔴 Disconnected"}
      </div>

      {!isConnected && retryCount >= maxRetries && (
        <button
          onClick={handleReconnect}
          style={{
            padding: "10px 20px",
            backgroundColor: "#007bff",
            color: "white",
            border: "none",
            borderRadius: "5px",
            cursor: "pointer",
            fontSize: "14px",
          }}
        >
          🔄 Reconnect
        </button>
      )}
    </div>
  );
}

export default App;
