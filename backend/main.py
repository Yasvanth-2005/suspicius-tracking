from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import base64
import cv2
import numpy as np
import torch
import torchvision.transforms as T
from collections import deque
import uvicorn

app = FastAPI()

# Load pre-trained model (downloads automatically)
model = torch.hub.load('facebookresearch/pytorchvideo:main', 'slow_r50', pretrained=True)
model.eval()
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model.to(device)
print(f"Using device: {device}")

# Define suspicious classes and a subset of Kinetics-400 labels
class_labels = [
    'playing basketball', 'cooking', 'dancing', 'fighting', 'running', 
    'stealing', 'assaulting', 'arresting', 'walking', 'writing'
]
suspicious_classes = ['fighting', 'stealing', 'assaulting', 'arresting']

# Preprocess transform for individual frames
frame_transform = T.Compose([
    T.ToPILImage(),  # Convert numpy array to PIL Image
    T.Resize((224, 224)),  # Resize to 224x224
    T.ToTensor(),  # Convert to tensor (C, H, W)
    T.Normalize(mean=[0.45, 0.45, 0.45], std=[0.225, 0.225, 0.225]),
])

class WebSocketHandler:
    def __init__(self):
        self.frame_buffer = deque(maxlen=8)  # Buffer for 8 frames

    async def process_clip(self):
        if len(self.frame_buffer) == 8:
            # Stack frames: each frame is (C, H, W) = (3, 224, 224)
            clip = torch.stack(list(self.frame_buffer), dim=1)  # (C, T, H, W) = (3, 8, 224, 224)
            clip = clip.unsqueeze(0).to(device)  # (1, C, T, H, W) = (1, 3, 8, 224, 224)
            print(f"Clip shape before model: {clip.shape}")
            with torch.no_grad():
                preds = model(clip)
                pred_class_idx = preds.argmax(-1).item()
                pred_class = class_labels[pred_class_idx] if pred_class_idx < len(class_labels) else "unknown"
                pred_prob = torch.softmax(preds, dim=-1)[0, pred_class_idx].item()
            if pred_class in suspicious_classes and pred_prob > 0.5:
                return f"Suspicious activity detected: {pred_class} (prob: {pred_prob:.2f})"
            return "Normal activity"
        return None

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    print("WebSocket connection attempt")
    await websocket.accept()
    print("WebSocket connected")
    handler = WebSocketHandler()
    try:
        while True:
            data = await websocket.receive_text()
            print("Received frame")
            img_data = base64.b64decode(data.split(',')[1])
            nparr = np.frombuffer(img_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                print("Failed to decode frame")
                continue
            print(f"Raw frame shape: {img.shape}")
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            processed_frame = frame_transform(rgb_img)  # (3, 224, 224)
            print(f"Processed frame shape: {processed_frame.shape}")
            handler.frame_buffer.append(processed_frame)
            
            result = await handler.process_clip()
            if result:
                print(f"Sending result: {result}")
                await websocket.send_text(result)
    except WebSocketDisconnect:
        handler.frame_buffer.clear()
        print("Client disconnected")

@app.get("/")
async def get():
    return HTMLResponse("<h1>Backend is running</h1>")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)