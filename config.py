import json
import os
from pathlib import Path

class ConfigManager:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # 默认配置文件路径在用户主目录下的 .file_comparison_agent 目录中
            config_dir = Path.home() / ".file_comparison_agent"
            config_dir.mkdir(exist_ok=True)
            self.config_path = config_dir / "config.json"
        else:
            self.config_path = Path(config_path)
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.config = self.load_config()
    
    def load_config(self) -> dict:
        """加载配置文件"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"警告: 无法读取配置文件 {self.config_path}: {e}")
                return {}
        return {}
    
    def save_config(self, config_data: dict = None) -> bool:
        """保存配置文件"""
        if config_data is not None:
            self.config = config_data
        
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"错误: 无法保存配置文件 {self.config_path}: {e}")
            return False
    
    def get(self, key: str, default=None):
        """获取配置值"""
        return self.config.get(key, default)
    
    def set(self, key: str, value):
        """设置配置值"""
        self.config[key] = value
    
    def update(self, **kwargs):
        """批量更新配置"""
        self.config.update(kwargs)
    
    def save(self) -> bool:
        """保存当前配置"""
        return self.save_config()
    
    def clear(self):
        """清空配置"""
        self.config = {}
        if self.config_path.exists():
            try:
                os.remove(self.config_path)
            except OSError:
                pass

# 全局配置管理器实例
config_manager = ConfigManager()