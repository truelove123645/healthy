"""
饮食记录App - Flask 后端
==========================
数据存储在 CSV 文件中，所有用户共享食物库。

作者：htq
创建时间：2026-04-28
"""

import os
import csv
try:
    import fcntl
except ImportError:
    fcntl = None  # Windows 不支持 fcntl，文件锁降级
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template

app = Flask(__name__)

# ==================== 路径配置 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
ACCOUNTS_CSV = os.path.join(DATA_DIR, 'accounts.csv')
PROFILES_CSV = os.path.join(DATA_DIR, 'profiles.csv')
FOODS_CSV = os.path.join(DATA_DIR, 'foods.csv')
DAILY_CSV = os.path.join(DATA_DIR, 'daily_records.csv')

os.makedirs(DATA_DIR, exist_ok=True)

# ==================== 文件锁工具 ====================

def lock_shared(f):
    if fcntl:
        lock_shared(f)

def lock_exclusive(f):
    if fcntl:
        lock_exclusive(f)

def unlock(f):
    if fcntl:
        fcntl.flock(f, fcntl.LOCK_UN)

# ==================== CSV 工具函数 ====================

def read_csv(filepath, fieldnames=None):
    """读取 CSV 文件，返回字典列表"""
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        lock_shared(f)
        try:
            reader = csv.DictReader(f)
            rows = list(reader)
        finally:
            unlock(f)
    return rows

def write_csv(filepath, fieldnames, rows):
    """写入 CSV 文件（覆盖）"""
    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        lock_exclusive(f)
        try:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        finally:
            unlock(f)

def append_csv(filepath, fieldnames, row):
    """追加一行到 CSV 文件"""
    file_exists = os.path.exists(filepath)
    with open(filepath, 'a', encoding='utf-8', newline='') as f:
        lock_exclusive(f)
        try:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
        finally:
            unlock(f)

# ==================== 初始化 CSV 文件 ====================

def init_csv_files():
    """初始化所有 CSV 文件（如果不存在）"""
    # accounts.csv
    if not os.path.exists(ACCOUNTS_CSV):
        write_csv(ACCOUNTS_CSV, ['username'], [
            {'username': 'HTQ'},
            {'username': 'User2'},
        ])
    
    # profiles.csv
    if not os.path.exists(PROFILES_CSV):
        write_csv(PROFILES_CSV, ['username', 'gender', 'height', 'weight', 'age', 'activityLevel'], [])
    
    # foods.csv
    if not os.path.exists(FOODS_CSV):
        default_foods = [
            {'name': '米饭', 'caloriesPer100': '130', 'carbsPer100': '28.7', 'fatPer100': '0.3', 'proteinPer100': '2.6'},
            {'name': '鸡胸肉', 'caloriesPer100': '165', 'carbsPer100': '0', 'fatPer100': '3.6', 'proteinPer100': '31'},
            {'name': '鸡蛋', 'caloriesPer100': '155', 'carbsPer100': '1.1', 'fatPer100': '11', 'proteinPer100': '13'},
            {'name': '牛奶', 'caloriesPer100': '66', 'carbsPer100': '5', 'fatPer100': '3.8', 'proteinPer100': '3.2'},
            {'name': '香蕉', 'caloriesPer100': '93', 'carbsPer100': '20', 'fatPer100': '0.2', 'proteinPer100': '1.1'},
            {'name': '红薯', 'caloriesPer100': '86', 'carbsPer100': '20', 'fatPer100': '0.1', 'proteinPer100': '1.6'},
            {'name': '燕麦', 'caloriesPer100': '377', 'carbsPer100': '66', 'fatPer100': '7', 'proteinPer100': '17'},
            {'name': '牛肉', 'caloriesPer100': '250', 'carbsPer100': '0', 'fatPer100': '15', 'proteinPer100': '26'},
            {'name': '三文鱼', 'caloriesPer100': '208', 'carbsPer100': '0', 'fatPer100': '13', 'proteinPer100': '20'},
            {'name': '豆腐', 'caloriesPer100': '76', 'carbsPer100': '1.9', 'fatPer100': '4.8', 'proteinPer100': '8.1'},
            {'name': '西兰花', 'caloriesPer100': '34', 'carbsPer100': '7', 'fatPer100': '0.4', 'proteinPer100': '2.8'},
            {'name': '苹果', 'caloriesPer100': '52', 'carbsPer100': '14', 'fatPer100': '0.2', 'proteinPer100': '0.3'},
        ]
        write_csv(FOODS_CSV, ['name', 'caloriesPer100', 'carbsPer100', 'fatPer100', 'proteinPer100'], default_foods)
    
    # daily_records.csv
    if not os.path.exists(DAILY_CSV):
        write_csv(DAILY_CSV, [
            'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
            'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
        ], [])

