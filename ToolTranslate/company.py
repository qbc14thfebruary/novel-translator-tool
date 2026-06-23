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
    """Tự động giảm số chương ở cuối URL - Hỗ trợ cả URL có số ở giữa"""
    # Trường hợp URL dạng: https://twkan.com/txt/83218/49344404
    match = re.search(r'/(\d+)(\.html)?$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1) + 1] + str(current_num - 1) + url[match.end(1):]
    
    # Trường hợp URL dạng: https://ttks.tw/novel/chapters/.../117.html
    match = re.search(r'(\d+)(\.html)?$', url)
    if match:
        current_num = int(match.group(1))
        if current_num > 1:
            return url[:match.start(1)] + str(current_num - 1) + url[match.end(1):]
    return None

class CorporateDataProcessor:
    def __init__(self, root):
        self.root = root
        self.root.title("Enterprise Data Processor v3.0")
        self.root.geometry("1250x850")
        self.root.configure(bg="#f0f2f5")
        
        self.current_endpoint = ""
        self.current_header = ""
        self.current_data = []
        self.is_processing = False
        self.auto_export_flag = False
        self.chapter_counter = 0
        self.last_url = ""
        
        self.setup_ui()
        self.load_config_into_ui()
        
    def setup_ui(self):
        # Top Header Banner
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=55)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        header_frame.pack_propagate(False)
        tk.Label(header_frame, text="ENTERPRISE DATA PROCESSOR", font=("Segoe UI", 13, "bold"), fg="white", bg="#2c3e50").pack(side=tk.LEFT, padx=20, pady=15)
        
        main_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg="#dcdde1", bd=2, relief=tk.GROOVE)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # --- LEFT PANEL (PROCESSING WINDOW) ---
        left_container = tk.Frame(main_pane, bg="#f0f2f5")
        
        input_section = tk.LabelFrame(left_container, text="SOURCE DATA CONFIGURATION", font=("Segoe UI", 10, "bold"), fg="#2c3e50", bg="#f0f2f5")
        input_section.pack(fill=tk.X, pady=(0, 10))
        
        url_row = tk.Frame(input_section, bg="#f0f2f5")
        url_row.pack(fill=tk.X, padx=15, pady=12)
        tk.Label(url_row, text="URL Endpoint:", font=("Segoe UI", 10), bg="#f0f2f5", width=12, anchor=tk.W).pack(side=tk.LEFT)
        self.url_entry = tk.Entry(url_row, font=("Consolas", 10), bg="white")
        self.url_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        self.fetch_btn = tk.Button(url_row, text="Fetch Source", font=("Segoe UI", 9, "bold"), bg="#3498db", fg="white", command=self.fetch_data)
        self.fetch_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.fetch_btn, "#3498db")
        
        # Monitor Log Realtime Selector Status
        self.monitor_section = tk.LabelFrame(left_container, text="EXTRACTOR ENGINE MONITOR (DYNAMICS)", font=("Segoe UI", 9, "bold"), fg="#e74c3c", bg="#f0f2f5")
        self.monitor_section.pack(fill=tk.X, pady=(0, 10))
        self.lbl_monitor_info = tk.Label(self.monitor_section, text="Selector Active: Pending Discovery | Blacklist Status: System Idle", font=("Consolas", 9, "italic"), fg="#7f8c8d", bg="#f0f2f5", anchor=tk.W)
        self.lbl_monitor_info.pack(fill=tk.X, padx=15, pady=6)

        # Processing Params Area
        options_section = tk.LabelFrame(left_container, text="PROCESSING PARAMETERS", font=("Segoe UI", 10, "bold"), fg="#2c3e50", bg="#f0f2f5")
        options_section.pack(fill=tk.X, pady=(0, 10))
        opt_row = tk.Frame(options_section, bg="#f0f2f5")
        opt_row.pack(fill=tk.X, padx=15, pady=10)
        self.lang_var = tk.StringVar(value="vi")
        tk.Radiobutton(opt_row, text="Standard Mode (VI)", variable=self.lang_var, value="vi", bg="#f0f2f5").pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(opt_row, text="Extended Mode (EN)", variable=self.lang_var, value="en", bg="#f0f2f5").pack(side=tk.LEFT, padx=10)
        
        self.auto_export_var = tk.IntVar(value=1)
        self.auto_export_check = tk.Checkbutton(opt_row, text="Auto-export to log (Hide preview panel)", variable=self.auto_export_var, command=self.toggle_auto_export, bg="#f0f2f5")
        self.auto_export_check.pack(side=tk.RIGHT, padx=10)
        
        # Progress Tracking Component
        progress_frame = tk.Frame(left_container, bg="#f0f2f5")
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.progress_label = tk.Label(progress_frame, text="Idle", font=("Segoe UI", 8), fg="#7f8c8d", bg="#f0f2f5", width=12, anchor=tk.W)
        self.progress_label.pack(side=tk.RIGHT)
        
        # Operational Control Panel
        action_section = tk.Frame(left_container, bg="#f0f2f5")
        action_section.pack(fill=tk.X, pady=(0, 10))
        self.prev_btn = tk.Button(action_section, text="◀ Previous Record", bg="#95a5a6", fg="white", state=tk.DISABLED, command=self.previous_record)
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.prev_btn, "#95a5a6")
        
        self.next_btn = tk.Button(action_section, text="Next Record ▶", bg="#95a5a6", fg="white", state=tk.DISABLED, command=self.next_record)
        self.next_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.next_btn, "#95a5a6")
        
        self.process_btn = tk.Button(action_section, text="⚙ Process & Translate", bg="#e67e22", fg="white", state=tk.DISABLED, font=("Segoe UI", 9, "bold"), command=self.process_data)
        self.process_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.process_btn, "#e67e22")
        
        self.save_btn = tk.Button(action_section, text="💾 Commit to Log", bg="#27ae60", fg="white", state=tk.DISABLED, font=("Segoe UI", 9, "bold"), command=self.commit_to_log)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.save_btn, "#27ae60")
        
        self.reset_btn = tk.Button(action_section, text="↺ New Endpoint", bg="#7f8c8d", fg="white", command=self.reset_endpoint)
        self.reset_btn.pack(side=tk.LEFT, padx=5)
        self._setup_button_hover(self.reset_btn, "#7f8c8d")
        
        # Preview Text Boxes Layout
        self.preview_section = tk.LabelFrame(left_container, text="DATA PREVIEW PANEL", font=("Segoe UI", 10, "bold"), fg="#2c3e50", bg="#f0f2f5")
        self.preview_section.pack(fill=tk.BOTH, expand=True)
        self.header_label = tk.Label(self.preview_section, text="No data loaded", font=("Segoe UI", 11, "bold"), bg="#f0f2f5")
        self.header_label.pack(pady=6)
        
        split_frame = tk.Frame(self.preview_section, bg="#f0f2f5")
        split_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.source_display = scrolledtext.ScrolledText(split_frame, wrap=tk.WORD, font=("Consolas", 9))
        self.source_display.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.processed_display = scrolledtext.ScrolledText(split_frame, wrap=tk.WORD, font=("Consolas", 9))
        self.processed_display.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        split_frame.grid_columnconfigure(0, weight=1)
        split_frame.grid_columnconfigure(1, weight=1)
        split_frame.grid_rowconfigure(0, weight=1)
        
        main_pane.add(left_container, minsize=700)
        
        # --- RIGHT PANEL (CONFIGURATION PANEL) ---
        right_container = tk.Frame(main_pane, bg="#f0f2f5")
        config_section = tk.LabelFrame(right_container, text="EXTRACTOR CONFIGURATION EDITOR (JSON)", font=("Segoe UI", 10, "bold"), fg="#c0392b", bg="#f0f2f5")
        config_section.pack(fill=tk.BOTH, expand=True)
        
        config_btn_row = tk.Frame(config_section, bg="#f0f2f5")
        config_btn_row.pack(fill=tk.X, padx=10, pady=8)
        
        self.save_config_btn = tk.Button(config_btn_row, text="💾 Save Configuration", bg="#c0392b", fg="white", font=("Segoe UI", 9, "bold"), padx=10, command=self.save_config_from_ui)
        self.save_config_btn.pack(side=tk.LEFT)
        self._setup_button_hover(self.save_config_btn, "#c0392b")
        
        self.reload_config_btn = tk.Button(config_btn_row, text="🔄 Reload From File", bg="#7f8c8d", fg="white", font=("Segoe UI", 9), padx=10, command=self.load_config_into_ui)
        self.reload_config_btn.pack(side=tk.RIGHT)
        self._setup_button_hover(self.reload_config_btn, "#7f8c8d")
        
        self.config_text_area = scrolledtext.ScrolledText(config_section, wrap=tk.NONE, font=("Consolas", 10), bg="#2d3436", fg="#dfe6e9", insertbackground="white")
        self.config_text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        self.toggle_auto_export()
        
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
    
    def toggle_auto_export(self):
        self.auto_export_flag = (self.auto_export_var.get() == 1)
        self.preview_section.pack_forget() if self.auto_export_flag else self.preview_section.pack(fill=tk.BOTH, expand=True)
            
    def set_processing(self, processing):
        self.is_processing = processing
        state = tk.DISABLED if processing else tk.NORMAL
        
        self.fetch_btn.config(state=state)
        self.process_btn.config(state=state)
        self.save_btn.config(state=state)
        self.url_entry.config(state="readonly" if processing else "normal")
        
        if not processing:
            next_url = core.auto_increment_url(self.current_endpoint)
            prev_url = core.auto_decrement_url(self.current_endpoint)  # Dùng hàm từ core
            self.next_btn.config(state=tk.NORMAL if next_url else tk.DISABLED)
            self.prev_btn.config(state=tk.NORMAL if prev_url else tk.DISABLED)
        else:
            self.next_btn.config(state=tk.DISABLED)
            self.prev_btn.config(state=tk.DISABLED)
        
        self.root.config(cursor="watch" if processing else "")
            
    def fetch_data(self):
        url = self.url_entry.get().strip()
        if not url: return
        
        self.set_processing(True)
        self.current_endpoint = url
        self.processed_display.delete(1.0, tk.END) 
        self.source_display.delete(1.0, tk.END)
        self.progress_label.config(text="Fetching data...")
        threading.Thread(target=self._fetch_thread, daemon=True).start()
        
    def _fetch_thread(self):
        try:
            t_sel, c_sel, b_sel = core.load_selectors(self.current_endpoint)
            monitor_txt = f"🎯 Target Selectors: Title=[{t_sel}] | Contents={c_sel} | Cleaned Blacklist Count={len(b_sel)}"
            self.root.after(0, lambda: self.lbl_monitor_info.config(text=monitor_txt, fg="#16a085"))
            
            self.current_header, self.current_data = core.get_content_p(self.current_endpoint)
            self.root.after(0, self._update_display)
            
            if self.auto_export_flag and self.current_data:
                self.root.after(0, self.process_data)
            else:
                self.root.after(0, self.set_processing, False)
        except Exception as e:
            self.root.after(0, self.set_processing, False)
            self.root.after(0, lambda: self.progress_label.config(text="Fetch failed!"))
            
    def _update_display(self):
        self.header_label.config(text=f"Stream Block Content Status: DATA_RAW_LEN_{len(self.current_data)}")
        if not self.auto_export_flag:
            self.source_display.delete(1.0, tk.END)
            self.source_display.insert(1.0, "\n\n".join(self.current_data))
            
    def process_data(self):
        self.set_processing(True)
        self.progress_label.config(text="Processing...")
        
        raw_text_from_ui = self.source_display.get(1.0, tk.END).strip()
        
        if not raw_text_from_ui:
            data_to_translate = self.current_data
        else:
            data_to_translate = [p.strip() for p in raw_text_from_ui.split("\n\n") if p.strip()]

        if not data_to_translate:
            self.set_processing(False)
            self.progress_label.config(text="No text to translate.")
            return

        threading.Thread(target=self._process_thread, args=(data_to_translate,), daemon=True).start()
        
    def _process_thread(self, data_to_translate):
        try:
            target_lang = self.lang_var.get()
            translated_text = core.split_and_translate(
                data_to_translate, target_lang, sleep_time=1.5,
                progress_callback=lambda c, t: self.root.after(0, self.update_progress, c, t)
            )
            
            if not self.auto_export_flag:
                self.root.after(0, lambda: self.processed_display.delete(1.0, tk.END))
                self.root.after(0, lambda: self.processed_display.insert(1.0, translated_text))
                self.root.after(0, lambda: self.progress_label.config(text="Done! Ready to commit."))
                self.root.after(0, self.set_processing, False)
            else:
                self.root.after(0, self._commit_to_log_auto, translated_text)
        except Exception as e:
            self.root.after(0, self.set_processing, False)
            
    def _commit_to_log_auto(self, translated_text):
        if not self.current_header or not translated_text:
            self.set_processing(False)
            return
        try:
            target_lang = self.lang_var.get()
            self.chapter_counter += 1
            output_file = f"data_prod_{target_lang.upper()}.log"
            
            # Lấy số chương từ URL
            match = re.search(r'/(\d+)(\.html)?$', self.current_endpoint)
            if not match:
                match = re.search(r'(\d+)(\.html)?$', self.current_endpoint)
            block_id = match.group(1) if match else str(self.chapter_counter)
            
            with open(output_file, "a", encoding="utf-8") as f:
                f.write("\n" + "█"*70 + "\n")
                f.write(f"📑 CHƯƠNG {block_id}: {self.current_header.upper()}\n")
                f.write("█"*70 + "\n")
                f.write(f"🔗 Đường dẫn: {self.current_endpoint}\n")
                f.write(f"⏱ Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("─"*70 + "\n\n")
                f.write(translated_text + "\n\n")
                f.write("─"*70 + "\n")
                f.write(f"✅ Kết thúc chương {block_id}\n")
                f.write("█"*70 + "\n")
            
            self.progress_label.config(text=f"Đã lưu thành công CHƯƠNG {block_id}")
            messagebox.showinfo("Thành Công", f"Đã lưu xong CHƯƠNG {block_id}\nFile: {output_file}")
            
        except Exception as e:
            self.progress_label.config(text="Lỗi tự động lưu!")
        finally:
            self.set_processing(False)

    def commit_to_log(self):
        try:
            target_lang = self.lang_var.get()
            self.chapter_counter += 1
            output_file = f"sys_session_data_prod_{target_lang.upper()}.log"
            content_to_save = self.processed_display.get(1.0, tk.END).strip()
            
            if not content_to_save:
                messagebox.showwarning("Cảnh báo", "Ô hiển thị trống!")
                return
                
            match = re.search(r'/(\d+)(\.html)?$', self.current_endpoint)
            if not match:
                match = re.search(r'(\d+)(\.html)?$', self.current_endpoint)
            block_id = match.group(1) if match else str(self.chapter_counter)
            
            with open(output_file, "a", encoding="utf-8") as f:
                f.write(f"\n📑 CHƯƠNG {block_id}: {self.current_header.upper()}\n" + "─"*30 + "\n" + content_to_save + "\n\n")
            
            messagebox.showinfo("Thành Công", f"Đã lưu CHƯƠNG {block_id} vào file:\n{output_file}")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu: {e}")
            
    def update_progress(self, current, total):
        self.progress['maximum'] = total
        self.progress['value'] = current
        self.progress_label.config(text=f"{current}/{total} blocks")

    def next_record(self):
        next_url = core.auto_increment_url(self.current_endpoint)
        if next_url:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, next_url)
            self.fetch_data()
            
    def previous_record(self):
        prev_url = core.auto_decrement_url(self.current_endpoint) # Đảm bảo gọi từ core
        if prev_url:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, prev_url)
            self.fetch_data()

    def reset_endpoint(self):
        self.url_entry.delete(0, tk.END)
        self.source_display.delete(1.0, tk.END)
        self.processed_display.delete(1.0, tk.END)
        self.current_endpoint = self.current_header = ""
        self.current_data = []
        self.chapter_counter = 0
        self.lbl_monitor_info.config(text="Selector Active: Pending Discovery | Blacklist Status: System Idle", fg="#7f8c8d")
        self.set_processing(False)

    def load_config_into_ui(self):
        config_path = "extractor_config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.config_text_area.delete(1.0, tk.END)
                self.config_text_area.insert(1.0, content)
            except Exception as e:
                messagebox.showerror("Error", f"Không thể đọc file config: {e}")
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
            messagebox.showinfo("Success", "Cấu hình phân tích cấu trúc DOM lưu trữ thành công!")
        except json.JSONDecodeError as err:
            messagebox.showerror("JSON Syntax Error", f"Cấu trúc dữ liệu JSON lỗi cú pháp nghiêm trọng:\n{err}")

if __name__ == "__main__":
    root = tk.Tk()
    app = CorporateDataProcessor(root)
    root.mainloop()