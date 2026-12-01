#!/bin/bash
# 大麦抢票 - 抢票启动脚本
# 使用方法: ./start_ticket_grabbing.sh

echo "🎫 启动大麦抢票脚本..."

# 自动检测 Android SDK 路径（可选）
for dir in "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" "$HOME/Library/Android/sdk" "$HOME/Android/Sdk" "/opt/android-sdk"; do
    if [ -n "$dir" ] && [ -d "$dir" ]; then
        export ANDROID_HOME="$dir"
        export ANDROID_SDK_ROOT="$dir"
        break
    fi
done

# 检查Appium服务器是否运行
if ! curl -s http://127.0.0.1:4723/status > /dev/null; then
    echo "❌ Appium服务器未运行"
    echo "   请先运行: ./start_appium.sh"
    exit 1
fi

echo "✅ Appium服务器运行正常"

# 检查配置文件
CONFIG_FILE=""
if [ -f "damai_appium/config.jsonc" ]; then
    CONFIG_FILE="damai_appium/config.jsonc"
elif [ -f "damai_appium/config.json" ]; then
    CONFIG_FILE="damai_appium/config.json"
else
    echo "❌ 配置文件不存在: damai_appium/config.jsonc 或 damai_appium/config.json"
    echo "   请参考 damai_appium/config.example.jsonc 创建配置文件"
    exit 1
fi

echo "✅ 配置文件存在: $CONFIG_FILE"

# 显示当前配置
echo "📋 当前配置:"
grep -E '"keyword"|"city"|"users"' "$CONFIG_FILE" | head -3 | sed 's/^/   /'

# 确认是否继续
read -p "🤔 确认开始抢票？(y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ 已取消"
    exit 1
fi

echo "🚀 开始抢票..."
echo "   请确保："
echo "   1. 大麦APP已打开"
echo "   2. 已搜索到目标演出"
echo "   3. 已进入演出详情页面"
echo ""

# 优先使用 Poetry 环境，回退到系统 python3
if command -v poetry &> /dev/null; then
    poetry run python damai_appium/damai_app_v2.py --config "$CONFIG_FILE"
else
    python3 damai_appium/damai_app_v2.py --config "$CONFIG_FILE"
fi