init_csv_files()

# ==================== 迁移：为已有记录添加 weight 列 ====================

def migrate_weight_column():
    """为已有的 daily_records 添加 weight 列（向后兼容）"""
    if not os.path.exists(DAILY_CSV):
        return
    rows = read_csv(DAILY_CSV)
    if not rows:
        return
    # 检查是否已有 weight 列
    if 'weight' in rows[0]:
        return
    # 添加 weight 列，默认 100g
    for row in rows:
        row['weight'] = '100'
    fieldnames = [
        'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
        'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
    ]
    write_csv(DAILY_CSV, fieldnames, rows)

migrate_weight_column()

# ==================== 前端页面路由 ====================

@app.route('/healthy/')
@app.route('/healthy')
def healthy_index():
    """前端页面"""
    return send_file(os.path.join(BASE_DIR, 'templates', 'index.html'))

# ==================== API 路由 ====================

@app.route('/api/healthy/users', methods=['GET'])
def get_users():
    """获取所有可用账号列表"""
    accounts = read_csv(ACCOUNTS_CSV)
    return jsonify([a['username'] for a in accounts])

@app.route('/api/healthy/login', methods=['POST'])
def login():
    """用户选择登录（无需密码）"""
    data = request.get_json()
    username = data.get('username', '').strip()

    accounts = read_csv(ACCOUNTS_CSV)
    user = next((a for a in accounts if a['username'] == username), None)

    if not user:
        return jsonify({'success': False, 'error': '无效用户'}), 200

    # 检查是否已初始化
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)

    return jsonify({
        'success': True,
        'username': username,
        'initialized': profile is not None
    })

@app.route('/api/healthy/profile/<username>', methods=['GET'])
def get_profile(username):
    """获取用户个人信息"""
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)
    if not profile:
        return jsonify({'exists': False}), 200
    return jsonify({
        'exists': True,
        'username': profile['username'],
        'gender': profile['gender'],
        'height': float(profile['height']),
        'weight': float(profile['weight']),
        'age': int(profile['age']),
        'activityLevel': float(profile['activityLevel']),
    })

@app.route('/api/healthy/profile/<username>', methods=['POST'])
def save_profile(username):
    """保存用户个人信息"""
    data = request.get_json()
    profiles = read_csv(PROFILES_CSV)
    
    # 检查是否已存在
    existing = next((p for p in profiles if p['username'] == username), None)
    if existing:
        return jsonify({'success': False, 'error': '档案已存在'}), 400
    
    profiles.append({
        'username': username,
        'gender': data['gender'],
        'height': str(data['height']),
        'weight': str(data['weight']),
        'age': str(data['age']),
        'activityLevel': str(data['activityLevel']),
    })
    
    fieldnames = ['username', 'gender', 'height', 'weight', 'age', 'activityLevel']
    write_csv(PROFILES_CSV, fieldnames, profiles)
    
    return jsonify({'success': True})

@app.route('/api/healthy/foods', methods=['GET'])
def get_foods():
    """获取所有常见食物"""
    foods = read_csv(FOODS_CSV)
    return jsonify(foods)

@app.route('/api/healthy/foods', methods=['POST'])
def add_food():
    """添加常见食物"""
    data = request.get_json()
    name = data.get('name', '').strip()
    
    if not name:
        return jsonify({'success': False, 'error': '请输入食物名称'}), 400
    
    foods = read_csv(FOODS_CSV)
    
    # 检查重名
    existing = next((f for f in foods if f['name'] == name), None)
    if existing:
        # 生成建议名称
        base = name
        i = 2
        while next((f for f in foods if f['name'] == f"{base}{i}"), None):
            i += 1
        suggestion = f"{base}{i}"
        return jsonify({
            'success': False,
            'error': f'已存在这个食物 "{name}"',
            'suggestion': f'请返回修改带编号的新食物名称，如 {suggestion}'
        }), 409
    
    foods.append({
        'name': name,
        'caloriesPer100': str(data['caloriesPer100']),
        'carbsPer100': str(data.get('carbsPer100', 0)),
        'fatPer100': str(data.get('fatPer100', 0)),
        'proteinPer100': str(data.get('proteinPer100', 0)),
    })
    
    fieldnames = ['name', 'caloriesPer100', 'carbsPer100', 'fatPer100', 'proteinPer100']
    write_csv(FOODS_CSV, fieldnames, foods)
    
    return jsonify({'success': True})

@app.route('/api/healthy/daily/<username>/<date>', methods=['GET'])
def get_daily_records(username, date):
    """获取用户某天的饮食记录"""
    all_records = read_csv(DAILY_CSV)
    user_records = [r for r in all_records if r['username'] == username and r['date'] == date]
    return jsonify(user_records)

