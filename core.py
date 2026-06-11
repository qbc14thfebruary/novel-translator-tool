import os
import ssl
import re
import time
import random
import json
import urllib3
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from curl_cffi import requests as curl_req

# Tắt kiểm tra chứng chỉ SSL trên toàn hệ thống để tránh lỗi mạng doanh nghiệp/nhà mạng chặn
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def load_selectors(url):
    """Phân tích domain từ URL để trả về bộ cấu hình Selector phù hợp từ file JSON"""
    config_file = "extractor_config.json"
    default_config = {
        "title_selector": "h1",
        "content_selectors": [".content p", "#content p", "div[class*='content'] p", "div[id*='content'] p"],
        "blacklist_selectors": [".ads", ".quangcao", "script", "style"]
    }
    
    if not os.path.exists(config_file):
        return default_config["title_selector"], default_config["content_selectors"], default_config["blacklist_selectors"]
        
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            config_data = json.load(f)
            
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.replace("www.", "")
        
        for site in config_data.get("sites", []):
            if site["domain"] in domain:
                return site["title_selector"], site["content_selectors"], site.get("blacklist_selectors", [])
                
        default = config_data.get("default", default_config)
        return default["title_selector"], default["content_selectors"], default.get("blacklist_selectors", [])
    except Exception as e:
        print(f"[WARN] Lỗi đọc file cấu hình: {e}. Sử dụng cấu hình mặc định.")
        return default_config["title_selector"], default_config["content_selectors"], default_config["blacklist_selectors"]

def get_content_p(url):
    """Cào văn bản thô, tự động xử lý loại bỏ phần tử thuộc danh sách đen (Blacklist)"""
    try:
        response = curl_req.get(url, impersonate="chrome", timeout=15, verify=False)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Đọc cấu hình động từ JSON dựa trên URL
        title_selector, content_selectors, blacklist_selectors = load_selectors(url)
        
        # 1. Trích xuất tiêu đề
        title = soup.select_one(title_selector)
        title_text = title.get_text().strip() if title else "Chương Tiếp Theo"
        
        # 2. Xóa bỏ (Decompose) toàn bộ các phần tử thuộc Blacklist quảng cáo/rác rưởi
        for black_selector in blacklist_selectors:
            for trash in soup.select(black_selector):
                trash.decompose()
        
        # 3. Trích xuất văn bản sạch từ nội dung chính
        paragraphs = []
        for selector in content_selectors:
            paragraphs = soup.select(selector)
            if paragraphs:
                break
                
        text_list = [p.get_text().strip() for p in paragraphs if p.get_text().strip()]
        return title_text, text_list
    except Exception as e:
        print(f"\n[ERROR] Không thể kết nối hoặc lấy dữ liệu từ URL: {e}")
        return "Error_Block", []

def google_translate_free(text, to_lang='vi'):
    """Gọi Endpoint API dịch tự do với Header giả lập Chrome"""
    try:
        url = "https://translate.googleapis.com/translate_a/single"
        params = {"client": "gtx", "sl": "auto", "tl": to_lang, "dt": "t", "q": text}
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*', 'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8'
        }
        response = curl_req.get(url, params=params, headers=headers, impersonate="chrome", timeout=15, verify=False)
        response.raise_for_status()
        return "".join([sentence[0] for sentence in response.json()[0] if sentence[0]])
    except Exception as e:
        return f"[Lỗi biên dịch dữ liệu: {e}]"

def auto_increment_url(url):
    """Tự động tăng số chương ở cuối URL"""
    match = re.search(r'(\d+)(\.html)?$', url)
    if match:
        current_num = int(match.group(1))
        return url[:match.start(1)] + str(current_num + 1) + url[match.end(1):]
    return None

