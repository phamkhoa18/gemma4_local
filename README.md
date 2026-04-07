# Gemma Local API Gateway 🚀

Hệ thống API Proxy chuyên biệt để quản lý các Local LLM (đặc biệt là Gemma) trên máy chủ Ubuntu/Linux dành cho máy yếu. Hệ thống đóng vai trò như một **API Gateway**, bọc lớp bảo mật ở ngoài và phân phối traffic cho **Ollama** ở bên trong.

## ✨ Tính năng nổi bật
- **Chuẩn OpenAI API (`/v1/chat/completions`)**: Có thể dễ dàng ghép nối hệ thống này với bất kỳ thư viện phổ biến nào (LangChain, AutoGen, LlamaIndex, v.v.).
- **Tối ưu Server/Máy Yếu**: Sử dụng Ollama (C++ compiled) dưới nền để đảm bảo không gặp lỗi Memory Leak, tự tối ưu hóa vRAM/RAM.
- **Bảo mật API Key**: Hệ thống có sẵn cơ chế sinh API Key tự động chuẩn thương mại. Không ai có thể gọi API nếu không có khóa.
- **Frontend Dashboard VIP**: Trang quản trị bằng Tailwind CSS trực quan - nơi bạn test LLM và lấy Key trực tiếp.
- **Dễ dàng Custom Environment**: Thiết lập mọi thứ qua `.env`.

---

## 💻 Hướng Dẫn Triển Khai Lên Máy Chủ Ubuntu

### Bước 1. Đưa Mã Nguồn Lên Máy Chủ
Upload thư mục project này lên máy chủ Ubuntu của bạn thông qua SFTP (FileZilla/WinSCP) hoặc Git.

### Bước 2. Cấu Hình `.env`
Đổi thông số cổng mạng hoặc tên model tuỳ thích. File `.env` mặc định như sau:
```env
API_HOST=0.0.0.0
API_PORT=9000
OLLAMA_URL=http://localhost:11434/api/chat
DEFAULT_MODEL=gemma:2b
ENVIRONMENT=production
```

### Bước 3. Cài Đặt Tự Động Toàn Diện
Cấp quyền thực thi và chạy file cài đặt một chạm (File này sẽ tự tải cài Ollama, Python, và Pull model tự động):
```bash
chmod +x setup_ubuntu.sh
./setup_ubuntu.sh
```

### Bước 4. Chạy Máy Chủ Background (Vĩnh viễn)
Để Gateway chạy ổn định ngay cả khi bạn đóng cửa sổ Terminal SSH (dùng nohup/tmux):
```bash
# Kích hoạt Python ảo
source venv/bin/activate

# Chạy Server đẩy vào nền, xuất log ra file server.log
nohup python main.py > server.log 2>&1 &
```

> **🔥 Lưu ý Firewall**: Lên bảng điều khiển Cloud / VPS của bạn (hoặc dùng ufw) để mở port `9000`.
> ```bash
> sudo ufw allow 9000
> ```

---

## 🔌 Hướng Dẫn Sử Dụng API

### 1. Bảng Điều Khiển (Dashboard)
Truy cập qua trình duyệt: `http://<IP-MÁY-CHỦ>:9000`
- Ở đây bạn bấm **Tạo API Key Mới**.
- Có thể nhắn tin trực tiếp để kiểm tra tốc độ trả lời của Gemma.

### 2. Tích Hợp Vào Bất Kỳ Ngôn Ngữ/App Nào Khác
Endpoint giả lập hoàn toàn ChatGPT!

**[POST] `/v1/chat/completions`**
**Headers:**
- `Content-Type: application/json`
- `Authorization: Bearer <API_KEY_CỦA_BẠN_ĐÃ_TẠO>`

**Body Example (JSON):**
```json
{
  "model": "gemma:2b",
  "messages": [
    {"role": "user", "content": "Xin chào, bạn là ai?"}
  ],
  "stream": true
}
```

---
*Created for Thuc_tap_tot_nghiep - 2026*
