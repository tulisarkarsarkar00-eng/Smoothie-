SMOOTHIE BOT AI — LOCAL WEBSITE ZIP
===================================

WHAT THIS DOES
- Shows your ESP32-S3 camera stream on a website.
- Runs YOLO object detection on your laptop.
- Displays detected object names and confidence on the dashboard.
- The ESP32 only sends the camera stream; the laptop does the AI work.

IMPORTANT POWER NOTE
Use the correct regulated voltage for your exact servo model. Do not connect 9V directly to a standard SG90 servo or an Arduino 5V pin. Ask an adult to check power wiring if unsure.

BEFORE STARTING
1. Connect the ESP32-S3 and laptop to the SAME 2.4 GHz Wi-Fi/hotspot.
2. Start your ESP32 camera sketch.
3. Open Arduino Serial Monitor at 115200 baud and find the camera IP.
4. Keep the camera stream endpoint in this format:
   http://CAMERA_IP:81/stream

INSTALL
1. Extract this ZIP to a folder, for example Desktop\Smoothie_Bot_AI_Website.
2. Install Python 3.10–3.12 if possible for the easiest package compatibility.
3. Open Command Prompt in the extracted folder.
4. Run:
   py -m pip install -r requirements.txt

RUN
1. In Command Prompt, run:
   py app.py
2. Wait for Flask to start.
3. Open this address in your laptop browser:
   http://127.0.0.1:5000
4. Enter only the ESP32 IP address, for example:
   10.137.251.10
5. Press Connect.

FIRST AI START
The first start may download the YOLO11n model file (yolo11n.pt). Keep internet available for that first download. Later runs can use the downloaded model locally.

TROUBLESHOOTING
- If it says camera connection failed, check the IP in Serial Monitor.
- Ensure the laptop and ESP32 are on the same hotspot.
- ESP32-S3 camera Wi-Fi normally needs 2.4 GHz.
- If the camera IP changes after reconnecting the hotspot, enter the new IP.
- If the video is slow, try a lower camera resolution in your ESP32 camera sketch.
- If Python package installation fails, use Python 3.10–3.12 and repeat the install command.

NETWORK / PRIVACY
This starter app binds to 127.0.0.1, so the dashboard is intended for use on this laptop. Do not expose it to the public internet. The camera IP is a private local-network address.
