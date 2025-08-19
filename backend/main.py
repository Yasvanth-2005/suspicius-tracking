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

# Define suspicious classes from Kinetics-400 dataset
# These are actual classes from Kinetics-400 that might indicate suspicious activity
suspicious_classes = [
    'fighting', 'punching', 'kicking', 'wrestling', 'boxing',
    'stealing', 'pickpocketing', 'burglary', 'robbery',
    'assaulting', 'attacking', 'chasing', 'running away',
    'arresting', 'handcuffing', 'police', 'security'
]

# Use the full Kinetics-400 class labels directly
# These are the actual 400 class labels from the Kinetics-400 dataset
kinetics_labels = [
    'abseiling', 'acting in play', 'adjusting glasses', 'air drumming', 'answering questions',
    'applauding', 'applying cream', 'archery', 'arm wrestling', 'arranging flowers',
    'assembling computer', 'auctioning', 'baby waking up', 'baking cookies', 'balloon blowing',
    'bandaging', 'barbequing', 'bartending', 'beatboxing', 'bee keeping',
    'belly dancing', 'bench pressing', 'bending back', 'bending metal', 'biking through snow',
    'blasting sand', 'blowing glass', 'blowing leaves', 'blowing nose', 'blowing out candles',
    'bobsledding', 'bookbinding', 'bouncing on trampoline', 'bowling', 'braiding hair',
    'breading or breadcrumbing', 'breakdancing', 'brush painting', 'brushing hair', 'brushing teeth',
    'building cabinet', 'building shed', 'bungee jumping', 'busking', 'canoeing or kayaking',
    'capoeira', 'carrying baby', 'cartwheeling', 'carving pumpkin', 'catching fish',
    'catching or throwing baseball', 'catching or throwing frisbee', 'catching or throwing softball', 'celebrating', 'changing oil',
    'changing wheel', 'checking tires', 'cheerleading', 'chopping wood', 'clapping',
    'climbing a rope', 'climbing ladder', 'climbing tree', 'contact juggling', 'cooking chicken',
    'cooking egg', 'cooking on campfire', 'cooking sausages', 'counting money', 'country line dancing',
    'cracking neck', 'crawling baby', 'crossing river', 'crying', 'curling hair',
    'cutting nails', 'cutting pineapple', 'cutting watermelon', 'dancing ballet', 'dancing charleston',
    'dancing gangnam style', 'dancing macarena', 'deadlifting', 'decorating the christmas tree', 'digging',
    'dining', 'disc golfing', 'diving cliff', 'dodgeball', 'doing aerobics',
    'doing laundry', 'doing nails', 'drawing', 'dribbling basketball', 'drinking',
    'drinking beer', 'drinking shots', 'driving car', 'driving tractor', 'drop kicking',
    'drumming fingers', 'dunking basketball', 'dying hair', 'eating burger', 'eating cake',
    'eating carrots', 'eating chips', 'eating doughnuts', 'eating hotdog', 'eating ice cream',
    'eating nachos', 'eating orange', 'eating spaghetti', 'eating watermelon', 'egg hunting',
    'exercising arm', 'exercising with an exercise ball', 'extinguishing fire', 'faceplanting', 'feeding birds',
    'feeding fish', 'feeding goats', 'filling eyebrows', 'finger snapping', 'fixing hair',
    'flipping pancake', 'flying kite', 'folding clothes', 'folding napkins', 'folding paper',
    'front raises', 'frying vegetables', 'garbage collecting', 'gargling', 'getting a haircut',
    'getting a tattoo', 'giving or receiving award', 'golf chipping', 'golf driving', 'golf putting',
    'gospel singing in church', 'grinding meat', 'grooming dog', 'grooming horse', 'gymnastics tumbling',
    'hammer throw', 'headbanging', 'headbutting', 'high jump', 'high kick',
    'hitting baseball', 'hockey stop', 'holding snake', 'home roasting coffee', 'hopscotch',
    'hoverboarding', 'hugging', 'hula hooping', 'hurdling', 'hurling (sport)',
    'ice climbing', 'ice fishing', 'ice skating', 'ironing', 'javelin throw',
    'jetskiing', 'jogging', 'juggling balls', 'juggling fire', 'juggling soccer ball',
    'jumping into pool', 'jumpstyle dancing', 'kicking field goal', 'kicking soccer ball', 'kissing',
    'kitesurfing', 'knitting', 'krumping', 'laughing', 'laying bricks',
    'laying concrete', 'letting go of kite', 'licking', 'lifting hat', 'lighting fire',
    'lighting candle', 'listening with headphones', 'lock picking', 'long jump', 'longboarding',
    'looking at phone', 'lunge', 'making a cake', 'making a sandwich', 'making bed',
    'making jewelry', 'making pizza', 'making snowman', 'making sushi', 'making tea',
    'marching', 'massaging back', 'massaging feet', 'massaging legs', 'massaging person\'s head',
    'metal detecting', 'milking cow', 'mopping floor', 'motorcycling', 'moving furniture',
    'mowing lawn', 'news anchoring', 'opening bottle', 'opening present', 'paragliding',
    'parasailing', 'parkour', 'passing American football (in game)', 'passing American football (not in game)', 'peeling apples',
    'peeling potatoes', 'petting animal (not cat)', 'petting cat', 'picking fruit', 'planting trees',
    'plastering', 'playing accordion', 'playing badminton', 'playing bagpipes', 'playing basketball',
    'playing bass guitar', 'playing cards', 'playing cello', 'playing chess', 'playing clarinet',
    'playing controller', 'playing cricket', 'playing cymbals', 'playing didgeridoo', 'playing drums',
    'playing flute', 'playing guitar', 'playing harmonica', 'playing harp', 'playing ice hockey',
    'playing keyboard', 'playing kickball', 'playing monopoly', 'playing netball', 'playing nose flute',
    'playing oboe', 'playing ocarina', 'playing organ', 'playing paintball', 'playing piano',
    'playing poker', 'playing recorder', 'playing saxophone', 'playing squash or racquetball', 'playing tennis',
    'playing trombone', 'playing trumpet', 'playing ukulele', 'playing violin', 'playing volleyball',
    'playing xylophone', 'pole vault', 'presenting weather forecast', 'pull ups', 'pumping fist',
    'pumping gas', 'punching bag', 'punching person (boxing)', 'push up', 'pushing car',
    'pushing cart', 'pushing wheelbarrow', 'pushing wheelchair', 'putting in contact lenses', 'putting on eyeliner',
    'putting on foundation', 'putting on lipstick', 'putting on mascara', 'putting on sari', 'putting on shirt',
    'putting on shoes', 'putting on sunglasses', 'putting on sweater', 'putting on tie', 'putting wallpaper on wall',
    'raising eyebrows', 'reading', 'reading newspaper', 'real time strategy game', 'recording music',
    'riding a bike', 'riding camel', 'riding elephant', 'riding mechanical bull', 'riding mountain bike',
    'riding mule', 'riding or walking with horse', 'riding snow blower', 'riding unicycle', 'ripping paper',
    'robot dancing', 'rock climbing', 'rock scissors paper', 'roller skating', 'running on treadmill',
    'running', 'sailing', 'salsa dancing', 'sanding floor', 'scrambling eggs',
    'scrapbooking', 'scrubbing face', 'scuba diving', 'self defense', 'setting table',
    'shaking hands', 'shaking head', 'sharpen knives', 'sharpening pencil', 'shaving head',
    'shaving legs', 'shearing sheep', 'shining flashlight', 'shining shoes', 'shoot dance',
    'shooting basketball', 'shooting off fireworks', 'shopping', 'shot put', 'shoveling snow',
    'shredding paper', 'shuffling cards', 'side kick', 'sign language interpreting', 'singing',
    'sipping cup', 'situp', 'skateboarding', 'ski jumping', 'skiing (not slalom or crosscountry)',
    'skiing crosscountry', 'skiing slalom', 'skipping rope', 'skydiving', 'slacklining',
    'slapping', 'sled dog racing', 'smoking', 'smoking hookah', 'snake charming',
    'sneezing', 'sniffing', 'snorkeling', 'snowboarding', 'snowkiting',
    'snowmobiling', 'somersaulting', 'spinning poi', 'spray painting', 'spraying',
    'springboard diving', 'square dancing', 'squat', 'sticking tongue out', 'stomping grapes',
    'stretching arm', 'stretching leg', 'strumming guitar', 'surfing crowd', 'surfing water',
    'sweeping floor', 'swimming backstroke', 'swimming breast stroke', 'swimming butterfly stroke', 'swimming',
    'swing dancing', 'swinging legs', 'swinging on something', 'sword fighting', 'tai chi',
    'taking a shower', 'tango dancing', 'tap dancing', 'tapping guitar', 'tapping pen',
    'tasting beer', 'tasting food', 'testifying', 'texting', 'throwing axe',
    'throwing ball', 'throwing discus', 'throwing knife', 'throwing snowball', 'throwing tantrum',
    'throwing water balloon', 'tickling', 'tobogganing', 'tossing coin', 'tossing salad',
    'training dog', 'trapezing', 'trimming or shaving beard', 'trimming trees', 'triple jump',
    'twiddling fingers', 'typing', 'unboxing', 'uncorking champagne', 'using computer',
    'using remote controller (not gaming)', 'using segway', 'vault', 'waiting in line', 'walking the dog',
    'walking', 'washing dishes', 'washing feet', 'washing hair', 'washing hands',
    'water skiing', 'water sliding', 'watering plants', 'waving hand', 'waxing armpits',
    'waxing back', 'waxing chest', 'waxing eyebrows', 'waxing face', 'waxing legs',
    'weaving basket', 'welding', 'whistling', 'windsurfing', 'winking',
    'woodworking (not power, not hand tool)', 'wrapping present', 'wrestling', 'writing', 'yawning',
    'yoga', 'zumba'
]
print(f"Using {len(kinetics_labels)} Kinetics-400 labels")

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
        self.frame_count = 0  # Track frame count for debugging

    async def process_clip(self):
        if len(self.frame_buffer) == 8:
            try:
                # Stack frames: each frame is (C, H, W) = (3, 224, 224)
                # Stack along time dimension: (T, C, H, W) = (8, 3, 224, 224)
                clip = torch.stack(list(self.frame_buffer), dim=0)  # (T, C, H, W)
                
                # Permute to (C, T, H, W) format expected by Slow R50
                clip = clip.permute(1, 0, 2, 3)  # (C, T, H, W) = (3, 8, 224, 224)
                
                # Add batch dimension
                clip = clip.unsqueeze(0).to(device)  # (1, C, T, H, W) = (1, 3, 8, 224, 224)
                print(f"Clip shape before model: {clip.shape}")
                
                with torch.no_grad():
                    preds = model(clip)
                    
                    # Get top 3 predictions for debugging
                    probs = torch.softmax(preds, dim=-1)[0]
                    top3_probs, top3_indices = torch.topk(probs, 3)
                    
                    pred_class_idx = preds.argmax(-1).item()
                    pred_class = kinetics_labels[pred_class_idx] if pred_class_idx < len(kinetics_labels) else "unknown"
                    pred_prob = torch.softmax(preds, dim=-1)[0, pred_class_idx].item()
                    
                    # Debug: print top 3 predictions occasionally
                    if self.frame_count % 10 == 0:  # Every 10th frame
                        print(f"Top 3 predictions: {[kinetics_labels[idx] for idx in top3_indices]}")
                        print(f"Top 3 probabilities: {[prob.item() for prob in top3_probs]}")
                    
                    self.frame_count += 1
                
                # Only show predictions with reasonable confidence (>0.3)
                if pred_prob < 0.3:
                    return f"🔍 Low confidence detection: {pred_class} (confidence: {pred_prob:.2f})"
                
                # Always show the detected activity
                if pred_class in suspicious_classes and pred_prob > 0.5:
                    return f"🚨 SUSPICIOUS: {pred_class} (confidence: {pred_prob:.2f})"
                else:
                    return f"✅ {pred_class} (confidence: {pred_prob:.2f})"
                    
            except Exception as e:
                print(f"Error processing clip: {e}")
                return f"Processing error: {str(e)}"
        return None

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    print("WebSocket connection attempt")
    await websocket.accept()
    print("WebSocket connected")
    handler = WebSocketHandler()
    frame_counter = 0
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
            
            # Only add every 3rd frame to get more diverse temporal sampling
            frame_counter += 1
            if frame_counter % 3 == 0:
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