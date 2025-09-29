from ai_agent_factory.agent.baseagent import BaseAgent
from typing import List, Dict, Any
import os
import hashlib
import difflib
from pathlib import Path
import shutil
from datetime import datetime
from file_summary_agent import FileSummaryAgent


class FileComparisonAgent(BaseAgent):
    def __init__(self, basellm, system_prompt: str = "你是一个文件变更分析专家，能够分析两个文件夹之间的差异并生成详细的变更报告。", max_context: int = 20):
        super().__init__(basellm, system_prompt, max_context)
        self.comparison_results = {}
        self.changed_files = []
        self.added_files = []
        self.removed_files = []
        self.file_contents = {}
        self.folder1_path = ""
        self.folder2_path = ""
        self.update_folder = ""

    def _get_file_hash(self, file_path: str) -> str:
        """计算文件的MD5哈希值"""
        if not os.path.exists(file_path):
            return None
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return None

    def _get_all_files(self, folder_path: str) -> Dict[str, str]:
        """获取文件夹中所有文件的相对路径和哈希值"""
        files_dict = {}
        try:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, folder_path)
                    file_hash = self._get_file_hash(full_path)
                    if file_hash:
                        files_dict[rel_path] = file_hash
        except Exception as e:
            print(f"读取文件夹 {folder_path} 时出错: {e}")
        return files_dict

    def _read_file_content(self, file_path: str) -> str:
        """读取文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    return f.read()
            except Exception:
                return "[二进制文件或无法读取的文件]"
        except Exception:
            return "[文件读取错误]"

    def compare_folders(self, folder1: str, folder2: str) -> Dict[str, Any]:
        """比较两个文件夹的差异"""
        if not os.path.exists(folder1) or not os.path.exists(folder2):
            raise ValueError("指定的文件夹路径不存在")

        self.folder1_path = folder1
        self.folder2_path = folder2
        
        files1 = self._get_all_files(folder1)
        files2 = self._get_all_files(folder2)

        # 找出新增、删除和修改的文件
        all_files = set(files1.keys()) | set(files2.keys())
        
        self.changed_files = []
        self.added_files = []
        self.removed_files = []
        self.file_contents = {}

        for file in all_files:
            path1 = os.path.join(folder1, file)
            path2 = os.path.join(folder2, file)
            
            if file in files1 and file in files2:
                # 文件在两个文件夹中都存在
                if files1[file] != files2[file]:
                    self.changed_files.append(file)
                    self.file_contents[f"{file}_old"] = self._read_file_content(path1)
                    self.file_contents[f"{file}_new"] = self._read_file_content(path2)
            elif file in files1:
                # 文件只在第一个文件夹中存在（被删除）
                self.removed_files.append(file)
                self.file_contents[f"{file}_removed"] = self._read_file_content(path1)
            else:
                # 文件只在第二个文件夹中存在（新增）
                self.added_files.append(file)
                self.file_contents[f"{file}_added"] = self._read_file_content(path2)

        return {
            "changed_files": self.changed_files,
            "added_files": self.added_files,
            "removed_files": self.removed_files
        }

    def generate_change_summary_with_ai(self, summary_agent: FileSummaryAgent) -> str:
        """使用专门的摘要Agent生成变更摘要"""
        if not any([self.changed_files, self.added_files, self.removed_files]):
            return "未检测到任何文件变更。"

        # 准备文件变更列表
        file_changes = []
        
        # 添加修改的文件（包含新旧路径）
        for file in self.changed_files:
            file_changes.append({
                'filename': file,
                'old_path': os.path.join(self.folder1_path, file),
                'new_path': os.path.join(self.folder2_path, file)
            })
        
        # 添加新增的文件（只有新路径）
        for file in self.added_files:
            file_changes.append({
                'filename': file,
                'old_path': None,
                'new_path': os.path.join(self.folder2_path, file)
            })
        
        # 添加删除的文件（只有旧路径）
        for file in self.removed_files:
            file_changes.append({
                'filename': file,
                'old_path': os.path.join(self.folder1_path, file),
                'new_path': None
            })
        
        if not file_changes:
            return "未检测到任何文件变更。"
        
        # 使用摘要Agent生成批量摘要
        return summary_agent.generate_batch_summary(file_changes)

    def create_update_folder(self) -> str:
        """创建update-日期文件夹"""
        today = datetime.now().strftime("%Y-%m-%d")
        update_folder_name = f"update-{today}"
        
        # 在当前目录下创建
        update_folder = os.path.join(os.getcwd(), update_folder_name)
        
        # 如果文件夹已存在，添加序号
        counter = 1
        original_update_folder = update_folder
        while os.path.exists(update_folder):
            update_folder = f"{original_update_folder}-{counter}"
            counter += 1
            
        os.makedirs(update_folder, exist_ok=True)
        self.update_folder = update_folder
        return update_folder

    def copy_changed_files(self, update_folder: str):
        """只复制新的变更文件到update文件夹，保持原有目录结构"""
        # 只复制修改的文件（新版本）和新增的文件
        files_to_copy = []
        
        # 添加修改的文件（使用新版本）
        for file in self.changed_files:
            source_path = os.path.join(self.folder2_path, file)
            dest_path = os.path.join(update_folder, file)
            files_to_copy.append((source_path, dest_path))
        
        # 添加新增的文件
        for file in self.added_files:
            source_path = os.path.join(self.folder2_path, file)
            dest_path = os.path.join(update_folder, file)
            files_to_copy.append((source_path, dest_path))
        
        # 执行复制操作
        for source_path, dest_path in files_to_copy:
            # 创建目标目录
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            
            try:
                shutil.copy2(source_path, dest_path)
                print(f"已复制文件: {os.path.relpath(dest_path, update_folder)}")
            except Exception as e:
                print(f"复制文件失败 {os.path.relpath(dest_path, update_folder)}: {e}")

    def save_report_to_file(self, report_content: str, update_folder: str) -> str:
        """将报告保存到update日期文件夹中"""
        report_filename = "变更分析报告.txt"
        report_path = os.path.join(update_folder, report_filename)
        
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            return report_path
        except Exception as e:
            print(f"保存报告失败: {e}")
            return None

    def process_file_comparison_request(self, folder1: str, folder2: str) -> str:
        """处理文件比较请求的主方法"""
        try:
            # 比较文件夹
            comparison_result = self.compare_folders(folder1, folder2)
            
            # 创建专门的摘要Agent
            summary_agent = FileSummaryAgent(self.basellm)
            
            # 使用大模型生成详细的变更摘要（提供完整文件内容，不限制字符）
            ai_summary = self.generate_change_summary_with_ai(summary_agent)
            
            # 准备发送给主Agent的上下文
            context_message = f"""
