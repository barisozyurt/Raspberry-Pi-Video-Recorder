#!/bin/bash

echo "=========================================="
echo "E-Paper Monitor Kurulum Scripti"
echo "=========================================="
echo ""

# Renk kodları
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Hata kontrolü fonksiyonu
check_error() {
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Hata: $1${NC}"
        exit 1
    else
        echo -e "${GREEN}✅ Başarılı: $1${NC}"
    fi
}

# Root kontrolü
if [ "$EUID" -eq 0 ]; then 
    echo -e "${RED}Bu scripti root olarak çalıştırmayın!${NC}"
    echo "Normal kullanıcı olarak çalıştırın: ./install.sh"
    exit 1
fi

echo -e "${YELLOW}1. Sistem güncelleniyor...${NC}"
sudo apt-get update
check_error "Sistem güncelleme"

echo ""
echo -e "${YELLOW}2. Gerekli sistem paketleri yükleniyor...${NC}"
echo "   - python3-pip, python3-full, python3-venv"
echo "   - python3-pil, python3-numpy"
echo "   - fonts-dejavu-core, git"
echo "   - swig (GPIO kütüphanesi için)"
echo "   - liblgpio-dev, python3-lgpio (Raspberry Pi 5 GPIO)"
echo "   - ffmpeg (video kayıt için)"
echo "   - v4l-utils (USB capture kart için)"
sudo apt-get install -y python3-pip python3-full python3-venv python3-pil python3-numpy fonts-dejavu-core git swig liblgpio-dev python3-lgpio ffmpeg v4l-utils
check_error "Sistem paketleri"

echo ""
echo -e "${YELLOW}3. Virtual environment oluşturuluyor...${NC}"
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ ! -d "venv" ]; then
    python3 -m venv venv
    check_error "Virtual environment oluşturma"
else
    echo -e "${GREEN}Virtual environment zaten mevcut${NC}"
fi

echo ""
echo -e "${YELLOW}4. Python kütüphaneleri yükleniyor...${NC}"
echo "   - psutil, gpiozero, pillow"
echo "   - RPi.GPIO, spidev, lgpio"
echo "   - requirements.txt dosyasından..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
check_error "Python kütüphaneleri"

# lgpio'yu ayrıca kur (Raspberry Pi 5 için önemli)
echo ""
echo -e "${YELLOW}4.1. lgpio kütüphanesi kuruluyor (Raspberry Pi 5 için)...${NC}"
pip install lgpio
if [ $? -ne 0 ]; then
    echo -e "${YELLOW}⚠️  lgpio kurulumunda sorun oldu, ancak devam ediliyor...${NC}"
else
    echo -e "${GREEN}✅ lgpio başarıyla kuruldu${NC}"
fi

echo ""
echo -e "${YELLOW}5. Waveshare e-Paper kütüphanesi kontrol ediliyor...${NC}"
if [ ! -d "$HOME/e-Paper" ]; then
    echo "Waveshare kütüphanesi indiriliyor..."
    cd ~
    git clone https://github.com/waveshare/e-Paper.git
    check_error "Waveshare kütüphanesi indirme"
    
    cd e-Paper/RaspberryPi_JetsonNano/python
    source "$SCRIPT_DIR/venv/bin/activate"
    pip install .
    check_error "Waveshare kütüphanesi kurulum"
else
    echo -e "${GREEN}Waveshare kütüphanesi zaten yüklü${NC}"
fi

echo ""
echo -e "${YELLOW}6. Dosya izinleri ayarlanıyor...${NC}"
chmod +x "$SCRIPT_DIR/epaper_monitor.py"
check_error "Dosya izinleri"

echo ""
echo -e "${YELLOW}7. Kullanıcı izinleri kontrol ediliyor...${NC}"
if groups $USER | grep -q '\bgpio\b'; then
    echo -e "${GREEN}Kullanıcı GPIO grubunda${NC}"
else
    echo -e "${YELLOW}Kullanıcı GPIO grubuna ekleniyor...${NC}"
    sudo usermod -a -G gpio,spi $USER
    echo -e "${GREEN}✅ GPIO ve SPI gruplarına eklendi${NC}"
    echo -e "${YELLOW}⚠️  Değişikliklerin etkili olması için sistemi yeniden başlatın: sudo reboot${NC}"
fi

echo ""
echo -e "${YELLOW}8. SPI durumu kontrol ediliyor...${NC}"
if lsmod | grep -q spi_; then
    echo -e "${GREEN}SPI zaten etkin${NC}"
else
    echo -e "${YELLOW}⚠️  SPI etkin değil. Lütfen manuel olarak etkinleştirin:${NC}"
    echo "  sudo raspi-config"
    echo "  Interface Options > SPI > Enable"
    echo "  Sonra sistemi yeniden başlatın: sudo reboot"
fi

echo ""
echo "=========================================="
echo -e "${GREEN}✅ Kurulum tamamlandı!${NC}"
echo "=========================================="
echo ""
echo -e "${YELLOW}Programı çalıştırmak için:${NC}"
echo "  cd $SCRIPT_DIR"
echo "  sudo venv/bin/python3 epaper_monitor.py"
echo ""
echo -e "${YELLOW}Not: GPIO erişimi için 'sudo' gereklidir!${NC}"
echo ""
echo -e "${YELLOW}Otomatik başlatma için servis kurmak isterseniz:${NC}"
echo "  sudo cp $SCRIPT_DIR/epaper-monitor.service /etc/systemd/system/"
echo "  sudo systemctl daemon-reload"
echo "  sudo systemctl enable epaper-monitor.service"
echo "  sudo systemctl start epaper-monitor.service"
echo ""
echo -e "${YELLOW}⚠️  Önemli Hatırlatmalar:${NC}"
echo "  1. SPI'yi etkinleştirin: sudo raspi-config > Interface Options > SPI"
echo "  2. GPIO/SPI grup değişikliği için sistemi yeniden başlatın: sudo reboot"
echo "  3. İlk çalıştırmada 'sudo' kullanmayı unutmayın!"
echo ""
echo -e "${GREEN}E-Paper HAT bilgisi: 2.7\" (176x264 piksel)${NC}"
echo ""
