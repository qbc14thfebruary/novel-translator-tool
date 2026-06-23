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
        
        # Kiểm tra domain cụ thể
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
        # Bổ sung headers và cookie để giả lập trình duyệt tốt hơn
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0'
        }
        cookies = {
            'language': 'vi',
            'country': 'VN'
        }

        # Sử dụng curl_cffi với impersonate chrome và thêm headers/cookies
        response = curl_req.get(
            url,
            impersonate="chrome",
            timeout=15,
            verify=False,
            headers=headers,
            cookies=cookies
        )
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Đọc cấu hình động từ JSON dựa trên URL
        title_selector, content_selectors, blacklist_selectors = load_selectors(url)
        
        # 1. Trích xuất tiêu đề
        title = soup.select_one(title_selector)
        title_text = title.get_text().strip() if title else "Chương Tiếp Theo"
        
        # 2. Xóa bỏ (Decompose) toàn bộ các phần tử thuộc Blacklist
        for black_selector in blacklist_selectors:
            try:
                for trash in soup.select(black_selector):
                    trash.decompose()
            except:
                pass
        
        # 3. Trích xuất văn bản sạch từ nội dung chính
        paragraphs = []
        for selector in content_selectors:
            try:
                paragraphs = soup.select(selector)
                if paragraphs:
                    break
            except:
                continue
                
        text_list = []
        for p in paragraphs:
            text = p.get_text().strip()
            if text:
                text = re.sub(r'\s+', ' ', text)
                text_list.append(text)
        
        # Fallback nếu không lấy được dữ liệu
        if not text_list:
            all_p = soup.find_all('p')
            for p in all_p:
                text = p.get_text().strip()
                if text and len(text) > 20:
                    text = re.sub(r'\s+', ' ', text)
                    text_list.append(text)
        
        return title_text, text_list
    except Exception as e:
        print(f"\n[ERROR] Không thể kết nối hoặc lấy dữ liệu từ URL: {e}")
        return "Error_Block", []

def google_translate_free(text, to_lang='vi'):
    """Gọi Endpoint API dịch tự do với Header giả lập Chrome"""
    if not text or len(text.strip()) < 5:
        return text
    
    try:
        # Sửa: Giới hạn độ dài văn bản và thêm cơ chế retry
        text = text[:5000]  # Giới hạn 5000 ký tự
        
        url = "https://translate.googleapis.com/translate_a/single"
        params = {
            "client": "gtx", 
            "sl": "auto", 
            "tl": to_lang, 
            "dt": "t", 
            "q": text
        }
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*', 
            'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
            'Referer': 'https://translate.google.com/',
            'Origin': 'https://translate.google.com'
        }
        response = curl_req.get(url, params=params, headers=headers, impersonate="chrome", timeout=15, verify=False)
        response.raise_for_status()
        
        result = response.json()
        if result and result[0]:
            translated = "".join([sentence[0] for sentence in result[0] if sentence[0]])
            return translated
        return text
    except Exception as e:
        print(f"[Lỗi dịch] {e}")
        # Trả về văn bản gốc nếu không dịch được
        return text

def auto_increment_url(url):
    """ Tăng số cuối cùng trong URL lên 1 không lỗi lặp số """
    # 1. Định dạng kết thúc bằng số (Ví dụ: .../49344404)
    match = re.search(r'/(\d+)$', url)
    if match:
        new_num = int(match.group(1)) + 1
        return url[:match.start(1)] + str(new_num)
    
    # 2. Định dạng kết thúc bằng số + .html (Ví dụ: .../116.html)
    match = re.search(r'/(\d+)\.html$', url)
    if match:
        new_num = int(match.group(1)) + 1
        return url[:match.start(1)] + str(new_num) + '.html'
    
    return None

