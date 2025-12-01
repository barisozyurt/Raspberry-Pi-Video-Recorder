# E-Paper Monitor - Raspberry Pi 5

System monitor application developed for 2.7" e-Paper HAT on Raspberry Pi 5.

## Features

- ✅ **Date and Time**: Real-time date and time display
- ✅ **CPU Usage**: Real-time CPU percentage
- ✅ **RAM Usage**: RAM usage percentage and GB details
- ✅ **Disk Usage**: Disk usage percentage and GB details
- ✅ **IP Address**: Network connection info
- ✅ **Button Control**: 4 button support on HAT (GPIO 5, 6, 13, 19)
- ✅ **Video Recording**: KEY4 button to record video from USB HDMI Capture card
- ✅ **Live Streaming**: KEY3 button to start/stop HTTP live streaming (HLS)
- ✅ **Red Color Support**: Black-Red-White e-Paper display
- ✅ **Auto Update**: Screen refresh every 1 minute (instant update on button press)

## Requirements

- Raspberry Pi 5
- Waveshare 2.7" e-Paper HAT B (176x264 pixels, Black-Red-White)
- USB HDMI Capture Card
- Python 3.x
- SPI must be enabled

## Installation

1. Clone the repository or download files:
```bash
cd /home/emre/recorder
```

2. Make the install script executable and run it:
```bash
chmod +x install.sh
./install.sh
```

The installation script automatically:
- Updates system packages
- Installs required libraries (python3-pip, python3-pil, fonts-dejavu, swig, lgpio, ffmpeg, v4l-utils)
- Creates Python virtual environment
- Installs Python packages (psutil, gpiozero, pillow, waveshare-epd)
- Downloads and installs Waveshare e-Paper library

3. Enable SPI (if needed):
```bash
sudo raspi-config
# Interface Options > SPI > Enable
sudo reboot
```

## Usage

### Manual Run
```bash
# Run with virtual environment (recommended)
cd /home/emre/recorder
sudo venv/bin/python3 epaper_monitor.py

# Or with full path
sudo /home/emre/recorder/venv/bin/python3 /home/emre/recorder/epaper_monitor.py
```

**Note:** `sudo` is required for GPIO access.

### Auto Start (Systemd Service)

To automatically start on system boot:

```bash
# Copy service file
sudo cp epaper-monitor.service /etc/systemd/system/

# Enable service
sudo systemctl daemon-reload
sudo systemctl enable epaper-monitor.service
sudo systemctl start epaper-monitor.service

# Check service status
sudo systemctl status epaper-monitor.service
```

### Service Commands

```bash
# Start service
sudo systemctl start epaper-monitor.service

# Stop service
sudo systemctl stop epaper-monitor.service

# Restart service
sudo systemctl restart epaper-monitor.service

# View logs
sudo journalctl -u epaper-monitor.service -f
```

## Button Configuration

Buttons on the HAT are connected to the following GPIO pins:

| Button | GPIO | Function |
|--------|------|----------|
| KEY1 | GPIO 5 | Standard button |
| KEY2 | GPIO 6 | Standard button |
| KEY3 | GPIO 13 | **Live Streaming (Start/Stop)** |
| KEY4 | GPIO 19 | **Video Recording (Start/Stop)** |

### Video Recording (KEY4)

When you press **KEY4**:
- Video recording from USB HDMI Capture card starts/stops
- Recordings are saved to `/home/emre/recorder/videos/` as `capture_YYYYMMDD_HHMMSS.mp4`
- Display shows **RECORDING MM:SS** with red background
- Format: 1920x1080@30fps, H.264 codec
- Press KEY4 again to stop recording

### Live Streaming (KEY3)

When you press **KEY3**:
- HTTP Live Streaming (HLS) starts/stops
- Display shows **LIVE** indicator with stream URL
- Access the stream from any browser on the same network
- Format: HLS (HTTP Live Streaming), 1280x720@15fps

**To watch the stream:**
1. Press KEY3 to start streaming
2. Open browser on any device in the same network
3. Go to: `http://<IP_ADDRESS>:8080`
4. Press KEY3 again to stop streaming

### Display Colors

- 🔴 **Red**: Date/Time, "SYSTEM INFO" header, RECORDING indicator, LIVE indicator
- ⚫ **Black**: CPU/RAM/DISK values, IP address, button names, lines
- ⚪ **White**: Background

## Display Layout

```
29.11.2025  12:30:45
─────────────────────
SYSTEM INFO:
CPU:25%  RAM:45%  DISK:60%
         2.1/8GB  15/25GB
─────────────────────
IP: 192.168.1.34
         [RECORDING 05:23]
─────────────────────
LIVE  http://192.168.1.34:8080
─────────────────────
Last button:
Recording...
```

## Troubleshooting

### SPI Not Enabled
```bash
sudo raspi-config
# Interface Options > SPI > Enable
sudo reboot
```

### GPIO Permission Error
Add your user to gpio and spi groups:
```bash
sudo usermod -a -G gpio,spi,video $USER
sudo reboot
```

### lgpio Installation Error
If lgpio installation fails:
```bash
sudo apt-get install -y swig liblgpio-dev python3-lgpio
cd /home/emre/recorder
venv/bin/pip install lgpio
```

### Waveshare Library Error
If install script fails, manual installation:
```bash
cd ~
git clone https://github.com/waveshare/e-Paper.git
cd e-Paper/RaspberryPi_JetsonNano/python
sudo python3 setup.py install
```

### Video Capture Not Working
Check USB capture card:
```bash
v4l2-ctl --list-devices
v4l2-ctl --device=/dev/video0 --all | grep "Read buffers"
```
If "Read buffers: 0", no HDMI signal is connected.

### Streaming Not Accessible
- Ensure firewall allows port 8080
- Check if both devices are on the same network
- Try: `sudo ufw allow 8080`

## Libraries

### System Packages
- `python3-pip`: Python package manager
- `python3-pil`: Python image processing library
- `python3-numpy`: Numerical computing
- `fonts-dejavu-core`: DejaVu fonts
- `git`: Version control system
- `swig`: Wrapper generator for C/C++ libraries
- `liblgpio-dev`: GPIO library (development)
- `python3-lgpio`: GPIO library (Python)
- `ffmpeg`: Video encoding/streaming
- `v4l-utils`: Video4Linux utilities

### Python Packages (Virtual Environment)
- `psutil`: System info (CPU, RAM, Disk)
- `gpiozero`: GPIO control
- `Pillow`: Image processing
- `waveshare-epd`: E-Paper display driver
- `RPi.GPIO`: Raspberry Pi GPIO
- `spidev`: SPI interface
- `lgpio`: Modern GPIO library (recommended for Raspberry Pi 5)

## File Structure

```
/home/emre/recorder/
├── epaper_monitor.py    # Main application
├── install.sh           # Installation script
├── requirements.txt     # Python dependencies
├── README.md            # This file
├── epaper-monitor.service  # Systemd service file
├── venv/                # Python virtual environment
├── videos/              # Recorded videos directory
│   └── capture_*.mp4    # Video recordings
└── stream/              # Streaming directory
    ├── index.html       # Stream viewer page
    └── stream.m3u8      # HLS playlist
```

## License

This project is free software.

## Support

If you have issues or suggestions, please open an issue.
