import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import os
from file_comparison_agent import FileComparisonAgent
from ai_agent_factory.llms.base_llm_openai import OpenAILLM
from config import config_manager


class FileComparisonGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("文件比较Agent")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 初始化变量
        self.folder1_path = tk.StringVar()
        self.folder2_path = tk.StringVar()
        self.api_key = tk.StringVar()
        self.base_url = tk.StringVar()
        self.model_name = tk.StringVar()
        self.remember_config = tk.BooleanVar(value=True)  # 记住配置选项
        self.agent = None
        self.last_update_folder = None
        
        self.setup_ui()
        self.load_saved_config()
        
    def setup_ui(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置权重使窗口可调整大小
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
        # API配置区域
        api_frame = ttk.LabelFrame(main_frame, text="API配置", padding="10")
        api_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        api_frame.columnconfigure(1, weight=1)
        
        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key, show="*")
        api_key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Label(api_frame, text="Base URL:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(api_frame, textvariable=self.base_url).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5, 0))
        
        ttk.Label(api_frame, text="模型:").grid(row=2, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(api_frame, textvariable=self.model_name).grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 记住配置选项
        remember_frame = ttk.Frame(api_frame)
        remember_frame.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        ttk.Checkbutton(remember_frame, text="记住配置", variable=self.remember_config).pack(side=tk.LEFT)
        ttk.Button(remember_frame, text="清除保存的配置", command=self.clear_saved_config).pack(side=tk.LEFT, padx=(10, 0))
        
        # 文件夹选择区域
        folder_frame = ttk.LabelFrame(main_frame, text="文件夹选择", padding="10")
        folder_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        folder_frame.columnconfigure(1, weight=1)
        
        ttk.Label(folder_frame, text="文件夹1:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(folder_frame, textvariable=self.folder1_path).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 10))
        ttk.Button(folder_frame, text="浏览", command=self.browse_folder1).grid(row=0, column=2)
        
        ttk.Label(folder_frame, text="文件夹2:").grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        ttk.Entry(folder_frame, textvariable=self.folder2_path).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 10), pady=(10, 0))
        ttk.Button(folder_frame, text="浏览", command=self.browse_folder2).grid(row=1, column=2, pady=(10, 0))
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=3, pady=(0, 10))
        
        self.compare_button = ttk.Button(button_frame, text="开始比较", command=self.start_comparison)
        self.compare_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.open_update_folder_button = ttk.Button(button_frame, text="打开更新文件夹", command=self.open_update_folder, state=tk.DISABLED)
        self.open_update_folder_button.pack(side=tk.LEFT)
        
        self.clear_button = ttk.Button(button_frame, text="清空", command=self.clear_output)
        self.clear_button.pack(side=tk.LEFT, padx=(10, 0))
        
        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 输出区域
        output_frame = ttk.LabelFrame(main_frame, text="分析结果", padding="10")
        output_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        
        self.output_text = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD, font=("Consolas", 10))
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
    def load_saved_config(self):
        """加载保存的配置"""
        # 加载API配置
        self.api_key.set(config_manager.get("api_key", ""))
        self.base_url.set(config_manager.get("base_url", "https://api.openai.com/v1"))
        self.model_name.set(config_manager.get("model_name", "gpt-4o-mini"))
        
        # 加载文件夹路径
        self.folder1_path.set(config_manager.get("folder1_path", ""))
        self.folder2_path.set(config_manager.get("folder2_path", ""))
        
        # 加载记住选项状态
        self.remember_config.set(config_manager.get("remember_config", True))
        
    def save_current_config(self):
        """保存当前配置"""
        if self.remember_config.get():
            # 保存API配置
            config_manager.update(
                api_key=self.api_key.get(),
                base_url=self.base_url.get(),
                model_name=self.model_name.get(),
                folder1_path=self.folder1_path.get(),
                folder2_path=self.folder2_path.get(),
                remember_config=self.remember_config.get()
            )
        
        config_manager.save()
        
    def clear_saved_config(self):
        """清除保存的配置"""
        if messagebox.askyesno("确认", "确定要清除所有保存的配置吗？这将删除API密钥、URL、模型设置和文件夹路径。"):
            config_manager.clear()
            self.api_key.set("")
            self.base_url.set("https://api.openai.com/v1")
            self.model_name.set("gpt-4o-mini")
            self.folder1_path.set("")
            self.folder2_path.set("")
            messagebox.showinfo("成功", "配置已清除")
        
    def browse_folder1(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder1_path.set(folder)
            
    def browse_folder2(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder2_path.set(folder)
            
    def validate_inputs(self):
        if not self.api_key.get().strip():
            messagebox.showerror("错误", "请输入API Key")
            return False
            
        if not self.folder1_path.get().strip():
            messagebox.showerror("错误", "请选择文件夹1")
            return False
            
        if not self.folder2_path.get().strip():
            messagebox.showerror("错误", "请选择文件夹2")
            return False
            
        if not os.path.exists(self.folder1_path.get()):
            messagebox.showerror("错误", "文件夹1路径不存在")
            return False
            
        if not os.path.exists(self.folder2_path.get()):
            messagebox.showerror("错误", "文件夹2路径不存在")
            return False
            
        return True
        
    def initialize_agent(self):
        try:
            llm = OpenAILLM(
                api_key=self.api_key.get().strip(),
                base_url=self.base_url.get().strip(),
                model_name=self.model_name.get().strip()
            )
            self.agent = FileComparisonAgent(llm)
            return True
        except Exception as e:
            messagebox.showerror("错误", f"初始化Agent失败: {str(e)}")
            return False
            
    def start_comparison(self):
        if not self.validate_inputs():
            return
            
        if not self.initialize_agent():
            return
            
        # 保存当前配置
        self.save_current_config()
            
        # 禁用按钮，显示进度条
        self.compare_button.config(state=tk.DISABLED)
        self.open_update_folder_button.config(state=tk.DISABLED)
        self.progress.start()
        self.status_var.set("正在分析文件差异...")
        self.output_text.delete(1.0, tk.END)
        
        # 在新线程中执行比较
        thread = threading.Thread(target=self.run_comparison, daemon=True)
        thread.start()
        
    def run_comparison(self):
        try:
            folder1 = self.folder1_path.get()
            folder2 = self.folder2_path.get()
            
            # 显示初始状态
            self.root.after(0, self.update_output_initial, folder1, folder2)
            
            # 生成AI分析报告（内部使用FileSummaryAgent）
            self.status_var.set("正在使用大模型分析文件变更...")
            report = self.agent.process_file_comparison_request(folder1, folder2)
            
            # 更新UI显示完整报告
            self.root.after(0, self.update_output_with_report, report)
            
        except Exception as e:
            error_msg = f"比较过程中发生错误: {str(e)}"
            self.root.after(0, self.show_error, error_msg)
        finally:
            self.root.after(0, self.finish_comparison)
            
    def update_output_initial(self, folder1, folder2):
        self.output_text.insert(tk.END, f"正在比较文件夹:\n- {folder1}\n- {folder2}\n\n")
        self.output_text.insert(tk.END, "使用大模型分析文件变更内容...\n\n")
        self.output_text.see(tk.END)
        
    def update_output_with_report(self, report):
        self.output_text.insert(tk.END, report)
        self.output_text.see(tk.END)
        self.open_update_folder_button.config(state=tk.NORMAL)
        self.last_update_folder = self.agent.update_folder
        self.status_var.set(f"分析完成！更新文件夹: {os.path.basename(self.agent.update_folder)}")
        
    def show_error(self, error_msg):
        messagebox.showerror("错误", error_msg)
        self.output_text.insert(tk.END, error_msg)
        
    def finish_comparison(self):
        self.progress.stop()
        self.compare_button.config(state=tk.NORMAL)
        
    def open_update_folder(self):
        """打开更新文件夹"""
        if self.last_update_folder and os.path.exists(self.last_update_folder):
            try:
                if os.name == 'nt':  # Windows
                    os.startfile(self.last_update_folder)
                elif os.name == 'posix':  # macOS/Linux
                    os.system(f'open "{self.last_update_folder}"' if os.uname().sysname == 'Darwin' else f'xdg-open "{self.last_update_folder}"')
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件夹: {e}")
        else:
            messagebox.showwarning("警告", "更新文件夹不存在或未创建")
                
    def clear_output(self):
        self.output_text.delete(1.0, tk.END)
        self.status_var.set("就绪")
        self.open_update_folder_button.config(state=tk.DISABLED)
        self.last_update_folder = None


def main():
    root = tk.Tk()
    app = FileComparisonGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()