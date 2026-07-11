"""全局配置：API key、路径、常量。"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env（优先技能目录，其次当前目录，最后默认搜索）
for _p in [Path(__file__).parent.parent, Path.cwd()]:
    if (_p / ".env").exists():
        load_dotenv(_p / ".env")
        break
else:
    load_dotenv()

# DeepSeek API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 项目路径
PROJECT_ROOT = Path.cwd()
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "papers.db"

# 确保目录存在
DATA_DIR.mkdir(parents=True, exist_ok=True)
