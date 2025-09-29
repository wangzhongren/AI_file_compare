import os
import json
from typing import List, Dict, Any
from ..agent.baseagent import BaseAgent
from ..utils.folder_comparator import FolderComparator
from ..utils.file_operation_handler import FileOperationHandler


class FolderComparisonAgent(BaseAgent):
    """文件夹比较AI代理"""
    
    def __init__(self, basellm, system_prompt: str = None, max_context: int = 20):
        if system_prompt is None:
            system_prompt = self._get_default_system_prompt()
        
        super().__init__(basellm, system_prompt, max_context)
        self.comparator = FolderComparator()
        self.file_handler = FileOperationHandler()
        self.comparison_result = None
    
    def _get_default_system_prompt(self) -> str:
        """获取默认系统提示词"""
        return """你是一个专业的文件夹比较助手。你的任务是：

1. 比较两个文件夹，找出新增、修改和删除的文件
2. 使用文件操作指令读取关键文件的详细内容
3. 生成详细的比较报告
4. 将变更的文件复制到新位置，保持原有文件夹结构

操作流程：
1. 首先获取两个要比较的文件夹路径
2. 执行文件夹比较，获取差异信息
3. 对于修改的文件，读取两个版本的内容进行详细对比
4. 生成包含详细分析的报告
5. 将变更文件复制到指定位置

请按照这个流程执行任务，并在每个步骤中提供清晰的反馈。"""
    
    def todo(self, token: str):
        """处理完整的AI回复"""
        print(f"🤖 AI回复: {token}")
        
        # 检查是否需要执行文件操作
        if self.file_handler.has_file_operations(token):
            print("🔄 检测到文件操作指令，正在执行...")
            self.file_handler.handle_tagged_file_operations(token)
    
    def token_deal(self, result: str):
        """处理流式token"""
        print(result, end='', flush=True)
    
    def compare_folders(self, folder1: str, folder2: str) -> Dict[str, Any]:
        """比较两个文件夹"""
        print(f"🔍 开始比较文件夹: {folder1} 和 {folder2}")
        
        # 验证文件夹是否存在
        if not os.path.exists(folder1):
            raise FileNotFoundError(f"源文件夹不存在: {folder1}")
        if not os.path.exists(folder2):
            raise FileNotFoundError(f"目标文件夹不存在: {folder2}")
        
        # 执行比较
        self.comparison_result = self.comparator.compare_folders(folder1, folder2)
        return self.comparison_result
    
    def read_file_comparison(self, file_path: str, folder1: str, folder2: str) -> Dict[str, Any]:
        """读取并比较两个版本的文件内容"""
        file1_path = os.path.join(folder1, file_path)
        file2_path = os.path.join(folder2, file_path)
        
        comparison = {
            "file_path": file_path,
            "file1_exists": os.path.exists(file1_path),
            "file2_exists": os.path.exists(file2_path),
            "file1_content": "",
            "file2_content": "",
            "differences": []
        }
        
        try:
            if comparison["file1_exists"]:
                with open(file1_path, 'r', encoding='utf-8') as f:
                    comparison["file1_content"] = f.read()
            
            if comparison["file2_exists"]:
                with open(file2_path, 'r', encoding='utf-8') as f:
                    comparison["file2_content"] = f.read()
            
            # 简单的行级比较
            if comparison["file1_exists"] and comparison["file2_exists"]:
                lines1 = comparison["file1_content"].split('\n')
                lines2 = comparison["file2_content"].split('\n')
                
                for i, (line1, line2) in enumerate(zip(lines1, lines2)):
                    if line1 != line2:
                        comparison["differences"].append({
                            "line": i + 1,
                            "old": line1,
                            "new": line2
                        })
                
                # 处理长度不同的情况
                if len(lines1) > len(lines2):
                    for i in range(len(lines2), len(lines1)):
                        comparison["differences"].append({
                            "line": i + 1,
                            "old": lines1[i],
                            "new": "（删除）"
                        })
                elif len(lines2) > len(lines1):
                    for i in range(len(lines1), len(lines2)):
                        comparison["differences"].append({
                            "line": i + 1,
                            "old": "（新增）",
                            "new": lines2[i]
                        })
        
        except Exception as e:
            print(f"❌ 读取文件比较失败 {file_path}: {e}")
        
        return comparison
    
    def generate_detailed_report(self, folder1: str, folder2: str, 
                               output_folder: str = "comparison_results") -> str:
        """生成详细的比较报告"""
        if not self.comparison_result:
            raise ValueError("请先执行文件夹比较")
        
        # 创建输出目录
        os.makedirs(output_folder, exist_ok=True)
        
        report_path = os.path.join(output_folder, "comparison_report.md")
        detailed_analysis = []
        
        # 生成基本报告
        basic_report = self.comparator.generate_comparison_report(folder1, folder2, report_path)
        
        # 添加详细分析
        detailed_analysis.append("# 📁 详细文件比较分析")
        detailed_analysis.append("")
        
        # 分析修改的文件
        if self.comparison_result["modified_files"]:
            detailed_analysis.append("## ✏️ 修改文件详细分析")
            detailed_analysis.append("")
            
            for file_path in self.comparison_result["modified_files"][:5]:  # 限制分析文件数量
                comparison = self.read_file_comparison(file_path, folder1, folder2)
                
                detailed_analysis.append(f"### {file_path}")
                detailed_analysis.append("")
                
                if comparison["differences"]:
                    detailed_analysis.append("**变更内容:**")
                    detailed_analysis.append("```diff")
                    for diff in comparison["differences"][:10]:  # 限制差异显示数量
                        if diff["old"] == "（新增）":
                            detailed_analysis.append(f"+ 第{diff['line']}行: {diff['new']}")
                        elif diff["new"] == "（删除）":
                            detailed_analysis.append(f"- 第{diff['line']}行: {diff['old']}")
                        else:
                            detailed_analysis.append(f"- 第{diff['line']}行: {diff['old']}")
                            detailed_analysis.append(f"+ 第{diff['line']}行: {diff['new']}")
                    detailed_analysis.append("```")
                else:
                    detailed_analysis.append("文件内容相同（可能是二进制文件或编码问题）")
                detailed_analysis.append("")
        
        # 分析新增的文件
        if self.comparison_result["added_files"]:
            detailed_analysis.append("## 📄 新增文件分析")
            detailed_analysis.append("")
            
            for file_path in self.comparison_result["added_files"][:5]:
                file2_path = os.path.join(folder2, file_path)
                try:
                    with open(file2_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    detailed_analysis.append(f"### {file_path}")
                    detailed_analysis.append("**文件内容预览:**")
                    detailed_analysis.append("```")
                    # 只显示前20行内容
                    lines = content.split('\n')[:20]
                    for line in lines:
                        detailed_analysis.append(line)
                    if len(content.split('\n')) > 20:
                        detailed_analysis.append("... (更多内容)")
                    detailed_analysis.append("```")
                    detailed_analysis.append("")
                except:
                    detailed_analysis.append(f"### {file_path}")
                    detailed_analysis.append("（二进制文件或无法读取）")
                    detailed_analysis.append("")
        
        # 保存详细分析
        detailed_report_path = os.path.join(output_folder, "detailed_analysis.md")
        with open(detailed_report_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(detailed_analysis))
        
        # 合并报告
        full_report = basic_report + "\n\n" + '\n'.join(detailed_analysis)
        full_report_path = os.path.join(output_folder, "full_comparison_report.md")
        with open(full_report_path, 'w', encoding='utf-8') as f:
            f.write(full_report)
        
        print(f"📊 详细报告已生成:")
        print(f"   - 基础报告: {report_path}")
        print(f"   - 详细分析: {detailed_report_path}")
        print(f"   - 完整报告: {full_report_path}")
        
        return full_report_path
    
    def copy_changes_to_new_location(self, source_folder: str, target_folder: str,
                                   output_base: str = "changes_backup") -> str:
        """复制变更文件到新位置"""
        if not self.comparison_result:
            raise ValueError("请先执行文件夹比较")
        
        # 创建时间戳目录
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_folder = os.path.join(output_base, f"changes_{timestamp}")
        
        print(f"📁 复制变更文件到: {output_folder}")
        
        # 复制变更文件
        copied_folder = self.comparator.copy_changed_files(
            source_folder, target_folder, output_folder
        )
        
        # 生成变更清单
        changes_manifest = {
            "comparison_timestamp": timestamp,
            "source_folder": source_folder,
            "target_folder": target_folder,
            "output_folder": output_folder,
            "changes": self.comparison_result
        }
        
        manifest_path = os.path.join(output_folder, "changes_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(changes_manifest, f, indent=2, ensure_ascii=False)
        
        print(f"📦 变更清单已保存: {manifest_path}")
        return output_folder
    
    def run_complete_comparison(self, folder1: str, folder2: str, 
                              output_base: str = "comparison_results") -> Dict[str, str]:
        """运行完整的比较流程"""
        print("🚀 开始完整的文件夹比较流程")
        print("=" * 50)
        
        results = {}
        
        try:
            # 1. 比较文件夹
            print("📋 步骤1: 比较文件夹")
            comparison_result = self.compare_folders(folder1, folder2)
            results["comparison"] = comparison_result
            
            # 2. 生成详细报告
            print("\n📋 步骤2: 生成详细报告")
            report_path = self.generate_detailed_report(folder1, folder2, output_base)
            results["report_path"] = report_path
            
            # 3. 复制变更文件
            print("\n📋 步骤3: 复制变更文件")
            changes_folder = self.copy_changes_to_new_location(folder1, folder2, output_base)
            results["changes_folder"] = changes_folder
            
            print("\n✅ 文件夹比较流程完成!")
            print(f"   报告位置: {report_path}")
            print(f"   变更文件: {changes_folder}")
            
        except Exception as e:
            print(f"❌ 比较流程失败: {e}")
            raise
        
        return results
    
    def get_file_operation_instructions(self) -> str:
        """获取文件操作指令说明"""
        return self.file_handler.get_file_operation_prompt()