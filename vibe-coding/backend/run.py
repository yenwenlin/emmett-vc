#!/usr/bin/env python3
"""
Lawier AI 候補名單後端服務啟動腳本
"""

import os
import sys
from app import app, init_db

def main():
    """主函數"""
    print("🚀 啟動 Lawier AI 候補名單後端服務...")
    
    # 初始化資料庫
    print("📊 初始化資料庫...")
    init_db()
    print("✅ 資料庫初始化完成")
    
    # 檢查環境變數
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5001))
    debug = os.getenv('DEBUG', 'True').lower() == 'true'
    
    print(f"🌐 服務將在 http://{host}:{port} 啟動")
    print(f"🔧 除錯模式: {'開啟' if debug else '關閉'}")
    print("\n📋 可用的 API 端點:")
    print("  GET  /api/waitlist/stats     - 獲取統計資訊")
    print("  POST /api/waitlist/join      - 加入候補名單")
    print("  GET  /api/waitlist/users     - 獲取用戶列表")
    print("  GET  /api/waitlist/export    - 匯出 CSV")
    print("  GET  /                      - 候補名單頁面")
    print("\n按 Ctrl+C 停止服務")
    print("-" * 50)
    
    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        print("\n👋 服務已停止")
    except Exception as e:
        print(f"❌ 啟動失敗: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
