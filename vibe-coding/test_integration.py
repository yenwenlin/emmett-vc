#!/usr/bin/env python3
"""
Lawier AI 候補名單系統整合測試腳本
"""

import requests
import json
import time
import sys

# 測試配置
API_BASE_URL = 'http://localhost:5001/api'
TEST_DATA = [
    {
        "name": "張律師",
        "email": "zhang@lawfirm.com",
        "school": "台灣大學",
        "grade": "已畢業",
        "profession": "執業律師",
        "company": "正義律師事務所",
        "interest": "智能合約審查功能"
    },
    {
        "name": "李同學",
        "email": "li@university.edu",
        "school": "政治大學",
        "grade": "大三",
        "profession": "法學院學生",
        "company": "",
        "interest": "法律研究助手"
    },
    {
        "name": "王法務",
        "email": "wang@company.com",
        "school": "成功大學",
        "grade": "已畢業",
        "profession": "法務人員",
        "company": "科技股份有限公司",
        "interest": "案件管理系統"
    }
]

def test_api_connection():
    """測試 API 連線"""
    print("🔍 測試 API 連線...")
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/stats", timeout=5)
        if response.status_code == 200:
            print("✅ API 連線成功")
            return True
        else:
            print(f"❌ API 連線失敗: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ 無法連接到 API 服務器")
        print("💡 請確保後端服務正在運行: python backend/run.py")
        return False
    except Exception as e:
        print(f"❌ 連線錯誤: {e}")
        return False

def test_join_waitlist():
    """測試加入候補名單"""
    print("\n📝 測試加入候補名單...")
    
    for i, data in enumerate(TEST_DATA, 1):
        print(f"  測試案例 {i}: {data['name']}")
        
        try:
            response = requests.post(
                f"{API_BASE_URL}/waitlist/join",
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            result = response.json()
            
            if result.get('success'):
                print(f"    ✅ 成功加入候補名單")
                plan_info = result['data']['plan_info']
                print(f"    📋 推薦方案: {plan_info['name']}")
                print(f"    🎫 優惠碼: {plan_info['code']}")
                print(f"    💰 折扣: {plan_info['discount_percent']}%")
            else:
                print(f"    ❌ 加入失敗: {result.get('error', '未知錯誤')}")
                
        except Exception as e:
            print(f"    ❌ 請求錯誤: {e}")
        
        time.sleep(1)  # 避免請求過於頻繁

def test_get_stats():
    """測試獲取統計資訊"""
    print("\n📊 測試獲取統計資訊...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/stats", timeout=5)
        result = response.json()
        
        if result.get('success'):
            data = result['data']
            print(f"  ✅ 總人數: {data['total_count']}")
            print(f"  ✅ 今日新增: {data['today_count']}")
            print("  ✅ 職業分布:")
            for profession, count in data['profession_stats'].items():
                print(f"    - {profession}: {count}")
        else:
            print(f"  ❌ 獲取統計失敗: {result.get('error')}")
            
    except Exception as e:
        print(f"  ❌ 請求錯誤: {e}")

def test_get_users():
    """測試獲取用戶列表"""
    print("\n👥 測試獲取用戶列表...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/users?page=1&per_page=5", timeout=5)
        result = response.json()
        
        if result.get('success'):
            users = result['data']['users']
            pagination = result['data']['pagination']
            print(f"  ✅ 獲取到 {len(users)} 個用戶")
            print(f"  ✅ 總頁數: {pagination['pages']}")
            print("  ✅ 用戶列表:")
            for user in users[:3]:  # 只顯示前3個
                print(f"    - {user['name']} ({user['profession']}) - {user['discount_code']}")
        else:
            print(f"  ❌ 獲取用戶列表失敗: {result.get('error')}")
            
    except Exception as e:
        print(f"  ❌ 請求錯誤: {e}")

def test_export_csv():
    """測試匯出 CSV"""
    print("\n📄 測試匯出 CSV...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/export", timeout=10)
        
        if response.status_code == 200:
            csv_content = response.text
            lines = csv_content.split('\n')
            print(f"  ✅ CSV 匯出成功")
            print(f"  ✅ 包含 {len(lines)-1} 行資料")
            print("  ✅ CSV 標題行:")
            print(f"    {lines[0]}")
        else:
            print(f"  ❌ CSV 匯出失敗: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ 請求錯誤: {e}")

def test_plan_import():
    """測試方案導入功能"""
    print("\n📋 測試方案導入功能...")
    
    # 測試獲取方案資訊
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/plans", timeout=5)
        result = response.json()
        
        if result.get('success'):
            plans = result['data']
            print(f"  ✅ 獲取到 {len(plans)} 個方案")
            for plan_type, plan_info in plans.items():
                print(f"    - {plan_info['name']}: {plan_info['discount_percent']}% 折扣")
        else:
            print(f"  ❌ 獲取方案失敗: {result.get('error')}")
            
    except Exception as e:
        print(f"  ❌ 請求錯誤: {e}")

    # 測試獲取導入狀態
    try:
        response = requests.get(f"{API_BASE_URL}/waitlist/import-status", timeout=5)
        result = response.json()
        
        if result.get('success'):
            data = result['data']
            print(f"  ✅ 導入狀態統計:")
            print(f"    - 已導入: {data['import_status']['imported']}")
            print(f"    - 未導入: {data['import_status']['not_imported']}")
            print(f"    - 方案分布: {data['plan_distribution']}")
        else:
            print(f"  ❌ 獲取導入狀態失敗: {result.get('error')}")
            
    except Exception as e:
        print(f"  ❌ 請求錯誤: {e}")

def main():
    """主測試函數"""
    print("🚀 Lawier AI 候補名單系統整合測試")
    print("=" * 50)
    
    # 測試 API 連線
    if not test_api_connection():
        print("\n❌ 測試終止：無法連接到 API 服務器")
        print("💡 請先啟動後端服務：")
        print("   cd backend")
        print("   python run.py")
        sys.exit(1)
    
    # 執行各項測試
    test_join_waitlist()
    test_get_stats()
    test_get_users()
    test_export_csv()
    test_plan_import()
    
    print("\n" + "=" * 50)
    print("🎉 測試完成！")
    print("\n📋 下一步:")
    print("1. 在瀏覽器中打開 http://localhost:5000 查看候補名單頁面")
    print("2. 在瀏覽器中打開 http://localhost:5000/admin 查看管理後台")
    print("3. 在瀏覽器中打開 http://localhost:5000/plan-import 查看方案導入管理")
    print("4. 檢查 backend/waitlist.db 資料庫檔案")

if __name__ == '__main__':
    main()