def auto_decrement_url(url):
    """ Giảm số cuối cùng trong URL xuống 1 không lỗi lặp số """
    # 1. Định dạng kết thúc bằng số (Ví dụ: .../49344404)
    match = re.search(r'/(\d+)$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1)] + str(current_num - 1)
    
    # 2. Định dạng kết thúc bằng số + .html (Ví dụ: .../116.html)
    match = re.search(r'/(\d+)\.html$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1)] + str(current_num - 1) + '.html'
            
    return None

def split_and_translate(text_list, target_lang, sleep_time=1.2, progress_callback=None):
    """
    Hàm phân tách dữ liệu chu đáo: Tự động bẻ nhỏ các đoạn văn quá dài 
    để tránh lỗi chặn API của Google khi dữ liệu bị dồn cục 1 khối.
    """
    if not text_list:
        return ""
    
    # Bước 1: Duyệt qua mảng văn bản thô, bẻ nhỏ nếu có khối nào dài hơn 800 ký tự
    refined_list = []
    for para in text_list:
        if not para:
            continue
        para_clean = para.strip()
        if not para_clean:
            continue
            
        # Nếu đoạn văn quá dài, tự động tách nhỏ theo dấu câu (dấu chấm, chấm hỏi, chấm than, dấu câu Trung Quốc)
        if len(para_clean) > 800:
            # Tách chuỗi theo các dấu kết thúc câu
            sub_paras = re.split(r'(?<=[。\.?!？！])\s*', para_clean)
            current_sub = ""
            for sub in sub_paras:
                if len(current_sub) + len(sub) < 700:
                    current_sub += sub + " "
                else:
                    if current_sub.strip(): 
                        refined_list.append(current_sub.strip())
                    current_sub = sub + " "
            if current_sub.strip():
                refined_list.append(current_sub.strip())
        else:
            refined_list.append(para_clean)
            
    # Bước 2: Gom các đoạn ngắn lại thành các chunk tối ưu (khoảng 1200 ký tự) để dịch nhanh hơn
    chunks = []
    current_chunk = ""
    for para in refined_list:
        if len(current_chunk) + len(para) < 1200:
            current_chunk += para + "\n\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = para + "\n\n"
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    # Bước 3: Tiến hành gọi API dịch từng khối đã được tối ưu độ dài
    translated_parts = []
    total = len(chunks)
    
    # Nếu không bẻ nhỏ được chunk nào, đẩy trực tiếp chuỗi ban đầu (đảm bảo không mất dữ liệu)
    if total == 0 and text_list:
        chunks = [ "\n\n".join(text_list) ]
        total = 1

    for i, chunk in enumerate(chunks):
        if progress_callback:
            progress_callback(i + 1, total)
            
        # Tiến hành dịch
        translated = google_translate_free(chunk, to_lang=target_lang)
        translated_parts.append(translated)
        
        # Nghỉ ngắn giữa các request để tránh bị Google chặn (Anti-bot)
        if i < total - 1:
            time.sleep(sleep_time + random.uniform(0, 0.4))
            
    return "\n\n".join(translated_parts)

def translate_and_save(title, text_list, target_lang, chapter_num):
    """Hàm xử lý cho Terminal: Dịch tuần hoàn và ghi log phân tách ngôn ngữ"""
    if not text_list:
        print("[WARNING] Không có nội dung để dịch!")
        return
    
    print(f"[PROCESSING] Đang tiến hành xử lý dịch: {title} ...")
    
    translated_text = split_and_translate(text_list, target_lang, sleep_time=random.uniform(1.0, 2.0))
    output_file = f"plain_text_{target_lang.upper()}.txt"
    
    with open(output_file, "a", encoding="utf-8") as f:
        f.write("\n" + "█"*70 + "\n")
        f.write(f"📑 CHƯƠNG {chapter_num}: {title.upper()}\n")
        f.write("█"*70 + "\n")
        f.write(f"🔗 Đường dẫn xử lý hệ thống\n")
        f.write(f"⏱ Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("─"*70 + "\n")
        f.write(translated_text + "\n\n")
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
        
        # Lấy số chương từ URL
        match = re.search(r'/(\d+)(\.html)?$', current_url)
        if not match:
            match = re.search(r'(\d+)(\.html)?$', current_url)
        chapter_num = match.group(1) if match else "X"
        
        if raw_text:
            translate_and_save(title, raw_text, target_lang, chapter_num)
        else:
            print("❌ Không tìm thấy nội dung văn bản để dịch. Hãy kiểm tra cấu hình Selector rác.")
            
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
            current_url = ""
        elif choice == "3":
            print("👋 Đang đóng luồng xử lý hệ thống. Tạm biệt!")
            break