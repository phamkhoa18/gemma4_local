#!/bin/bash

echo "================================================================"
echo "🚀 UBUNTU DEPLOYMENT SCRIPT FOR VINCODE AI GATEWAY"
echo "================================================================"

# 1. System Update
echo -e "\n[1/5] Kiểm tra hệ thống (Cài đặt các gói thiếu)..."
# Tránh cài bừa nếu python3 và mongosh đã có
if ! command -v python3 &> /dev/null || ! command -v curl &> /dev/null; then
    sudo apt update > /dev/null 2>&1
    sudo apt install -y python3 python3-venv python3-pip curl dos2unix > /dev/null 2>&1
else
    echo "✅ Máy chủ đã có sẵn Python 3. Dùng nguyên hiện trạng."
fi

# 2. Cài đặt MongoDB (Nếu chưa có)
echo -e "\n[2/5] Setup MongoDB Backend..."
if command -v mongosh &> /dev/null || command -v mongod &> /dev/null || command -v mongo &> /dev/null; then
    echo "✅ Hệ thống đã có MongoDB Core, tuyệt vời!"
elif command -v docker &> /dev/null; then
    echo "Phát hiện Docker, khởi chạy MongoDB Container..."
    sudo docker start vincode_mongo &> /dev/null || sudo docker run -d -p 27017:27017 --name vincode_mongo --restart=always mongo:latest
else
    echo "Đang cài đặt MongoDB Native..."
    sudo apt install -y mongodb > /dev/null 2>&1
fi

# 3. Setup Ollama
echo -e "\n[3/5] Setup Engine Lõi (Ollama) cho Máy Yếu..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "✅ Ollama đã được cài đặt, bỏ qua..."
fi

# 4. Pull Gemma
echo -e "\n[4/5] Đang kết nối tới Ollama / Tải Model AI..."
source .env 2>/dev/null || true
MODEL=${DEFAULT_MODEL:-"gemma:2b"}
ollama pull $MODEL

# 5. Setup Python Venv
echo -e "\n[5/5] Không gây can thiệp máy chủ: Đang tạo venv riêng biệt cho dự án..."
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt > /dev/null 2>&1

chmod +x setup_ubuntu.sh

echo -e "\n================================================================"
echo "✅ HOÀN TẤT CÀI ĐẶT SERVER!"
echo "👉 Để khởi chạy máy chủ vĩnh viễn ở chế độ nền:"
echo "   source venv/bin/activate"
echo "   nohup python main.py > server.log 2>&1 &"
echo "================================================================"
