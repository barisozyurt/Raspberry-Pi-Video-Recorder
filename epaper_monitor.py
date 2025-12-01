#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import time
from datetime import datetime
import psutil
import socket
import subprocess
import signal
from gpiozero import Button
from PIL import Image, ImageDraw, ImageFont

# Waveshare e-Paper library - 2.7" model (Red color supported)
from waveshare_epd import epd2in7b as epd_module
print("2.7\" e-Paper HAT module loaded (Black-Red-White)")

# Button pins (GPIO numbers)
KEY1_PIN = 5
KEY2_PIN = 6
KEY3_PIN = 13
KEY4_PIN = 19

# Global variables
last_button_pressed = ""
epd = None
recording_process = None
recording_active = False
recording_start_time = None
streaming_process = None
streaming_active = False
streaming_url = ""
http_server_process = None

# Video capture settings
CAPTURE_DEVICE = "/dev/video0"
RECORDING_DIR = "/home/emre/recorder/videos"
STREAM_PORT = 8080

# Create recording directory
if not os.path.exists(RECORDING_DIR):
    os.makedirs(RECORDING_DIR)

def get_cpu_usage():
    """Returns CPU usage percentage"""
    return psutil.cpu_percent(interval=0.1)

def get_ram_usage():
    """Returns RAM usage info"""
    ram = psutil.virtual_memory()
    used_gb = ram.used / (1024**3)
    total_gb = ram.total / (1024**3)
    percent = ram.percent
    return used_gb, total_gb, percent

def get_disk_usage():
    """Returns disk usage info"""
    disk = psutil.disk_usage('/')
    used_gb = disk.used / (1024**3)
    total_gb = disk.total / (1024**3)
    percent = disk.percent
    return used_gb, total_gb, percent

def check_disk_space():
    """Check disk space. Returns True if enough space for recording"""
    disk = psutil.disk_usage('/')
    free_percent = 100 - disk.percent
    return free_percent >= 20

