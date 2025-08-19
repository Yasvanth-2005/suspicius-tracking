import React, { useRef, useState, useEffect } from "react";
import Webcam from "react-webcam";
import "./App.css";

function App() {
  const webcamRef = useRef(null);
  const [alert, setAlert] = useState("Connecting...");
  const [ws, setWs] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [frameCount, setFrameCount] = useState(0);
  const [retryCount, setRetryCount] = useState(0);
  const maxRetries = 5;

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
          if (webcamRef.current && websocket.readyState === WebSocket.OPEN) {
            const screenshot = webcamRef.current.getScreenshot();
            if (screenshot) {
              websocket.send(screenshot);
              setFrameCount((prev) => prev + 1);
            }
          }
        }, 200); // 5 FPS to reduce load and improve processing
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

      <div style={{ marginBottom: "20px" }}>
        <Webcam
          audio={false}
          ref={webcamRef}
          screenshotFormat="image/jpeg"
          width={640}
          height={480}
          style={{ border: "3px solid #ddd", borderRadius: "8px" }}
        />
      </div>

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