def auto_decrement_url(url):
    """Tự động giảm số chương ở cuối URL"""
    match = re.search(r'(\d+)(\.html)?$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1)] + str(current_num - 1) + url[match.end(1):]
    return None

def split_and_translate(text_list, target_lang, sleep_time=1.2, progress_callback=None):
    """Phân tách khối dữ liệu dưới 1200 ký tự chống nghẽn dịch thuật"""
    chunks = []
    current_chunk = ""
    for para in text_list:
        if len(current_chunk) + len(para) < 1200:
            current_chunk += para + "\n\n"
        else:
            if current_chunk: chunks.append(current_chunk)
            current_chunk = para + "\n\n"
    if current_chunk: chunks.append(current_chunk)
    
    translated_parts = []
    total = len(chunks)
    for i, chunk in enumerate(chunks):
        if progress_callback:
            progress_callback(i + 1, total)
        translated_parts.append(google_translate_free(chunk, to_lang=target_lang))
        time.sleep(sleep_time)
    return "\n\n".join(translated_parts)

def translate_and_save(title, text_list, target_lang, chapter_num):
    """Hàm xử lý cho Terminal: Dịch tuần hoàn và ghi log phân tách ngôn ngữ"""
    if not text_list: return
    print(f"[PROCESSING] Đang tiến hành xử lý dịch: {title} ...")
    
    # FIX lỗi đặt tên biến đồng bộ tại đây
    translated_text = split_and_translate(text_list, target_lang, sleep_time=random.uniform(1.0, 2.0))
    output_file = f"plain_text_{target_lang.upper()}.txt"
    
    with open(output_file, "a", encoding="utf-8") as f:
        f.write("\n" + "█"*70 + "\n")
        f.write(f"📑 CHƯƠNG {chapter_num}: {title.upper()}\n")
        f.write("█"*70 + "\n")
        f.write(f"🔗 Đường dẫn xử lý hệ thống\n")
        f.write(f"⏱ Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("─"*70 + "\n")
        f.write(translated_text + "\n\n")  # Ghi biến đã đồng bộ hóa tên
        f.write("─"*70 + "\n")
        f.write(f"✅ Kết thúc chương {chapter_num}\n")
        f.write("█"*70 + "\n")
    print(f"[SUCCESS] Bản dịch đã ghi nhận thành công vào file: {output_file}\n")

if __name__ == "__main__":
    print("=== SYSTEM TERMINAL DATA STREAM PROCESSOR ===")
    print("\n[CHỌN NGÔN NGỮ ĐÍCH]:\n 1. Tiếng Việt (Mặc định)\n 2. Tiếng Anh")
    lang_choice = input("👉 Nhập lựa chọn (1 hoặc 2): ").strip()
    target_lang = 'en' if lang_choice == '2' else 'vi'
    current_url = ""
    
    while True:
        if not current_url:
            current_url = input("\n👉 Nhập đường dẫn URL nguồn: ").strip()
            if not current_url: continue

        print(f"\n[CONNECTING] Đang tải dữ liệu từ: {current_url}")
        title, raw_text = get_content_p(current_url)
        match = re.search(r'(\d+)', current_url)
        chapter_num = match.group(1) if match else "X"
        
        if raw_text:
            # FIX lỗi truyền thừa tham số tại đây (Chỉ truyền đúng 4 tham số như thiết kế của hàm)
            translate_and_save(title, raw_text, target_lang, chapter_num)
        else:
            print("❌ Không tìm thấy nội dung văn bản để dịch. Hãy kiểm tra cấu hình Selector rác.")
            
        # Tự tăng số URL lên 1 đơn vị
        next_url = auto_increment_url(current_url)
        
        print("\n[HÀNH ĐỘNG TIẾP THEO]:")
        if next_url:
            print(f" 1. Xử lý chương tiếp theo ({next_url.split('/')[-1]}) -> [Chỉ cần bấm ENTER]")
        else:
            print(" 1. Xử lý chương tiếp theo -> (Không tìm thấy số chương trong link để tự tăng)")
            
        print(" 2. Đổi sang đường dẫn URL truyện khác")
        print(" 3. Thoát chương trình")
        
        choice = input("👉 Nhập số lựa chọn của bạn (1, 2, 3): ").strip()
        
        if choice == "" or choice == "1":
            if next_url:
                current_url = next_url  
            else:
                print("❌ Không thể tự động chuyển chương. Vui lòng chọn số 2 để nhập link mới!")
                current_url = ""
        elif choice == "2":
            current_url = "" # Reset URL để vòng lặp yêu cầu nhập lại từ đầu
        elif choice == "3":
            print("👋 Đang đóng luồng xử lý hệ thống. Tạm biệt!")
            break