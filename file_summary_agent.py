from ai_agent_factory.agent.baseagent import BaseAgent
from typing import List, Dict, Any
import os
import difflib


class FileSummaryAgent(BaseAgent):
    def __init__(self, basellm, system_prompt: str = None, max_context: int = 20):
        if system_prompt is None:
            system_prompt = """你是一个专业的代码和文件变更分析专家。你的任务是分析两个版本的文件内容，并生成清晰、简洁、专业的变更报告。

请遵循以下指导原则：
1. 重点关注实际的功能性变更，忽略格式化、空格等非功能性改动
2. 对于代码文件，说明新增、删除或修改的函数、类、变量等
3. 对于配置文件，说明新增、删除或修改的配置项及其影响
4. 对于文档文件，说明主要的编辑内容和更新要点
5. 使用清晰的结构化格式，包含变更概述、详细分析和影响评估
6. 如果文件内容无法识别或为空，请明确说明"""
        
        super().__init__(basellm, system_prompt, max_context)

    def _read_file_content(self, file_path: str) -> str:
        """读取文件内容"""
        if not os.path.exists(file_path):
            return "[文件不存在]"
        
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

    def _generate_diff_context_with_full_content(self, old_content: str, new_content: str, filename: str = "") -> str:
        """生成包含完整文件内容的差异上下文，用于AI分析（不限制字符长度）"""
        if old_content == "[二进制文件或无法读取的文件]" or new_content == "[二进制文件或无法读取的文件]":
            return f"文件 {filename} 是二进制文件或无法读取，无法生成文本差异。"
        
        if old_content == "[文件不存在]":
            # 新增文件 - 提供完整新内容（不限制长度）
            return f"""文件 {filename} 是新增文件。

新版本完整内容:
{new_content}"""
        
        if new_content == "[文件不存在]":
            # 删除文件 - 提供完整旧内容（不限制长度）
            return f"""文件 {filename} 已被删除。

原版本完整内容:
{old_content}"""
        
        # 修改文件 - 提供完整新旧内容 + 差异（不限制长度）
        # 生成统一差异格式
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)
        
        diff = list(difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"旧版本",
            tofile=f"新版本",
            n=3
        ))
        
        diff_text = ''.join(diff)
        
        return f"""文件 {filename} 已被修改。

原版本完整内容:
{old_content}

新版本完整内容:
{new_content}

变更差异:
{diff_text}"""

    def generate_file_summary(self, old_file_path: str, new_file_path: str, filename: str = "") -> str:
        """生成单个文件的变更摘要（包含完整文件内容，不限制字符）"""
        try:
            old_content = self._read_file_content(old_file_path) if old_file_path else "[文件不存在]"
            new_content = self._read_file_content(new_file_path) if new_file_path else "[文件不存在]"
            
            # 生成包含完整内容的差异上下文（不限制字符）
            diff_context = self._generate_diff_context_with_full_content(old_content, new_content, filename)
            
            # 构建提示词
            prompt = f"""请分析以下文件的变更内容并生成专业的变更摘要：

{diff_context}

请生成一份简洁明了的变更摘要，包含：
1. 变更类型（新增/删除/修改）
2. 主要变更内容概述（基于完整文件内容进行分析）
3. 对功能或系统的影响评估
4. 是否需要特别注意的事项

请使用中文回答，保持专业但简洁的风格。"""
            
            # 调用大模型生成摘要
            summary = self.chat(prompt)
            return summary
            
        except Exception as e:
            return f"生成文件摘要时发生错误: {str(e)}"

    def generate_batch_summary(self, file_changes: List[Dict[str, str]]) -> str:
        """批量生成多个文件的变更摘要"""
        summaries = []
        
        for i, change in enumerate(file_changes, 1):
            filename = change.get('filename', f'文件{i}')
            old_path = change.get('old_path')
            new_path = change.get('new_path')
            
            print(f"正在分析文件 {i}/{len(file_changes)}: {filename}")
            
            summary = self.generate_file_summary(old_path, new_path, filename)
            summaries.append(f"### 文件 {i}: {filename}\n\n{summary}\n")
        
        # 生成总体摘要
        all_summaries_text = "\n".join(summaries)
        overall_prompt = f"""基于以下各个文件的变更摘要，请生成一份总体的变更报告：

{all_summaries_text}

请包含：
1. 总体变更概述（新增、修改、删除的文件数量和类型）
2. 主要功能变更亮点
3. 潜在风险和注意事项
4. 对开发者的建议

请使用清晰的格式和专业的语言。"""
        
        overall_summary = self.chat(overall_prompt)
        
        return f"# 文件变更总体报告\n\n{overall_summary}\n\n# 各文件详细摘要\n\n{all_summaries_text}"

    def todo(self, token: str):
        """处理完整AI回复"""
        pass

    def token_deal(self, result: str):
        """处理流式token"""
        print(result, end='', flush=True)