"""全局配置：API key、路径、常量。"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env（优先项目根目录，其次当前目录）
load_dotenv(Path(__file__).parent.parent / ".env")

# DeepSeek API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 项目路径
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "papers.db"

# 确保目录存在
DATA_DIR.mkdir(parents=True, exist_ok=True)