@app.route('/api/healthy/daily/<username>/<date>/log', methods=['POST'])
def log_food(username, date):
    """记录食物摄入"""
    data = request.get_json()
    food_name = data.get('food_name', '').strip()
    
    if not food_name:
        return jsonify({'success': False, 'error': '食物名称不能为空'}), 400
    
    # 获取用户档案计算 TDEE
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)
    if not profile:
        return jsonify({'success': False, 'error': '用户档案不存在'}), 404
    
    weight = float(profile['weight'])
    height = float(profile['height'])
    age = int(profile['age'])
    gender = profile['gender']
    activity = float(profile['activityLevel'])
    
    # 计算 TDEE
    if gender == '男':
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee = round(bmr * activity)
    
    calories = float(data['calories'])
    carbs = float(data.get('carbs', 0))
    fat = float(data.get('fat', 0))
    protein = float(data.get('protein', 0))
    
    # 获取当天已有记录
    all_records = read_csv(DAILY_CSV)
    day_records = [r for r in all_records if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes']
    
    # 计算 ID（当天自增序号）
    if day_records:
        max_id = max(int(r['id']) for r in day_records)
        new_id = max_id + 1
    else:
        new_id = 1
    
    # 计算当天总摄入
    daily_intake = sum(float(r['calories']) for r in day_records) + calories
    
    # 计算盈亏
    surplus = tdee - daily_intake
    
    # 写入新记录
    new_record = {
        'username': username,
        'date': date,
        'id': str(new_id),
        'food_name': food_name,
        'calories': str(round(calories, 1)),
        'carbs': str(round(carbs, 1)),
        'fat': str(round(fat, 1)),
        'protein': str(round(protein, 1)),
        'weight': str(data.get('weight', 100)),
        'daily_total_intake': str(round(daily_intake, 1)),
        'daily_total_tdee': str(tdee),
        'daily_surplus': str(round(surplus, 1)),
        'skipped': 'no',
    }

    fieldnames = [
        'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
        'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
    ]
    
    # 将新记录加入 all_records，然后一次性重写整个文件
    all_records.append(new_record)
    
    # 重新计算当天所有非跳过记录的汇总数据
    day_records.append(new_record)
    total_intake = sum(float(r['calories']) for r in day_records)
    new_surplus = tdee - total_intake
    
    for r in all_records:
        if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes':
            r['daily_total_intake'] = str(round(total_intake, 1))
            r['daily_surplus'] = str(round(new_surplus, 1))
    
    write_csv(DAILY_CSV, fieldnames, all_records)
    
    return jsonify({
        'success': True,
        'daily_total_intake': round(total_intake, 1),
        'daily_total_tdee': tdee,
        'daily_surplus': round(new_surplus, 1),
    })

@app.route('/api/healthy/daily/<username>/<date>/record/<int:record_id>', methods=['PUT'])
def edit_record(username, date, record_id):
    """编辑某条食物记录"""
    data = request.get_json()
    food_name = data.get('food_name', '').strip()
    
    if not food_name:
        return jsonify({'success': False, 'error': '食物名称不能为空'}), 400
    
    # 获取用户档案计算 TDEE
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)
    if not profile:
        return jsonify({'success': False, 'error': '用户档案不存在'}), 404
    
    weight = float(profile['weight'])
    height = float(profile['height'])
    age = int(profile['age'])
    gender = profile['gender']
    activity = float(profile['activityLevel'])
    
    if gender == '男':
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee = round(bmr * activity)
    
    calories = float(data['calories'])
    carbs = float(data.get('carbs', 0))
    fat = float(data.get('fat', 0))
    protein = float(data.get('protein', 0))
    
    all_records = read_csv(DAILY_CSV)
    
    # 找到要编辑的记录
    target = next((r for r in all_records if r['username'] == username and r['date'] == date and int(r['id']) == record_id and r.get('skipped') != 'yes'), None)
    if not target:
        return jsonify({'success': False, 'error': '记录不存在'}), 404
    
    # 更新记录
    target['food_name'] = food_name
    target['calories'] = str(round(calories, 1))
    target['carbs'] = str(round(carbs, 1))
    target['fat'] = str(round(fat, 1))
    target['protein'] = str(round(protein, 1))
    target['weight'] = str(data.get('weight', 100))
    
    # 重新计算当天汇总
    day_records = [r for r in all_records if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes']
    total_intake = sum(float(r['calories']) for r in day_records)
    new_surplus = tdee - total_intake
    
    for r in all_records:
        if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes':
            r['daily_total_intake'] = str(round(total_intake, 1))
            r['daily_surplus'] = str(round(new_surplus, 1))
    
    fieldnames = [
        'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
        'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
    ]
    
    write_csv(DAILY_CSV, fieldnames, all_records)
    
    return jsonify({
        'success': True,
        'daily_total_intake': round(total_intake, 1),
        'daily_total_tdee': tdee,
        'daily_surplus': round(new_surplus, 1),
    })

@app.route('/api/healthy/daily/<username>/<date>/record/<int:record_id>', methods=['DELETE'])
def delete_record(username, date, record_id):
    """删除某条食物记录"""
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)
    if not profile:
        return jsonify({'success': False, 'error': '用户档案不存在'}), 404
    
    weight = float(profile['weight'])
    height = float(profile['height'])
    age = int(profile['age'])
    gender = profile['gender']
    activity = float(profile['activityLevel'])
    
    if gender == '男':
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee = round(bmr * activity)
    
    all_records = read_csv(DAILY_CSV)
    
    # 找到并删除记录
    before_count = len(all_records)
    all_records = [r for r in all_records if not (r['username'] == username and r['date'] == date and int(r['id']) == record_id and r.get('skipped') != 'yes')]
    
    if len(all_records) == before_count:
        return jsonify({'success': False, 'error': '记录不存在'}), 404
    
    # 重新计算当天汇总
    day_records = [r for r in all_records if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes']
    if day_records:
        total_intake = sum(float(r['calories']) for r in day_records)
        new_surplus = tdee - total_intake
        for r in all_records:
            if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes':
                r['daily_total_intake'] = str(round(total_intake, 1))
                r['daily_surplus'] = str(round(new_surplus, 1))
    
    fieldnames = [
        'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
        'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
    ]
    
    write_csv(DAILY_CSV, fieldnames, all_records)
    
    return jsonify({
        'success': True,
        'daily_total_intake': round(sum(float(r['calories']) for r in day_records), 1) if day_records else 0,
        'daily_total_tdee': tdee,
        'daily_surplus': round(tdee - sum(float(r['calories']) for r in day_records), 1) if day_records else tdee,
    })

@app.route('/api/healthy/daily/<username>/<date>/skip', methods=['POST'])
def skip_day(username, date):
    """跳过当天"""
    # 获取用户档案
    profiles = read_csv(PROFILES_CSV)
    profile = next((p for p in profiles if p['username'] == username), None)
    if not profile:
        return jsonify({'success': False, 'error': '用户档案不存在'}), 404
    
    weight = float(profile['weight'])
    height = float(profile['height'])
    age = int(profile['age'])
    gender = profile['gender']
    activity = float(profile['activityLevel'])
    
    if gender == '男':
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee = round(bmr * activity)
    
    # 检查是否已有跳过记录
    all_records = read_csv(DAILY_CSV)
    existing_skip = next((r for r in all_records if r['username'] == username and r['date'] == date and r.get('skipped') == 'yes'), None)
    
    fieldnames = [
        'username', 'date', 'id', 'food_name', 'calories', 'carbs', 'fat', 'protein',
        'weight', 'daily_total_intake', 'daily_total_tdee', 'daily_surplus', 'skipped'
    ]
    
    if existing_skip:
        # 取消跳过：删除跳过记录，恢复食物记录汇总
        all_records = [r for r in all_records if not (r['username'] == username and r['date'] == date and r.get('skipped') == 'yes')]
        
        # 恢复食物记录的汇总
        day_food = [r for r in all_records if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes']
        if day_food:
            total_intake = sum(float(r['calories']) for r in day_food)
            surplus = tdee - total_intake
            for r in all_records:
                if r['username'] == username and r['date'] == date and r.get('skipped') != 'yes':
                    r['daily_total_intake'] = str(round(total_intake, 1))
                    r['daily_surplus'] = str(round(surplus, 1))
        
        write_csv(DAILY_CSV, fieldnames, all_records)
        return jsonify({'success': True, 'action': 'unskip'})
    else:
        # 添加跳过记录
        skip_record = {
            'username': username,
            'date': date,
            'id': '',
            'food_name': '',
            'calories': '',
            'carbs': '',
            'fat': '',
            'protein': '',
            'weight': '',
            'daily_total_intake': '',
            'daily_total_tdee': str(tdee),
            'daily_surplus': '',
            'skipped': 'yes',
        }
        append_csv(DAILY_CSV, fieldnames, skip_record)
        return jsonify({'success': True, 'action': 'skip'})

@app.route('/api/healthy/history/<username>', methods=['GET'])
def get_history(username):
    """获取用户所有历史数据"""
    all_records = read_csv(DAILY_CSV)
    user_records = [r for r in all_records if r['username'] == username]
    
    # 按日期分组
    dates = {}
    for r in user_records:
        date = r['date']
        if date not in dates:
            dates[date] = []
        dates[date].append(r)
    
    return jsonify(dates)

# ==================== 启动 ====================

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)
