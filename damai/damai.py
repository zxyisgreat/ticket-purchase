# -*- coding: UTF-8 -*-
"""
__Author__ = "WECENG"
__Version__ = "1.0.0"
__Description__ = "大麦抢票脚本"
__Created__ = 2023/10/10 17:12
"""
import argparse
import sys
import time
from pathlib import Path
from typing import Optional

try:
    from .concert import Concert
    from .config import Config, ConfigError
except ImportError:
    from concert import Concert
    from config import Config, ConfigError


CONFIG_TEMPLATE = """
{
    "index_url": "https://www.damai.cn/",
    "login_url": "https://passport.damai.cn/login",
    "target_url": "目标演出页面URL",
    "users": ["观众1姓名", "观众2姓名"],
    "city": "城市名称（可选）",
    "dates": ["场次日期1", "场次日期2"],
    "prices": ["票面价格1", "票面价格2"],
    "if_listen": true,
    "if_commit_order": false,
    "max_retries": 1000
}
"""


def load_config(config_path: Optional[str] = None) -> Config:
    """加载并校验配置文件。"""
    return Config.from_file(config_path)


def check_config_file(config_path: Optional[str] = None) -> Config:
    """检查配置文件是否存在和有效，并返回解析后的 Config 对象。"""
    resolved_path = Config.resolve_config_path(config_path)
    try:
        config = load_config(str(resolved_path))
    except FileNotFoundError:
        print("=" * 50)
        print(f"✗ 错误: 未找到配置文件 {resolved_path}")
        print("=" * 50)
        print(f"\n请先创建 {resolved_path} 配置文件，包含以下内容:")
        print(CONFIG_TEMPLATE)
        print("=" * 50)
        sys.exit(1)
    except ConfigError as e:
        print(f"✗ 配置文件无效: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ 读取配置文件失败: {e}")
        sys.exit(1)

    print("✓ 配置文件加载成功")
    print(f"  - 配置文件: {resolved_path}")
    print(f"  - 目标URL: {config.target_url}")
    print(f"  - 观众人数: {len(config.users)} 人")
    print(f"  - 最大重试次数: {config.max_retries} 次")
    print()
    return config


def parse_args(argv=None):
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description="大麦网 Web 端自动抢票脚本")
    parser.add_argument(
        "-c",
        "--config",
        dest="config_path",
        default=None,
        help="配置文件路径（默认查找当前目录或 damai/config.json）",
    )
    parser.add_argument(
        "--stay-seconds",
        type=int,
        default=300,
        help="抢票完成后浏览器保持打开的秒数（默认 300）",
    )
    return parser.parse_args(argv)


def grab(config_path: Optional[str] = None, stay_seconds: int = 300):
    print("\n" + "=" * 50)
    print("大麦网抢票脚本启动")
    print("=" * 50)
    print()

    # 检查并加载配置文件（单次读取）
    config = check_config_file(config_path)

    # 初始化（会自动检查 Chrome 环境）
    con = Concert(config)
    try:
        # 进入页面
        con.enter_concert()
        # 抢票
        con.choose_ticket()
        # 页面停留
        if stay_seconds > 0:
            print(f"\n✓ 抢票流程完成，页面将保持 {stay_seconds} 秒...")
            time.sleep(stay_seconds)
    except KeyboardInterrupt:
        print("\n\n⚠ 用户中断程序")
    except Exception as e:
        print(f"\n✗ 运行出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        con.finish()


# exec
if __name__ == "__main__":
    args = parse_args()
    grab(config_path=args.config_path, stay_seconds=args.stay_seconds)
