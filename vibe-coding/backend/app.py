from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sqlite3
import uuid
import datetime
import re
from typing import Dict, Any
import os
import json
from email_utils import send_email

app = Flask(__name__)
CORS(app)  # 允許跨域請求

# 資料庫初始化
def init_db():
    conn = sqlite3.connect('waitlist.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS waitlist_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            school TEXT NOT NULL,
            grade TEXT NOT NULL,
            profession TEXT NOT NULL,
            company TEXT,
            interest TEXT,
            plan_type TEXT NOT NULL,
            discount_code TEXT UNIQUE NOT NULL,
            join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_verified BOOLEAN DEFAULT FALSE,
            email_sent BOOLEAN DEFAULT FALSE,
            plan_imported BOOLEAN DEFAULT FALSE
        )
    ''')
    conn.commit()
    conn.close()

# 固定優惠碼對應方案
PLAN_DISCOUNT_CODES = {
    'basic': {
        'code': 'LAWIER-BASIC-2024',
        'name': '基礎方案',
        'description': '適合法學院學生和初學者',
        'discount_percent': 30,
        'features': ['基礎法律研究', '簡單合約審查', '基本文書生成']
    },
    'professional': {
        'code': 'LAWIER-PRO-2024',
        'name': '專業方案',
        'description': '適合執業律師和法務人員',
        'discount_percent': 50,
        'features': ['進階法律研究', '智能合約審查', '案件管理', '客戶溝通工具']
    },
    'enterprise': {
        'code': 'LAWIER-ENT-2024',
        'name': '企業方案',
        'description': '適合大型事務所和企業法務',
        'discount_percent': 60,
        'features': ['全功能法律AI', '團隊協作', '客製化功能', '優先技術支援']
    }
}

def get_plan_by_profession(profession: str) -> str:
    """根據職業推薦方案"""
    profession_plan_mapping = {
        '法學院學生': 'basic',
        '法律系學生': 'basic',
        '執業律師': 'professional',
        '法務人員': 'professional',
        '律師助理': 'professional',
        '法官': 'professional',
        '檢察官': 'professional',
        '企業主': 'enterprise',
        '一般民眾': 'basic'
    }
    return profession_plan_mapping.get(profession, 'basic')

def get_discount_code(plan_type: str) -> dict:
    """獲取指定方案的優惠碼資訊"""
    return PLAN_DISCOUNT_CODES.get(plan_type, PLAN_DISCOUNT_CODES['basic'])

# 驗證電子郵件格式
def is_valid_email(email: str) -> bool:
    pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    return re.match(pattern, email) is not None

# 獲取候補名單統計
def get_waitlist_stats() -> Dict[str, Any]:
    conn = sqlite3.connect('waitlist.db')
    cursor = conn.cursor()
    
    # 總人數
    cursor.execute('SELECT COUNT(*) FROM waitlist_users')
    total_count = cursor.fetchone()[0]
    
    # 按職業統計
    cursor.execute('''
        SELECT profession, COUNT(*) 
        FROM waitlist_users 
        GROUP BY profession 
        ORDER BY COUNT(*) DESC
    ''')
    profession_stats = dict(cursor.fetchall())
    
    # 今日新增
    cursor.execute('''
        SELECT COUNT(*) 
        FROM waitlist_users 
        WHERE DATE(join_date) = DATE('now')
    ''')
    today_count = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        'total_count': total_count,
        'today_count': today_count,
        'profession_stats': profession_stats
    }


def notify_graders_by_submission(submit_data: Dict[str, Any]) -> Dict[str, Any]:
    """依據表單資料的考科 subject（若無則以 profession 退而求其次）通知對應工讀生。
    回傳通知結果摘要。
    """
    try:
        graders_path = os.path.join(os.path.dirname(__file__), 'graders.json')
        if not os.path.exists(graders_path):
            return {'notified': False, 'reason': 'graders.json 不存在'}
        with open(graders_path, 'r', encoding='utf-8') as f:
            subject_to_graders = json.load(f)

        subject = (submit_data.get('subject') or '').strip()
        if not subject:
            # 若無考科，嘗試用 profession 當作分類
            subject = (submit_data.get('profession') or '').strip()

        if not subject:
            return {'notified': False, 'reason': '缺少 subject 或 profession'}

        graders = subject_to_graders.get(subject, [])
        if not graders:
            return {'notified': False, 'subject': subject, 'reason': '找不到對應工讀生'}

        subject_line = f"【批改提醒】有新試卷待批改 - {subject}"
        lines = [
            f"您好，{subject} 批改工讀同學：",
            "有一位考生提交了待批改的試卷：",
            "",
            f"- 姓名：{submit_data.get('name','')}",
            f"- 信箱：{submit_data.get('email','')}"
        ]
        body = '\n'.join(lines)
        attempted = send_email(graders, subject_line, body)
        return {'notified': attempted, 'subject': subject, 'graders': graders}
    except Exception as e:
        return {'notified': False, 'error': str(e)}

@app.route('/')
def index():
    """首頁 - 可以返回候補名單頁面"""
    return render_template('waitlist.html')

@app.route('/admin')
def admin():
    """管理後台"""
    return render_template('admin.html')

@app.route('/plan-import')
def plan_import():
    """方案導入管理頁面"""
    return render_template('plan-import.html')

@app.route('/api/waitlist/stats', methods=['GET'])
def get_stats():
    """獲取候補名單統計資訊"""
    try:
        stats = get_waitlist_stats()
        return jsonify({
            'success': True,
            'data': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/waitlist/join', methods=['POST'])
def join_waitlist():
    """加入候補名單"""
    try:
        data = request.get_json()
        
        # 驗證必填欄位
        required_fields = ['name', 'email', 'school', 'grade', 'profession']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'error': f'請填寫{field}'
                }), 400
        
        # 驗證電子郵件格式
        if not is_valid_email(data['email']):
            return jsonify({
                'success': False,
                'error': '請填寫有效的電子郵件地址'
            }), 400
        
        # 檢查是否已存在
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM waitlist_users WHERE email = ?', (data['email'],))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                'success': False,
                'error': '此電子郵件已加入候補名單'
            }), 400
        
        # 根據職業推薦方案
        plan_type = get_plan_by_profession(data['profession'])
        plan_info = get_discount_code(plan_type)
        
        # 插入資料
        cursor.execute('''
            INSERT INTO waitlist_users 
            (name, email, school, grade, profession, company, interest, plan_type, discount_code)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['name'],
            data['email'],
            data['school'],
            data['grade'],
            data['profession'],
            data.get('company', ''),
            data.get('interest', ''),
            plan_type,
            plan_info['code']
        ))
        
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()

        # 寄送批改提醒給對應工讀生（依 subject 或 profession）
        notify_result = notify_graders_by_submission(data)
        
        return jsonify({
            'success': True,
            'message': f'感謝您的加入，{data["name"]}！',
            'data': {
                'user_id': user_id,
                'plan_type': plan_type,
                'plan_info': plan_info,
                'email': data['email'],
                'notify_result': notify_result
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'伺服器錯誤：{str(e)}'
        }), 500

@app.route('/api/waitlist/users', methods=['GET'])
def get_users():
    """獲取候補名單用戶列表（管理員用）"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        offset = (page - 1) * per_page
        
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        
        # 獲取總數
        cursor.execute('SELECT COUNT(*) FROM waitlist_users')
        total = cursor.fetchone()[0]
        
        # 獲取用戶列表
        cursor.execute('''
            SELECT id, name, email, profession, company, discount_code, join_date
            FROM waitlist_users 
            ORDER BY join_date DESC 
            LIMIT ? OFFSET ?
        ''', (per_page, offset))
        
        users = []
        for row in cursor.fetchall():
            users.append({
                'id': row[0],
                'name': row[1],
                'email': row[2],
                'profession': row[3],
                'company': row[4],
                'discount_code': row[5],
                'join_date': row[6]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'data': {
                'users': users,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': (total + per_page - 1) // per_page
                }
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/waitlist/export', methods=['GET'])
def export_waitlist():
    """匯出候補名單為 CSV"""
    try:
        import csv
        import io
        
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT name, email, profession, company, interest, discount_code, join_date
            FROM waitlist_users 
            ORDER BY join_date DESC
        ''')
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 寫入標題行
        writer.writerow(['姓名', '電子郵件', '職業', '公司', '興趣', '優惠碼', '加入日期'])
        
        # 寫入資料
        for row in cursor.fetchall():
            writer.writerow(row)
        
        conn.close()
        
        output.seek(0)
        return output.getvalue(), 200, {
            'Content-Type': 'text/csv; charset=utf-8',
            'Content-Disposition': 'attachment; filename=waitlist_export.csv'
        }
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/exams/import', methods=['POST'])
def import_exams_and_notify():
    """上傳 CSV/XLSX，依考科通知對應批改工讀生。

    支援兩種方式：
    - multipart/form-data 上傳檔案欄位名為 file
    - JSON 傳 base64_csv 欄位（僅 CSV 純文字）

    CSV 欄位至少需包含：name,email,subject（subject 為考科名，如 國文/英文/數學...）
    其他欄位會忽略。
    """
    try:
        # 讀取 graders 對應
        graders_path = os.path.join(os.path.dirname(__file__), 'graders.json')
        with open(graders_path, 'r', encoding='utf-8') as f:
            subject_to_graders = json.load(f)

        # 嘗試取得檔案
        uploaded_file = request.files.get('file')
        records = []

        if uploaded_file:
            filename = uploaded_file.filename or ''
            content = uploaded_file.read()
            if filename.lower().endswith('.csv'):
                import io, csv
                text = content.decode('utf-8')
                reader = csv.DictReader(io.StringIO(text))
                for row in reader:
                    records.append({
                        'name': row.get('name') or row.get('姓名') or '',
                        'email': row.get('email') or row.get('電子郵件') or '',
                        'subject': row.get('subject') or row.get('考科') or ''
                    })
            elif filename.lower().endswith('.xlsx'):
                import io
                from openpyxl import load_workbook  # requires openpyxl
                wb = load_workbook(io.BytesIO(content))
                ws = wb.active
                headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
                header_index = {str(h or '').strip(): idx for idx, h in enumerate(headers)}
                def get_val(row, keys):
                    for key in keys:
                        if key in header_index:
                            val = row[header_index[key]].value
                            return '' if val is None else str(val)
                    return ''
                for row in ws.iter_rows(min_row=2):
                    records.append({
                        'name': get_val(row, ['name', '姓名']),
                        'email': get_val(row, ['email', '電子郵件']),
                        'subject': get_val(row, ['subject', '考科'])
                    })
            else:
                return jsonify({'success': False, 'error': '僅支援 CSV 或 XLSX'}), 400
        else:
            data = request.get_json(silent=True) or {}
            base64_csv = data.get('base64_csv')
            if not base64_csv:
                return jsonify({'success': False, 'error': '未提供檔案'}), 400
            import base64, io, csv
            text = base64.b64decode(base64_csv).decode('utf-8')
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                records.append({
                    'name': row.get('name') or row.get('姓名') or '',
                    'email': row.get('email') or row.get('電子郵件') or '',
                    'subject': row.get('subject') or row.get('考科') or ''
                })

        # 依考科分組
        by_subject: Dict[str, list] = {}
        for r in records:
            subject = (r.get('subject') or '').strip()
            if not subject:
                continue
            by_subject.setdefault(subject, []).append(r)

        # 寄信通知對應工讀生
        notify_results = {}
        for subject, items in by_subject.items():
            graders = subject_to_graders.get(subject, [])
            if not graders:
                notify_results[subject] = {'notified': False, 'reason': '無對應工讀生'}
                continue
            subject_line = f"【批改提醒】新試卷待批改 - {subject}"
            lines = [
                f"您好，{subject} 批改工讀同學：",
                "以下為新上傳的考生名單，請盡快登入系統批改：",
                "",
            ]
            for r in items:
                lines.append(f"- {r.get('name','')} <{r.get('email','')}>")
            lines.append("\n感謝協助！")
            body = '\n'.join(lines)

            attempted = send_email(graders, subject_line, body)
            notify_results[subject] = {'notified': attempted, 'count': len(items), 'graders': graders}

        return jsonify({
            'success': True,
            'data': {
                'total_records': len(records),
                'subjects': list(by_subject.keys()),
                'notify_results': notify_results
            }
        })

    except ModuleNotFoundError as e:
        return jsonify({'success': False, 'error': f'缺少套件：{str(e)}（若要支援 XLSX 請安裝 openpyxl）'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
@app.route('/api/waitlist/plans', methods=['GET'])
def get_plans():
    """獲取所有方案資訊"""
    try:
        return jsonify({
            'success': True,
            'data': PLAN_DISCOUNT_CODES
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/waitlist/import-plan', methods=['POST'])
def import_plan():
    """導入用戶到指定方案（功能上線後使用）"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        plan_type = data.get('plan_type')
        
        if not user_id or not plan_type:
            return jsonify({
                'success': False,
                'error': '缺少必要參數'
            }), 400
        
        if plan_type not in PLAN_DISCOUNT_CODES:
            return jsonify({
                'success': False,
                'error': '無效的方案類型'
            }), 400
        
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        
        # 檢查用戶是否存在
        cursor.execute('SELECT * FROM waitlist_users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            conn.close()
            return jsonify({
                'success': False,
                'error': '用戶不存在'
            }), 404
        
        # 更新用戶方案和導入狀態
        cursor.execute('''
            UPDATE waitlist_users 
            SET plan_type = ?, plan_imported = TRUE 
            WHERE id = ?
        ''', (plan_type, user_id))
        
        conn.commit()
        conn.close()
        
        plan_info = get_discount_code(plan_type)
        
        return jsonify({
            'success': True,
            'message': f'用戶已成功導入 {plan_info["name"]}',
            'data': {
                'user_id': user_id,
                'plan_type': plan_type,
                'plan_info': plan_info
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'伺服器錯誤：{str(e)}'
        }), 500

@app.route('/api/waitlist/bulk-import', methods=['POST'])
def bulk_import_plans():
    """批量導入用戶到方案"""
    try:
        data = request.get_json()
        plan_type = data.get('plan_type')
        user_ids = data.get('user_ids', [])
        
        if not plan_type or not user_ids:
            return jsonify({
                'success': False,
                'error': '缺少必要參數'
            }), 400
        
        if plan_type not in PLAN_DISCOUNT_CODES:
            return jsonify({
                'success': False,
                'error': '無效的方案類型'
            }), 400
        
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        
        # 批量更新用戶
        placeholders = ','.join(['?' for _ in user_ids])
        cursor.execute(f'''
            UPDATE waitlist_users 
            SET plan_type = ?, plan_imported = TRUE 
            WHERE id IN ({placeholders})
        ''', [plan_type] + user_ids)
        
        updated_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        plan_info = get_discount_code(plan_type)
        
        return jsonify({
            'success': True,
            'message': f'成功導入 {updated_count} 位用戶到 {plan_info["name"]}',
            'data': {
                'updated_count': updated_count,
                'plan_type': plan_type,
                'plan_info': plan_info
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'伺服器錯誤：{str(e)}'
        }), 500

@app.route('/api/waitlist/import-status', methods=['GET'])
def get_import_status():
    """獲取方案導入狀態統計"""
    try:
        conn = sqlite3.connect('waitlist.db')
        cursor = conn.cursor()
        
        # 按方案類型統計
        cursor.execute('''
            SELECT plan_type, COUNT(*) 
            FROM waitlist_users 
            GROUP BY plan_type
        ''')
        plan_stats = dict(cursor.fetchall())
        
        # 導入狀態統計
        cursor.execute('''
            SELECT 
                SUM(CASE WHEN plan_imported = 1 THEN 1 ELSE 0 END) as imported,
                SUM(CASE WHEN plan_imported = 0 THEN 1 ELSE 0 END) as not_imported
            FROM waitlist_users
        ''')
        import_stats = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'data': {
                'plan_distribution': plan_stats,
                'import_status': {
                    'imported': import_stats[0] or 0,
                    'not_imported': import_stats[1] or 0
                }
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
