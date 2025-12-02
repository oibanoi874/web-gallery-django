import os
import time
import json
import requests
import platform
import threading
import random 
from django.shortcuts import render
from django.http import HttpRequest
from user_agents import parse 

# --- Cấu hình Telegram và File ---
# LƯU Ý: VUI LÒNG KIỂM TRA LẠI TELEGRAM_BOT_TOKEN VÀ TELEGRAM_CHAT_ID CỦA BẠN
TELEGRAM_BOT_TOKEN = '8507604953:AAH8XuJlBGzsH4JZCgXxW4dqBTVglKSIntI' 
TELEGRAM_CHAT_ID = '7698396977' 

file_url = 'ALL_SCRAPED_URLS.txt'
PORT = 8080 

# --- 1. Hàm Hỗ trợ ---

def load_urls():
    """Tải danh sách URL từ file."""
    try:
        with open(file_url, 'r') as f: 
            urls = [line.strip() for line in f if line.strip()] 
        return urls
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy file {file_url}.")
        return []

def send_telegram_message(message: str):
    """
    Gửi thông báo đến Telegram bằng chế độ HTML.
    """
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'HTML' 
    }
    try:
        response = requests.post(url, data=payload, timeout=5)
        response.raise_for_status() # Bắt lỗi HTTP (4xx hoặc 5xx)
    except requests.exceptions.HTTPError as e:
        print(f"Lỗi khi gửi Telegram: {e}")
        # THÊM LOG NỘI DUNG GỬI ĐỂ DEBUG
        print(f"Nội dung bị lỗi: {message}")
    except requests.exceptions.RequestException as e:
        print(f"Lỗi khi gửi Telegram: {e}")


def get_ip_info(ip: str) -> dict:
    """Tra cứu thông tin IP. (Hàm mẫu)"""
    return {'location': 'N/A', 'is_proxy': False} 

def get_client_ip(request: HttpRequest):
    """Lấy địa chỉ IP thực của người dùng."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

# --- 2. Hàm View Chính (index) ---

def index(request: HttpRequest):
    """
    Route chính để hiển thị trang web, in log, và gửi thông báo Telegram.
    """
    
    # 1. Lấy thông tin truy cập
    user_ip = get_client_ip(request)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    full_url = request.build_absolute_uri() 
    user_agent_string = request.META.get('HTTP_USER_AGENT', '')
    
    # 2. Phân tích User Agent
    ua = parse(user_agent_string)
    browser_info = f"{ua.browser.family} {ua.browser.version_string}"
    device_info = f"{ua.os.family} {ua.os.version_string} on {ua.device.family}"
    
    # 3. Tra cứu IP
    ip_data = get_ip_info(user_ip)
    location_info = ip_data['location']
    proxy_status = "Có" if ip_data['is_proxy'] else "Không"

    # 4. In log ra console
    print("=" * 50)
    print(f"[{timestamp}] - NEW VISITOR LOGGED")
    print(f"IP: {user_ip} (Location: {location_info}, Proxy: {proxy_status})")
    print(f"User Agent: {browser_info} | {device_info}")
    print("=" * 50)

    # 5. Gửi thông báo Telegram (SỬA ĐỔI: Sử dụng \n thay cho <br> và loại bỏ ---)
    telegram_message = (
        f"🚨 <b>CẢNH BÁO: CÓ NGƯỜI VÀO WEB!</b> 🚨\n" # SỬ DỤNG \n
        f"⏰ <b>Thời Gian:</b> {timestamp}\n"
        f"🌐 <b>IP:</b> <code>{user_ip}</code>\n" 
        f"📍 <b>Vị Trí:</b> {location_info}\n"
        f"🛡️ <b>Dùng VPN/Proxy:</b> {proxy_status}\n"
        f"\n" # Dòng trống để tạo khoảng cách
        f"💻 <b>Trình Duyệt:</b> {browser_info}\n"
        f"📱 <b>Thiết Bị:</b> {device_info}\n"
        f"🔗 <b>URL Đầy Đủ:</b> {full_url}\n"
    )
    # Dùng threading để không làm chậm việc tải trang web
    threading.Thread(target=send_telegram_message, args=(telegram_message,)).start()

    
    # 6. Tải, XÁO TRỘN URL, và chuẩn bị Context
    image_urls = load_urls()
    
    # XÁO TRỘN URL NGẪU NHIÊN (Randomize)
    if image_urls:
        random.shuffle(image_urls)
    
    # Chuyển đổi danh sách Python thành chuỗi JSON an toàn cho template
    urls_json = json.dumps(image_urls) 
    
    context = {
        'urls_json': urls_json 
    }
    
    # 7. Render Template
    return render(request, 'mainapp/index.html', context)
