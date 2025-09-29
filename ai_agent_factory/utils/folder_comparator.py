import os
import shutil
import hashlib
from typing import Dict, List, Tuple, Set
from pathlib import Path


class FolderComparator:
    """文件夹比较工具类"""
    
    def __init__(self):
        self.changes_summary = {
            "added_files": [],
            "modified_files": [],
            "deleted_files": [],
            "unchanged_files": []
        }
    
    def calculate_file_hash(self, file_path: str) -> str:
        """计算文件的MD5哈希值"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            print(f"计算文件哈希失败 {file_path}: {e}")
            return ""
    
    def scan_folder(self, folder_path: str) -> Dict[str, str]:
        """扫描文件夹，返回文件路径到哈希值的映射"""
        file_hashes = {}
        folder_path = os.path.abspath(folder_path)
        
        if not os.path.exists(folder_path):
            print(f"警告: 文件夹不存在 {folder_path}")
            return file_hashes
        
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, folder_path)
                file_hash = self.calculate_file_hash(file_path)
                if file_hash:  # 只有成功计算哈希的文件才记录
                    file_hashes[relative_path] = file_hash
        
        return file_hashes
    
    def compare_folders(self, folder1: str, folder2: str) -> Dict:
        """比较两个文件夹，返回差异信息"""
        print(f"🔍 开始比较文件夹:")
        print(f"   源文件夹: {folder1}")
        print(f"   目标文件夹: {folder2}")
        
        # 扫描两个文件夹
        files1 = self.scan_folder(folder1)
        files2 = self.scan_folder(folder2)
        
        # 获取所有文件路径
        all_files = set(files1.keys()) | set(files2.keys())
        
        # 比较差异
        for file_path in all_files:
            if file_path in files1 and file_path not in files2:
                self.changes_summary["deleted_files"].append(file_path)
            elif file_path not in files1 and file_path in files2:
                self.changes_summary["added_files"].append(file_path)
            elif files1[file_path] != files2[file_path]:
                self.changes_summary["modified_files"].append(file_path)
            else:
                self.changes_summary["unchanged_files"].append(file_path)
        
        # 打印比较结果
        self._print_comparison_summary()
        
        return self.changes_summary
    
    def _print_comparison_summary(self):
        """打印比较结果摘要"""
        summary = self.changes_summary
        print(f"📊 比较结果:")
        print(f"   新增文件: {len(summary['added_files'])}")
        print(f"   修改文件: {len(summary['modified_files'])}")
        print(f"   删除文件: {len(summary['deleted_files'])}")
        print(f"   未变文件: {len(summary['unchanged_files'])}")
        
        if summary['added_files']:
            print("   新增文件列表:")
            for file in summary['added_files'][:10]:  # 只显示前10个
                print(f"     + {file}")
            if len(summary['added_files']) > 10:
                print(f"     ... 还有 {len(summary['added_files']) - 10} 个文件")
        
        if summary['modified_files']:
            print("   修改文件列表:")
            for file in summary['modified_files'][:10]:
                print(f"     * {file}")
            if len(summary['modified_files']) > 10:
                print(f"     ... 还有 {len(summary['modified_files']) - 10} 个文件")
    
    def copy_changed_files(self, source_folder: str, target_folder: str, 
                          output_folder: str, include_unchanged: bool = False) -> str:
        """复制变更的文件到新位置，保持文件夹结构"""
        print(f"📁 复制变更文件到: {output_folder}")
        
        # 确保输出文件夹存在
        os.makedirs(output_folder, exist_ok=True)
        
        copied_files = []
        
        # 复制新增和修改的文件
        for file_type in ['added_files', 'modified_files']:
            for relative_path in self.changes_summary[file_type]:
                source_file = os.path.join(source_folder if file_type == 'modified_files' else target_folder, relative_path)
                target_file = os.path.join(output_folder, relative_path)
                
                try:
                    # 创建目标目录
                    os.makedirs(os.path.dirname(target_file), exist_ok=True)
                    # 复制文件
                    shutil.copy2(source_file, target_file)
                    copied_files.append(relative_path)
                    print(f"   ✅ 复制: {relative_path}")
                except Exception as e:
                    print(f"   ❌ 复制失败 {relative_path}: {e}")
        
        # 可选：复制未变化的文件
        if include_unchanged:
            for relative_path in self.changes_summary['unchanged_files']:
                source_file = os.path.join(source_folder, relative_path)
                target_file = os.path.join(output_folder, relative_path)
                
                try:
                    os.makedirs(os.path.dirname(target_file), exist_ok=True)
                    shutil.copy2(source_file, target_file)
                    copied_files.append(relative_path)
                except Exception as e:
                    print(f"   ❌ 复制未变文件失败 {relative_path}: {e}")
        
        print(f"📦 总共复制了 {len(copied_files)} 个文件")
        return output_folder
    
    def generate_comparison_report(self, folder1: str, folder2: str, 
                                 output_path: str = None) -> str:
        """生成详细的比较报告"""
        report_lines = []
        
        report_lines.append("=" * 60)
        report_lines.append("📁 文件夹比较报告")
        report_lines.append("=" * 60)
        report_lines.append(f"源文件夹: {folder1}")
        report_lines.append(f"目标文件夹: {folder2}")
        report_lines.append("")
        
        summary = self.changes_summary
        report_lines.append("📊 变更摘要:")
        report_lines.append(f"  新增文件: {len(summary['added_files'])}")
        report_lines.append(f"  修改文件: {len(summary['modified_files'])}")
        report_lines.append(f"  删除文件: {len(summary['deleted_files'])}")
        report_lines.append(f"  未变文件: {len(summary['unchanged_files'])}")
        report_lines.append("")
        
        # 详细文件列表
        if summary['added_files']:
            report_lines.append("📄 新增文件:")
            for file in sorted(summary['added_files']):
                report_lines.append(f"  + {file}")
            report_lines.append("")
        
        if summary['modified_files']:
            report_lines.append("✏️ 修改文件:")
            for file in sorted(summary['modified_files']):
                report_lines.append(f"  * {file}")
            report_lines.append("")
        
        if summary['deleted_files']:
            report_lines.append("🗑️ 删除文件:")
            for file in sorted(summary['deleted_files']):
                report_lines.append(f"  - {file}")
            report_lines.append("")
        
        report = "\n".join(report_lines)
        
        # 如果指定了输出路径，则保存报告
        if output_path:
            try:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f"📝 比较报告已保存到: {output_path}")
            except Exception as e:
                print(f"❌ 保存报告失败: {e}")
        
        return report