请基于以下详细的文件变更分析，生成一份专业的更新报告：

文件夹1: {folder1}
文件夹2: {folder2}

详细变更分析:
{ai_summary}

请生成一份最终的更新报告，包含：
1. 总体变更概述
2. 关键变更亮点
3. 对系统的影响评估  
4. 开发建议和注意事项

请使用清晰的格式和专业的语言。
"""
            
            # 调用父类的chat方法来获取最终报告
            final_report = self.chat(context_message)
            
            # 创建update-日期文件夹
            update_folder = self.create_update_folder()
            print(f"\n已创建更新文件夹: {update_folder}")
            
            # 只复制新的变更文件（修改后的新版本 + 新增文件）
            total_files = len(self.changed_files) + len(self.added_files)
            if total_files > 0:
                print(f"正在复制 {total_files} 个变更文件...")
                self.copy_changed_files(update_folder)
                print("文件复制完成！")
            else:
                print("没有需要复制的文件（无新增或修改的文件）")
            
            # 保存报告到update日期文件夹
            report_path = self.save_report_to_file(final_report, update_folder)
            if report_path:
                print(f"报告已保存到: {report_path}")
            
            return final_report
            
        except Exception as e:
            error_msg = f"处理文件比较请求时发生错误: {str(e)}"
            print(error_msg)
            return error_msg

    def todo(self, token: str):
        """处理完整AI回复"""
        pass

    def token_deal(self, result: str):
        """处理流式token"""
        print(result, end='', flush=True)