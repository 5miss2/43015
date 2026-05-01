from extensions import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), nullable=False, default='staff')  # admin, staff, delivery
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class FlowerMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # 玫瑰, 百合, 康乃馨等
    unit = db.Column(db.String(20), nullable=False, default='枝')  # 枝, 束, 朵
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    supplier = db.Column(db.String(100))
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<FlowerMaterial {self.name}>'

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # 生日花束, 情人节花束, 母亲节花束等
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False, default=0.0)
    image_url = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 花束与花材的多对多关系
    materials = db.relationship('ProductMaterial', backref='product', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Product {self.name}>'

class ProductMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('flower_material.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    
    material = db.relationship('FlowerMaterial', backref='product_materials')
    
    def __repr__(self):
        return f'<ProductMaterial product_id={self.product_id}, material_id={self.material_id}>'

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255))
    email = db.Column(db.String(120))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    orders = db.relationship('Order', backref='customer', lazy=True)
    
    def __repr__(self):
        return f'<Customer {self.name}>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    
    # 订单信息
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    delivery_date = db.Column(db.DateTime)
    delivery_address = db.Column(db.String(255), nullable=False)
    recipient_name = db.Column(db.String(100), nullable=False)
    recipient_phone = db.Column(db.String(20), nullable=False)
    
    # 订单状态
    status = db.Column(db.String(20), nullable=False, default='pending')
    # pending: 待接单, confirmed: 已接单, production: 制作中, 
    # ready: 待配送, delivering: 配送中, delivered: 已签收, 
    # cancelled: 已取消, after_sales: 售后中
    
    # 价格信息
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    paid_amount = db.Column(db.Float, default=0.0)
    payment_method = db.Column(db.String(20))  # cash, wechat, alipay, card
    
    # 备注
    customer_notes = db.Column(db.Text)
    internal_notes = db.Column(db.Text)
    
    # 配送相关
    delivery_person_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    delivery_person = db.relationship('User', backref='delivery_orders')
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 订单项
    order_items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    # 制作记录
    productions = db.relationship('Production', backref='order', lazy=True)
    # 配送记录
    deliveries = db.relationship('Delivery', backref='order', lazy=True)
    # 售后记录
    after_sales = db.relationship('AfterSales', backref='order', lazy=True)
    
    def __repr__(self):
        return f'<Order {self.order_number}>'

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    notes = db.Column(db.Text)
    
    product = db.relationship('Product', backref='order_items')
    
    def __repr__(self):
        return f'<OrderItem order_id={self.order_id}, product_id={self.product_id}>'

class Production(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), nullable=False, default='in_progress')  # in_progress, completed, cancelled
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    staff = db.relationship('User', backref='productions')
    
    def __repr__(self):
        return f'<Production order_id={self.order_id}>'

class Delivery(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    delivery_person_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    dispatch_time = db.Column(db.DateTime, default=datetime.utcnow)
    estimated_delivery_time = db.Column(db.DateTime)
    actual_delivery_time = db.Column(db.DateTime)
    
    status = db.Column(db.String(20), nullable=False, default='dispatched')
    # dispatched: 已派单, en_route: 配送中, delivered: 已送达, failed: 配送失败
    
    signature = db.Column(db.String(100))  # 签收人
    delivery_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    delivery_person = db.relationship('User', backref='deliveries')
    
    def __repr__(self):
        return f'<Delivery order_id={self.order_id}>'

class AfterSales(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    
    complaint_type = db.Column(db.String(50), nullable=False)
    # quality: 质量问题, delivery: 配送问题, wrong_item: 送错商品, 
    # missing: 缺少商品, damaged: 商品损坏, other: 其他
    
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    # pending: 待处理, assigned: 已分配, investigating: 调查中, 
    # negotiating: 协商中, resolved: 已解决, rejected: 已拒绝, reopened: 重新开放
    
    priority = db.Column(db.String(20), default='medium')
    # low: 低, medium: 中, high: 高, urgent: 紧急
    
    resolution = db.Column(db.Text)
    refund_amount = db.Column(db.Float, default=0.0)
    refund_status = db.Column(db.String(20), default='none')
    # none: 无退款, pending: 待退款, completed: 已退款
    
    contact_person = db.Column(db.String(100))
    contact_phone = db.Column(db.String(20))
    evidence_images = db.Column(db.Text)
    
    assigned_to = db.Column(db.Integer, db.ForeignKey('user.id'))
    handled_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    handled_at = db.Column(db.DateTime)
    
    internal_notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    handler = db.relationship('User', backref='handled_after_sales', foreign_keys=[handled_by])
    assignee = db.relationship('User', backref='assigned_after_sales', foreign_keys=[assigned_to])
    
    logs = db.relationship('AfterSalesLog', backref='after_sale', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<AfterSales order_id={self.order_id}>'

class AfterSalesLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    after_sales_id = db.Column(db.Integer, db.ForeignKey('after_sales.id'), nullable=False)
    
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(50), nullable=False)
    # create: 创建, assign: 分配, investigate: 开始调查, negotiate: 协商, 
    # resolve: 解决, reject: 拒绝, reopen: 重新开放, note: 添加备注, refund: 退款
    
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20))
    
    notes = db.Column(db.Text)
    details = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    operator = db.relationship('User', backref='after_sales_logs')
    
    def __repr__(self):
        return f'<AfterSalesLog after_sales_id={self.after_sales_id} action={self.action}>'

class SalesRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    profit = db.Column(db.Float, default=0.0)
    category = db.Column(db.String(50))
    
    order = db.relationship('Order', backref='sales_record', uselist=False)
    
    def __repr__(self):
        return f'<SalesRecord order_id={self.order_id}>'
