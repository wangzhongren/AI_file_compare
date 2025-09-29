from ai_agent_factory.llms.base_llm_openai import OpenAILLM
from file_comparison_agent import FileComparisonAgent
from file_summary_agent import FileSummaryAgent
from config import config_manager
import os

def main():
    # 尝试从配置文件获取API密钥，如果没有则从环境变量获取
    api_key = config_manager.get("api_key")
    if not api_key:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("请设置 OPENAI_API_KEY 环境变量或在GUI中配置API密钥")
    
    # 从配置文件或环境变量获取base_url
    base_url = config_manager.get("base_url")
    if not base_url:
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    
    # 从配置文件获取模型名称
    model_name = config_manager.get("model_name", "gpt-4o-mini")
    
    # 初始化LLM
    llm = OpenAILLM(
        api_key=api_key, 
        model_name=model_name,
        base_url=base_url
    )
    
    # 初始化文件比较Agent（内部会自动使用FileSummaryAgent）
    agent = FileComparisonAgent(llm)
    
    # 获取用户输入的文件夹路径
    print("请输入两个要比较的文件夹路径：")
    folder1 = input("文件夹1路径: ").strip().strip('"')
    folder2 = input("文件_folder2路径: ").strip().strip('"')
    
    # 验证路径是否存在
    if not os.path.exists(folder1):
        print(f"错误: 文件夹1路径不存在: {folder1}")
        return
    
    if not os.path.exists(folder2):
        print(f"错误: 文件夹2路径不存在: {folder2}")
        return
    
    print(f"\n正在比较文件夹:\n- {folder1}\n- {folder2}\n")
    print("分析结果:")
    print("-" * 60)
    
    # 执行文件比较和报告生成（现在使用专门的摘要Agent）
    report = agent.process_file_comparison_request(folder1, folder2)
    
    print("\n" + "-" * 60)
    print("报告生成完成！")
    
    # 报告已自动保存到update文件夹，无需手动保存

if __name__ == "__main__":
    main()