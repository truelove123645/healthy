# 饮食记录App

**项目名称**：Healthy Diet Tracker  
**创建时间**：2026-04-28  
**负责人**：htq  
**版本**：v1.0

---

## 📋 项目概述

一个多用户饮食记录 Web 应用，支持：
- 用户选择（点击用户名直接进入）
- 个人信息设置（性别/身高/体重/年龄/训练强度）
- 自动计算 TDEE（每日总能量消耗）
- 碳水模式切换（低碳/中碳/高碳）
- 添加食物记录（支持常见食物库 + 自定义）
- 编辑/删除食物记录
- 热量盈亏追踪
- 跳过当天
- 历史数据查看

---

## 📁 文件结构

```
myweb/healthy/
├── app.py                          # Flask 后端（API + 路由）
├── requirements.txt                # Python 依赖
├── healthy-app.service             # systemd 服务文件
├── README.md                       # 本文档
│
├── templates/
│   └── index.html                  # 前端页面（SPA）
│
└── data/                           # 数据存储（CSV 文件）
    ├── accounts.csv                # 账号文件
    ├── profiles.csv                # 用户档案
    ├── foods.csv                   # 常见食物库（所有用户共享）
    └── daily_records.csv           # 每日饮食记录
```

---

## 📄 CSV 文件说明

### accounts.csv - 账号文件
```csv
username
OYHL
User2
```
- **用途**：存储所有可选的用户名
- **权限**：仅管理员可编辑，不支持用户注册
- **添加新账号**：直接在此文件末尾追加一行即可

### profiles.csv - 用户档案
```
username,gender,height,weight,age,activityLevel
OYHL,男,175,70,25,1.55
```
- **用途**：存储用户的个人信息，用于计算 TDEE
- **username**：唯一主键，对应 accounts.csv 中的账号
- **gender**：男/女
- **height**：身高（cm）
- **weight**：体重（kg）
- **age**：年龄
- **activityLevel**：训练强度系数（1.2 / 1.375 / 1.55 / 1.725 / 1.9）

### foods.csv - 常见食物库
```
name,caloriesPer100,carbsPer100,fatPer100,proteinPer100
米饭,130,28.7,0.3,2.6
鸡胸肉,165,0,3.6,31
```
- **用途**：所有用户共享的常见食物营养数据
- **所有用户可见**：任何人添加的食物，所有人可见
- **不支持删除**：食物一旦添加不可删除
- **重名检测**：添加重名食物会报错，提示使用带序号的新名称（如"米饭2"）

### daily_records.csv - 每日饮食记录
```
username,date,id,food_name,calories,carbs,fat,protein,weight,daily_total_intake,daily_total_tdee,daily_surplus,skipped
OYHL,2026-04-28,1,米饭,260,57.4,0.6,5.2,200,260,2420,2160,no
```
- **username**：记录所属账号
- **date**：日期（YYYY-MM-DD 格式）
- **id**：同一账号同一天的自增序号（1, 2, 3...）
- **food_name**：食物名称
- **calories**：该食物摄入热量（kcal）
- **carbs**：该食物碳水摄入（g）
- **fat**：该食物脂肪摄入（g）
- **protein**：该食物蛋白质摄入（g）
- **weight**：摄入重量（g），用于编辑时还原每 100g 营养数据
- **daily_total_intake**：当天总热量摄入（所有食物之和）
- **daily_total_tdee**：用户 TDEE（每日消耗）
- **daily_surplus**：当天热量盈亏（TDEE - 摄入，正数=缺口，负数=超标）
- **skipped**：是否跳过当天（yes/no）
- **跳过记录**：跳过当天时写入一条记录，营养素字段为空，skipped=yes

---

## 🔧 服务器配置

### 服务管理

```bash
# 查看服务状态
sudo systemctl status healthy-app

# 启动服务
sudo systemctl start healthy-app

# 停止服务
sudo systemctl stop healthy-app

# 重启服务
sudo systemctl restart healthy-app

# 查看日志
tail -f /tmp/healthy-app.log
```

### Nginx 反向代理

配置文件：`/etc/nginx/conf.d/idkal.conf`

```nginx
server {
    listen 80;
    server_name your_domain;

    # 健身记录 - 前端页面
    location /healthy {
        proxy_pass http://127.0.0.1:5001;
        ...
    }

    # 健身记录 - API
    location /api/healthy {
        proxy_pass http://127.0.0.1:5001;
        ...
    }

    # 问卷项目 - 默认路由
    location / {
        proxy_pass http://127.0.0.1:5000;
        ...
    }
}
```

**路由规则**：
- `/` → 问卷项目（端口 5000）
- `/healthy/` → 健身记录前端（端口 5001）
- `/api/healthy/` → 健身记录 API（端口 5001）

---

## 🚀 部署步骤

### 首次部署

```bash
# 1. 进入项目目录
cd /home/admin/.openclaw/workspace/myweb/healthy

# 2. 安装依赖
pip3 install flask

# 3. 启动应用
python3 app.py

# 4. 配置 Nginx（已完成）
# 配置文件已在 /etc/nginx/conf.d/idkal.conf

# 5. 重载 Nginx
sudo nginx -s reload

# 6. 设置 systemd 服务
sudo cp healthy-app.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable healthy-app
sudo systemctl start healthy-app
```

### 日常更新

```bash
# 修改代码后重启服务
sudo systemctl restart healthy-app

# 或手动重启
pkill -f "python3 app.py"
cd /home/admin/.openclaw/workspace/myweb/healthy
python3 app.py > /tmp/healthy-app.log 2>&1 &
```

---

## 📝 管理操作

### 添加新账号

编辑 `data/accounts.csv`，追加一行：
```csv
username
OYHL
User2
NewUser
```

### 添加常见食物

方式一：通过网页端"添加常见食物"功能（推荐）  
方式二：直接编辑 `data/foods.csv`：
```csv
name,caloriesPer100,carbsPer100,fatPer100,proteinPer100
米饭,130,28.7,0.3,2.6
新食物,100,20,5,10
```

### 查看饮食记录

直接查看 `data/daily_records.csv`，或用 Excel/Numbers 打开分析。

### 编辑食物记录

通过 API：`PUT /api/healthy/daily/<username>/<date>/record/<record_id>`

请求体：
```json
{
  "food_name": "米饭",
  "calories": 39,
  "carbs": 8.61,
  "fat": 0.09,
  "protein": 0.78,
  "weight": 30
}
```

### 删除食物记录

通过 API：`DELETE /api/healthy/daily/<username>/<date>/record/<record_id>`

---

## ⚠️ 注意事项

1. **CSV 并发**：使用文件锁（fcntl）防止并发写入冲突
2. **数据备份**：定期备份 `data/` 目录下所有 CSV 文件
3. **食物不可删除**：食物库只增不减，避免历史数据引用失效
4. **重名处理**：添加重名食物需加序号（如"米饭2"）
5. **跳过记录**：跳过当天会写入 CSV，营养素字段为空

---

## 📞 联系方式

- **项目负责人**：htq
- **服务器 IP**：（已隐藏）
- **项目路径**：`/home/admin/.openclaw/workspace/myweb/healthy/`

---

**最后更新**：2026-04-29
