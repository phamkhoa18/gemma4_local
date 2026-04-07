#!/bin/bash

echo "================================================================"
echo "🚀 UBUNTU DEPLOYMENT SCRIPT FOR GEMMA API GATEWAY"
echo "================================================================"

# 1. System Update
echo -e "\n[1/5] Cập nhật hệ thống & Cài đặt System packages..."
sudo apt update > /dev/null 2>&1
sudo apt install -y python3 python3-venv python3-pip curl dos2unix > /dev/null 2>&1

# 2. Setup Ollama
echo -e "\n[2/5] Setup Engine Lõi (Ollama) cho Máy Yếu..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "✅ Ollama đã được cài đặt, bỏ qua..."
fi

# 3. Pull Gemma
echo -e "\n[3/5] Đang tải Model AI (Quá trình này có thể mất vài phút)..."
source .env 2>/dev/null || true
MODEL=${DEFAULT_MODEL:-"gemma:2b"}
ollama pull $MODEL

# 4. Setup Python Venv
echo -e "\n[4/5] Config môi trường Python Backend..."
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt > /dev/null 2>&1

# 5. Fix permissions
chmod +x setup_ubuntu.sh

echo -e "\n================================================================"
echo "✅ HOÀN TẤT CÀI ĐẶT SERVER!"
echo "👉 Để khởi chạy máy chủ vĩnh viễn ở chế độ nền:"
echo "   source venv/bin/activate"
echo "   nohup python main.py > server.log 2>&1 &"
echo "================================================================"