def get_ip_address():
    """Returns device IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "No Connection"

def start_recording():
    """Start video recording"""
    global recording_process, recording_active, recording_start_time, last_button_pressed
    
    if recording_active:
        print("Already recording!")
        return False
    
    # Check disk space
    if not check_disk_space():
        print("ERROR: Not enough disk space! Recording failed.")
        last_button_pressed = "ERROR: Disk full! (>20%)"
        return False
    
    try:
        # Recording filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(RECORDING_DIR, f"capture_{timestamp}.mp4")
        log_file = os.path.join(RECORDING_DIR, f"capture_{timestamp}.log")
        
        # ffmpeg command - Convert MJPEG to H.264
        cmd = [
            'ffmpeg',
            '-f', 'v4l2',
            '-input_format', 'mjpeg',
            '-video_size', '1920x1080',
            '-framerate', '30',
            '-i', CAPTURE_DEVICE,
            '-c:v', 'libx264',
            '-preset', 'ultrafast',
            '-crf', '23',
            '-y',
            output_file
        ]
        
        # Open log file
        log_handle = open(log_file, 'w')
        
        # Start ffmpeg in background
        recording_process = subprocess.Popen(
            cmd,
            stdout=log_handle,
            stderr=subprocess.STDOUT
        )
        
        recording_active = True
        recording_start_time = datetime.now()
        print(f"Video recording started: {output_file}")
        print(f"Log file: {log_file}")
        return True
        
    except Exception as e:
        print(f"Video recording start error: {e}")
        recording_active = False
        last_button_pressed = "ERROR: Recording failed"
        return False

def stop_recording():
    """Stop video recording"""
    global recording_process, recording_active, recording_start_time
    
    if not recording_active or recording_process is None:
        print("No active recording!")
        return
    
    try:
        # Send SIGINT to ffmpeg (like Ctrl+C)
        recording_process.send_signal(signal.SIGINT)
        recording_process.wait(timeout=5)
        
        duration = (datetime.now() - recording_start_time).total_seconds()
        print(f"Video recording stopped. Duration: {duration:.1f} seconds")
        
        recording_active = False
        recording_process = None
        recording_start_time = None
        
    except Exception as e:
        print(f"Video recording stop error: {e}")
        if recording_process:
            recording_process.kill()
        recording_active = False
        recording_process = None

def get_recording_duration():
    """Returns recording duration"""
    if recording_active and recording_start_time:
        duration = (datetime.now() - recording_start_time).total_seconds()
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        return f"{minutes:02d}:{seconds:02d}"
    return "00:00"

def start_streaming():
    """Start HTTP video streaming (HLS - browser compatible)"""
    global streaming_process, streaming_active, streaming_url, last_button_pressed
    
    if streaming_active:
        print("Already streaming!")
        return False
    
    try:
        ip_address = get_ip_address()
        
        # Create HLS directory
        hls_dir = "/home/emre/recorder/stream"
        if not os.path.exists(hls_dir):
            os.makedirs(hls_dir)
        
        # Clean old HLS files
        for f in os.listdir(hls_dir):
            os.remove(os.path.join(hls_dir, f))
        
        # Start ffmpeg HLS streaming
        ffmpeg_cmd = [
            'ffmpeg',
            '-f', 'v4l2',
            '-input_format', 'mjpeg',
            '-video_size', '1280x720',
            '-framerate', '15',
            '-i', CAPTURE_DEVICE,
            '-c:v', 'libx264',
            '-preset', 'ultrafast',
            '-tune', 'zerolatency',
            '-g', '15',
            '-f', 'hls',
            '-hls_time', '1',
            '-hls_list_size', '3',
            '-hls_flags', 'delete_segments',
            f'{hls_dir}/stream.m3u8'
        ]
        
        # Start ffmpeg in background
        streaming_process = subprocess.Popen(
            ffmpeg_cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        # Wait for ffmpeg to start
        time.sleep(2)
        
        # Create simple HTML page for viewing
        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <title>Live Stream</title>
    <script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
</head>
<body style="margin:0;background:#000;">
    <video id="video" controls autoplay style="width:100%;height:100vh;"></video>
    <script>
        var video = document.getElementById('video');
        if(Hls.isSupported()) {{
            var hls = new Hls();
            hls.loadSource('/stream.m3u8');
            hls.attachMedia(video);
        }} else if (video.canPlayType('application/vnd.apple.mpegurl')) {{
            video.src = '/stream.m3u8';
        }}
    </script>
</body>
</html>'''
        
        with open(f'{hls_dir}/index.html', 'w') as f:
            f.write(html_content)
        
        # Start Python HTTP server
        http_cmd = ['python3', '-m', 'http.server', str(STREAM_PORT), '--directory', hls_dir]
        global http_server_process
        http_server_process = subprocess.Popen(
            http_cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        streaming_active = True
        streaming_url = f"http://{ip_address}:{STREAM_PORT}"
        print(f"Streaming started: {streaming_url}")
        return True
        
    except Exception as e:
        print(f"Streaming start error: {e}")
        streaming_active = False
        last_button_pressed = "ERROR: Stream failed"
        return False

def stop_streaming():
    """Stop HTTP video streaming"""
    global streaming_process, streaming_active, streaming_url, http_server_process
    
    if not streaming_active:
        print("No active streaming!")
        return
    
    try:
        # Stop ffmpeg
        if streaming_process:
            streaming_process.send_signal(signal.SIGINT)
            streaming_process.wait(timeout=5)
        
        # Stop HTTP server
        if http_server_process:
            http_server_process.send_signal(signal.SIGINT)
            http_server_process.wait(timeout=5)
        
        print("Streaming stopped")
        
        streaming_active = False
        streaming_process = None
        http_server_process = None
        streaming_url = ""
        
    except Exception as e:
        print(f"Streaming stop error: {e}")
        if streaming_process:
            streaming_process.kill()
        if http_server_process:
            http_server_process.kill()
        streaming_active = False
        streaming_process = None
        http_server_process = None
        streaming_url = ""

def button_pressed(button_name):
    """Called when a button is pressed"""
    global last_button_pressed, recording_active, streaming_active
    
    # KEY4: Start/Stop video recording
    if "KEY4" in button_name:
        if recording_active:
            stop_recording()
            last_button_pressed = "Recording stopped"
        else:
            success = start_recording()
            if success:
                last_button_pressed = "Recording..."
    
    # KEY3: Start/Stop streaming
    elif "KEY3" in button_name:
        if streaming_active:
            stop_streaming()
            last_button_pressed = "Stream stopped"
        else:
            success = start_streaming()
            if success:
                last_button_pressed = "Streaming..."
    
    else:
        last_button_pressed = f"{button_name} - {datetime.now().strftime('%H:%M:%S')}"
    
    print(f"{button_name} pressed - {datetime.now().strftime('%H:%M:%S')}")
    update_display()

def setup_buttons():
    """Configure buttons"""
    button1 = Button(KEY1_PIN, pull_up=True, bounce_time=0.1)
    button2 = Button(KEY2_PIN, pull_up=True, bounce_time=0.1)
    button3 = Button(KEY3_PIN, pull_up=True, bounce_time=0.1)
    button4 = Button(KEY4_PIN, pull_up=True, bounce_time=0.1)
    
    button1.when_pressed = lambda: button_pressed("KEY1 (GPIO 5)")
    button2.when_pressed = lambda: button_pressed("KEY2 (GPIO 6)")
    button3.when_pressed = lambda: button_pressed("KEY3 (GPIO 13)")
    button4.when_pressed = lambda: button_pressed("KEY4 (GPIO 19)")
    
    return [button1, button2, button3, button4]

def update_display():
    """Update E-Paper display (Black-Red-White)"""
    global epd, last_button_pressed
    
    try:
        # Black-white image layer
        image_black = Image.new('1', (epd.height, epd.width), 255)
        draw_black = ImageDraw.Draw(image_black)
        
        # Red image layer
        image_red = Image.new('1', (epd.height, epd.width), 255)
        draw_red = ImageDraw.Draw(image_red)
        
        # Font settings
        try:
            font_large = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
            font_medium = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
            font_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Date and time (side by side) - RED
        now = datetime.now()
        y_pos = 5
        date_str = now.strftime("%d.%m.%Y")
        time_str = now.strftime("%H:%M:%S")
        draw_red.text((5, y_pos), f"{date_str}  {time_str}", font=font_large, fill=0)
        y_pos += 20
        
        # Line - black
        draw_black.line((5, y_pos, epd.height-5, y_pos), fill=0, width=1)
        y_pos += 8
        
        # System info
        cpu_usage = get_cpu_usage()
        used_ram, total_ram, ram_percent = get_ram_usage()
        used_disk, total_disk, disk_percent = get_disk_usage()
        
        draw_red.text((5, y_pos), "SYSTEM INFO:", font=font_small, fill=0)
        y_pos += 14
        
        # First row: CPU, RAM, DISK percentages - black
        draw_black.text((5, y_pos), f"CPU:{cpu_usage:.0f}%", font=font_medium, fill=0)
        draw_black.text((70, y_pos), f"RAM:{ram_percent:.0f}%", font=font_medium, fill=0)
        draw_black.text((140, y_pos), f"DISK:{disk_percent:.0f}%", font=font_medium, fill=0)
        y_pos += 14
        
        # Second row: Details - black
        draw_black.text((70, y_pos), f"{used_ram:.1f}/{total_ram:.0f}GB", font=font_small, fill=0)
        draw_black.text((140, y_pos), f"{used_disk:.0f}/{total_disk:.0f}GB", font=font_small, fill=0)
        y_pos += 16
        
        # Line - black
        draw_black.line((5, y_pos, epd.height-5, y_pos), fill=0, width=1)
        y_pos += 8
        
        # IP address - black
        ip_address = get_ip_address()
        draw_black.text((5, y_pos), f"IP: {ip_address}", font=font_small, fill=0)
        
        # Recording status - Red background, white text
        if recording_active:
            rec_duration = get_recording_duration()
            rec_text = f" RECORDING {rec_duration} "
            bbox = font_medium.getbbox(rec_text)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            # Red background box
            draw_red.rectangle([125, y_pos-2, 125+text_width+6, y_pos+text_height+4], fill=0)
            # White text
            draw_black.rectangle([125, y_pos-2, 125+text_width+6, y_pos+text_height+4], fill=255)
            draw_black.text((128, y_pos), rec_text, font=font_medium, fill=255)
        
        y_pos += 18
        
        # Streaming status
        if streaming_active:
            draw_black.line((5, y_pos, epd.height-5, y_pos), fill=0, width=1)
            y_pos += 5
            # Red background for LIVE
            live_text = " LIVE "
            bbox = font_medium.getbbox(live_text)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            draw_red.rectangle([5, y_pos-1, 5+text_width+4, y_pos+text_height+3], fill=0)
            draw_black.rectangle([5, y_pos-1, 5+text_width+4, y_pos+text_height+3], fill=255)
            draw_black.text((7, y_pos), live_text, font=font_medium, fill=255)
            
            # Stream URL
            draw_black.text((55, y_pos), f"{streaming_url}", font=font_small, fill=0)
            y_pos += 18
        
        # Last pressed button
        if last_button_pressed:
            draw_black.line((5, y_pos, epd.height-5, y_pos), fill=0, width=2)
            y_pos += 8
            draw_red.text((5, y_pos), "Last button:", font=font_small, fill=0)
            y_pos += 16
            # Split button name into lines
            button_parts = last_button_pressed.split(' - ')
            draw_black.text((5, y_pos), button_parts[0], font=font_medium, fill=0)
            if len(button_parts) > 1:
                y_pos += 16
                draw_black.text((5, y_pos), f"time: {button_parts[1]}", font=font_small, fill=0)
        
        # Update display (black and red layers)
        epd.display(epd.getbuffer(image_black), epd.getbuffer(image_red))
        
    except Exception as e:
        print(f"Display update error: {e}")

def main():
    global epd, last_button_pressed
    buttons = None
    
    try:
        # Initialize E-Paper display
        print("Initializing E-Paper display...")
        epd = epd_module.EPD()
        epd.init()
        epd.Clear()
        
        print(f"Display size: {epd.width}x{epd.height} pixels")
        
        # Setup buttons
        print("Configuring buttons...")
        buttons = setup_buttons()
        
        print("System ready. Updating display...")
        
        # Main loop
        while True:
            # Check disk space if recording
            if recording_active and not check_disk_space():
                print("WARNING: Disk full! Auto-stopping recording...")
                stop_recording()
                last_button_pressed = "STOPPED: Disk full!"
            
            update_display()
            time.sleep(60)  # Update every 1 minute
            
    except KeyboardInterrupt:
        print("\n\nTerminating program (CTRL+C)...")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nPerforming cleanup...")
        
        # Stop active video recording
        if recording_active:
            print("Stopping active video recording...")
            try:
                stop_recording()
                print("✓ Video recording stopped")
            except Exception as e:
                print(f"⚠ Video recording stop error: {e}")
        
        # Stop active streaming
        if streaming_active:
            print("Stopping active streaming...")
            try:
                stop_streaming()
                print("✓ Streaming stopped")
            except Exception as e:
                print(f"⚠ Streaming stop error: {e}")
        
        # Close buttons
        if buttons:
            print("Closing GPIO buttons...")
            try:
                for button in buttons:
                    button.close()
                print("✓ Buttons closed")
            except Exception as e:
                print(f"⚠ Button close error: {e}")
        
        # Clear and close E-Paper display
        if epd:
            print("Clearing E-Paper display...")
            try:
                epd.init()
                epd.Clear()
                print("✓ Display cleared")
            except Exception as e:
                print(f"⚠ Display clear error: {e}")
            
            # Close SPI and GPIO connections
            try:
                epd_module.epdconfig.module_exit()
                print("✓ SPI and GPIO connections closed")
            except Exception as e:
                print(f"⚠ Connection close error: {e}")
        
        print("Program terminated cleanly.\n")

if __name__ == '__main__':
    main()
