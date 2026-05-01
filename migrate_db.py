import sqlite3
import os

db_path = 'flower_shop.db'

if not os.path.exists(db_path):
    instance_path = os.path.join('instance', 'flower_shop.db')
    if os.path.exists(instance_path):
        db_path = instance_path
    else:
        print('数据库文件未找到，需要重新创建。')
        print('如果这是首次运行，直接运行 app.py 即可。')
        print('如果有现有数据，数据库文件可能在其他位置。')
        exit(0)

print(f'正在处理数据库: {db_path}')

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS after_sales_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            after_sales_id INTEGER NOT NULL,
            operator_id INTEGER,
            action VARCHAR(50) NOT NULL,
            old_status VARCHAR(20),
            new_status VARCHAR(20),
            notes TEXT,
            details TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (after_sales_id) REFERENCES after_sales (id),
            FOREIGN KEY (operator_id) REFERENCES user (id)
        )
    ''')
    print('已创建 after_sales_log 表')
except Exception as e:
    print(f'创建 after_sales_log 表时出错: {e}')

columns_to_add = [
    ('priority', 'VARCHAR(20) DEFAULT "medium"'),
    ('refund_status', 'VARCHAR(20) DEFAULT "none"'),
    ('contact_person', 'VARCHAR(100)'),
    ('contact_phone', 'VARCHAR(20)'),
    ('evidence_images', 'TEXT'),
    ('assigned_to', 'INTEGER'),
    ('internal_notes', 'TEXT'),
]

cursor.execute("PRAGMA table_info(after_sales)")
existing_columns = [row[1] for row in cursor.fetchall()]

for col_name, col_def in columns_to_add:
    if col_name not in existing_columns:
        try:
            cursor.execute(f'ALTER TABLE after_sales ADD COLUMN {col_name} {col_def}')
            print(f'已添加列: {col_name}')
        except Exception as e:
            print(f'添加列 {col_name} 时出错: {e}')
    else:
        print(f'列已存在: {col_name}')

conn.commit()
conn.close()

print('数据库迁移完成！')
