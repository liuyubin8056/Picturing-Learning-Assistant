"""应用配置：固定从 backend/.env 读取（路径相对本文件，不依赖启动目录）。"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]  # backend/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # DeepSeek 多模态大模型（API Key 在 backend/.env 的 DEEPSEEK_API_KEY 填入）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    # 模型名必须与 base_url 所属平台一致，否则 401 key_model_access_denied：
    #   官方 API（api.deepseek.com）→ deepseek-flash（支持图片输入）
    #   校内网关（xplt.sdu.edu.cn:4000，仅校园网）→ ByteDance-volcengine/DeepSeek-V4.1-Flash
    deepseek_model: str = "deepseek-flash"
    deepseek_timeout: float = 60.0
    # 推理型模型的思考 token 也计入 max_tokens，偏小会导致正文为空
    # 推理型模型的思考 token 与正文共享该上限：设得太小会导致正文为空
    # （实测高数题思考可达 12000+ token），故给足 32000
    deepseek_max_tokens: int = 32000

    # 数据库（开发默认 SQLite，可切 MySQL）
    database_url: str = "sqlite:///./dev.db"

    # 本地图片存储目录
    upload_dir: str = "./uploads"

    @property
    def llm_configured(self) -> bool:
        return bool(self.deepseek_api_key.strip())

    # ---- 邮件（邮箱验证码登录）----
    mail_provider: str = "console"       # console（验证码打日志）| smtp（真发）
    smtp_host: str = "smtp.qq.com"
    smtp_port: int = 465                 # QQ/163 用 465 + SSL
    smtp_user: str = ""                  # 发信邮箱完整地址
    smtp_pass: str = ""                  # 邮箱授权码（不是登录密码）
    mail_from_name: str = "智能拍照学习助手"

    # ---- 认证 ----
    auth_cookie_name: str = "spl_token"
    auth_token_days: int = 30
    # 管理员邮箱（逗号分隔）。启动时自动给这些邮箱的账号打 is_admin，
    # 新增管理员只需改 .env 后重启，不用动数据库。
    admin_emails: str = ""
    log_level: str = "INFO"
    # 烧钱接口限流（每分钟 6 次等）。测试环境关掉，避免用例之间互相挤额度。
    rate_limit_enabled: bool = True            # 令牌有效期
    auth_code_ttl_seconds: int = 300     # 验证码 5 分钟
    auth_code_cooldown: int = 60         # 同邮箱重发冷却
    allow_demo_login: bool = True        # 演示账号免登录入口（生产请关）
    # 登录页的「一键进入演示账号」：演示讲课时不用先登管理员。
    # 默认关闭——公开入口等于把演示账号（能看到的数据）开放给任何人。
    # 只在本机讲课/验收时临时开启：ALLOW_DEMO_PUBLIC_ENTRY=1，讲完改回 0。
    allow_demo_public_entry: bool = False
    # 演示账号是否可以查看"任意用户"的数据。默认关：
    # 关了之后演示账号只能看自己（1001），汇报时切换账号才临时打开。
    # 为什么两个开关：ALLOW_DEMO_LOGIN 是"能不能进"，这个是"进去能看多少"。
    allow_demo_cross_access: bool = False

    @property
    def mail_configured(self) -> bool:
        return self.mail_provider == "console" or bool(
            self.smtp_user.strip() and self.smtp_pass.strip()
        )

    @property
    def upload_path(self) -> Path:
        """上传目录绝对路径（相对 backend/，避免启动目录影响）。"""
        p = Path(self.upload_dir)
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    @property
    def db_url(self) -> str:
        """SQLite 相对路径转绝对，避免在错误目录生成空库。"""
        if self.database_url.startswith("sqlite:///./"):
            return "sqlite:///" + str((BASE_DIR / self.database_url[10:]).resolve()).replace("\\", "/")
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
