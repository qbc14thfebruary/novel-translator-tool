import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import threading
import os
import sys
import re
import time
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import core

def auto_decrement_url(url):
    match = re.search(r'(\d+)(\.html)?$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1)] + str(current_num - 1) + url[match.end(1):]
    return None

class LocalNovelProcessor:
    def __init__(self, root):
        self.root = root
        self.root.title("Hệ Thống Dịch Truyện Offline Cá Nhân v3.0")
        self.root.geometry("1250x850")
        self.root.configure(bg="#f5f6fa")
        
        self.current_endpoint = ""
        self.current_header = ""
        self.current_data = []
        self.chapter_counter = 0
        self.auto_mode = 0  # 0: None, 1: Auto translate, 2: Auto translate + save
        
        self.setup_ui()
        self.load_config_into_ui()
        
    def setup_ui(self):
        # Top Header Area
        header_frame = tk.Frame(self.root, bg="#2f3640", height=55)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        header_frame.pack_propagate(False)
        tk.Label(header_frame, text="TOOL DỊCH TRUYỆN MÔI TRƯỜNG LOCAL", font=("Segoe UI", 12, "bold"), fg="white", bg="#2f3640").pack(side=tk.LEFT, padx=20, pady=15)
        
        main_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg="#dcdde1", bd=2, relief=tk.GROOVE)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # --- LEFT CONTAINER: ENDPOINT & PROCESSING ---
        left_container = tk.Frame(main_pane, bg="#f5f6fa")
        
        input_section = tk.LabelFrame(left_container, text="CẤU HÌNH ĐƯỜNG DẪN TRUYỆN", font=("Segoe UI", 10, "bold"), bg="#f5f6fa")
        input_section.pack(fill=tk.X, pady=(0, 10))
        
        url_row = tk.Frame(input_section, bg="#f5f6fa")
        url_row.pack(fill=tk.X, padx=15, pady=12)
        tk.Label(url_row, text="Đường dẫn URL:", font=("Segoe UI", 10), bg="#f5f6fa").pack(side=tk.LEFT)
        self.url_entry = tk.Entry(url_row, font=("Consolas", 10), bg="white")
        self.url_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        self.fetch_btn = tk.Button(url_row, text="Tải Dữ Liệu", font=("Segoe UI", 9, "bold"), bg="#0984e3", fg="white", command=self.fetch_data)
        self.fetch_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.fetch_btn, "#0984e3")
        
        mode_row = tk.Frame(input_section, bg="#f5f6fa")
        mode_row.pack(fill=tk.X, padx=15, pady=(0, 10))
        self.lang_var = tk.StringVar(value="vi")
        tk.Radiobutton(mode_row, text="Dịch sang Tiếng Việt", variable=self.lang_var, value="vi", bg="#f5f6fa").pack(side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(mode_row, text="Dịch sang Tiếng Anh", variable=self.lang_var, value="en", bg="#f5f6fa").pack(side=tk.LEFT, padx=(0, 15))
        
        tk.Label(mode_row, text="Chế độ xử lý:", font=("Segoe UI", 9), bg="#f5f6fa").pack(side=tk.LEFT, padx=(0, 10))
        self.mode_var = tk.StringVar(value="0")
        self.mode_combo = ttk.Combobox(mode_row, textvariable=self.mode_var, values=["0: Mặc định", "1: Tự động dịch", "2: Tự động dịch + Lưu"], state="readonly", width=25, font=("Segoe UI", 9))
        self.mode_combo.pack(side=tk.LEFT)
        self.mode_combo.set("0: Mặc định")
        
        progress_frame = tk.Frame(left_container, bg="#f5f6fa")
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.progress_label = tk.Label(progress_frame, text="Sẵn sàng", font=("Segoe UI", 9), bg="#f5f6fa")
        self.progress_label.pack(side=tk.RIGHT)
        
        # ACTION BUTTONS
        action_section = tk.Frame(left_container, bg="#f5f6fa")
        action_section.pack(fill=tk.X, pady=(0, 10))
        self.prev_btn = tk.Button(action_section, text="◀ Chương Trước", bg="#718093", fg="white", command=self.previous_record)
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.prev_btn, "#718093")
        
        self.next_btn = tk.Button(action_section, text="Chương Tiếp ▶", bg="#718093", fg="white", command=self.next_record)
        self.next_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.next_btn, "#718093")
        
        # 1. Nút dịch nội dung đã chỉnh sửa riêng biệt
        self.translate_btn = tk.Button(action_section, text="🚀 Tiến Hành Dịch", bg="#e67e22", fg="white", font=("Segoe UI", 9, "bold"), command=self.process_data)
        self.translate_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.translate_btn, "#e67e22")
        
        # 2. Nút ghi tệp lưu trữ dữ liệu
        self.save_btn = tk.Button(action_section, text="💾 Chỉ Lưu Bản Dịch", bg="#4cd137", fg="white", font=("Segoe UI", 9, "bold"), command=self.save_processed_data)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.save_btn, "#4cd137")
        
        self.preview_section = tk.LabelFrame(left_container, text="KHU VỰC HIỂN THỊ NỘI DUNG TRUYỆN (ĐÃ LỌC SẠCH AD)", font=("Segoe UI", 10, "bold"), bg="#f5f6fa")
        self.preview_section.pack(fill=tk.BOTH, expand=True)
        self.header_label = tk.Label(self.preview_section, text="Chưa có truyện nào được tải", font=("Segoe UI", 11, "bold"), bg="#f5f6fa")
        self.header_label.pack(pady=6)
        
        split_frame = tk.Frame(self.preview_section, bg="#f5f6fa")
        split_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.source_display = scrolledtext.ScrolledText(split_frame, wrap=tk.WORD, font=("Consolas", 10))
        self.source_display.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.processed_display = scrolledtext.ScrolledText(split_frame, wrap=tk.WORD, font=("Consolas", 10))
        self.processed_display.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        split_frame.grid_columnconfigure(0, weight=1)
        split_frame.grid_columnconfigure(1, weight=1)
        split_frame.grid_rowconfigure(0, weight=1)
        
        main_pane.add(left_container, minsize=720)
        
        # --- RIGHT CONTAINER: CONFIGURATION MANAGER ---
        right_container = tk.Frame(main_pane, bg="#f5f6fa")
        config_section = tk.LabelFrame(right_container, text="CẤU HÌNH TRANG WEB CÀO TRUYỆN (JSON)", font=("Segoe UI", 10, "bold"), fg="#2f3640", bg="#f5f6fa")
        config_section.pack(fill=tk.BOTH, expand=True)
        
        config_btn_row = tk.Frame(config_section, bg="#f5f6fa")
        config_btn_row.pack(fill=tk.X, padx=10, pady=8)
        
        self.save_config_btn = tk.Button(config_btn_row, text="💾 Lưu Cấu Hiện Tại", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), padx=10, command=self.save_config_from_ui)
        self.save_config_btn.pack(side=tk.LEFT)
        self._setup_button_hover(self.save_config_btn, "#27ae60")
        
        self.reload_config_btn = tk.Button(config_btn_row, text="🔄 Tải Lại", bg="#7f8c8d", fg="white", font=("Segoe UI", 9), padx=10, command=self.load_config_into_ui)
        self.reload_config_btn.pack(side=tk.RIGHT)
        self._setup_button_hover(self.reload_config_btn, "#7f8c8d")
        
        self.config_text_area = scrolledtext.ScrolledText(config_section, wrap=tk.NONE, font=("Consolas", 10), bg="#2f3640", fg="#f5f6fa", insertbackground="white")
        self.config_text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        main_pane.add(right_container, minsize=480)

    def _lighten_color(self, hex_color, factor=1.3):
        """Làm sáng một màu hex"""
        hex_color = hex_color.lstrip('#')
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(min(255, int(x * factor)) for x in rgb)
        return '#{:02x}{:02x}{:02x}'.format(*rgb)
    
    def _setup_button_hover(self, button, original_color):
        """Thêm hiệu ứng hover (đổi màu + hand cursor) cho nút"""
        lighter_color = self._lighten_color(original_color)
        
        def on_enter(event):
            if button.cget('state') != tk.DISABLED:
                button.config(bg=lighter_color, cursor="hand2")
        
        def on_leave(event):
            button.config(bg=original_color, cursor="arrow")
        
        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)

    def fetch_data(self):
        url = self.url_entry.get().strip()
        if not url: return
        self.current_endpoint = url
        self.progress_label.config(text="Đang tải dữ liệu nguồn...")
        self.processed_display.delete(1.0, tk.END) 
        self.source_display.delete(1.0, tk.END)
        threading.Thread(target=self._fetch_thread, daemon=True).start()
        
    def _fetch_thread(self):
        try:
            self.current_header, self.current_data = core.get_content_p(self.current_endpoint)
            self.root.after(0, self._update_display)
        except Exception as e:
            self.root.after(0, lambda: self.progress_label.config(text=f"Lỗi tải: {e}"))
            
    def _update_display(self):
        self.header_label.config(text=f"📖 {self.current_header}")
        self.source_display.delete(1.0, tk.END)
        self.source_display.insert(1.0, "\n\n".join(self.current_data))
        self.progress_label.config(text="Tải xong! Sẵn sàng dịch.")
        
    def process_data(self):
        """HÀM DỊCH: Đọc trực tiếp dữ liệu từ ô text bên trái để đem đi dịch ngầm"""
        self.progress_label.config(text="Đang xử lý dịch trực tuyến...")
        
        raw_text_from_ui = self.source_display.get(1.0, tk.END).strip()
        if not raw_text_from_ui:
            data_to_translate = self.current_data
        else:
            # Chia nhỏ theo block phân tách bởi 2 dấu xuống dòng (\n\n) như lúc hiển thị
            data_to_translate = [p.strip() for p in raw_text_from_ui.split("\n\n") if p.strip()]
            
        if not data_to_translate:
            self.progress_label.config(text="Không có văn bản để tiến hành dịch.")
            return
            
        threading.Thread(target=self._process_thread, args=(data_to_translate,), daemon=True).start()
        
    def _process_thread(self, data_to_translate):
        try:
            target_lang = self.lang_var.get()
            translated_text = core.split_and_translate(
                data_to_translate, target_lang, sleep_time=1.0,
                progress_callback=lambda c, t: self.root.after(0, self.update_progress, c, t)
            )
            self.root.after(0, self._update_translation_display, translated_text)
        except Exception as e:
            self.root.after(0, lambda: self.progress_label.config(text=f"Lỗi dịch: {e}"))

    def _update_translation_display(self, translated_text):
        self.processed_display.delete(1.0, tk.END)
        self.processed_display.insert(1.0, translated_text)
        self.progress_label.config(text="Dịch hoàn tất! Hãy nhấn Lưu bản dịch.")
        
    def save_processed_data(self):
        try:
            target_lang = self.lang_var.get()
            self.chapter_counter += 1
            current_translated_content = self.processed_display.get(1.0, tk.END).strip()
            
            if not current_translated_content:
                messagebox.showwarning("Cảnh Báo", "Bản dịch rỗng!")
                return
            
            title_file = self.current_header if self.current_header else f"Chuong_{self.chapter_counter}"
            clean_title = re.sub(r'[\\/*?:"<>|]', "", title_file).strip()
            output_file = f"{clean_title} - BanDich.txt"
            
            match = re.search(r'(\d+)', self.current_endpoint)
            chapter_num = match.group(1) if match else str(self.chapter_counter)
            
            with open(output_file, "a", encoding="utf-8") as f:
                f.write(f"\n📑 CHƯƠNG {chapter_num}: {title_file.upper()}\n")
                f.write("─"*50 + "\n")
                f.write(current_translated_content + "\n\n")
            
            # CẬP NHẬT: Thông báo thành công kèm tên file
            messagebox.showinfo("Thành Công", f"Đã lưu thành công CHƯƠNG {chapter_num}\nFile: {output_file}")
            
        except Exception as e:
            messagebox.showerror("Lỗi Lưu File", f"Không thể lưu: {e}")
            
    def update_progress(self, current, total):
        self.progress['maximum'] = total
        self.progress['value'] = current
        self.progress_label.config(text=f"Đang dịch: {current}/{total} khối")

    def next_record(self):
        next_url = core.auto_increment_url(self.current_endpoint)
        if next_url:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, next_url)
            self.fetch_data()
            
    def previous_record(self):
        prev_url = auto_decrement_url(self.current_endpoint)
        if prev_url:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, prev_url)
            self.fetch_data()

    def load_config_into_ui(self):
        config_path = "extractor_config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.config_text_area.delete(1.0, tk.END)
                self.config_text_area.insert(1.0, content)
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")
        else:
            self.config_text_area.delete(1.0, tk.END)
            self.config_text_area.insert(1.0, "{\n  \"default\": {\n    \"title_selector\": \"h1\",\n    \"content_selectors\": [\".content p\"],\n    \"blacklist_selectors\": []\n  },\n  \"sites\": []\n}")

    def save_config_from_ui(self):
        config_path = "extractor_config.json"
        raw_content = self.config_text_area.get(1.0, tk.END).strip()
        try:
            parsed_json = json.loads(raw_content)
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(parsed_json, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Thành Công", "Đã cập nhật file cấu hình hệ thống!")
        except json.JSONDecodeError as err:
            messagebox.showerror("Lỗi Cú Pháp JSON", f"Dữ liệu nhập vào sai định dạng cấu trúc JSON:\n{err}")

if __name__ == "__main__":
    root = tk.Tk()
    app = LocalNovelProcessor(root)
    root.mainloop()