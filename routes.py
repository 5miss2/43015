from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, login_required, logout_user, current_user
from datetime import datetime, timedelta
from extensions import db
from models import *
import random
import string

main = Blueprint('main', __name__)

def generate_order_number():
    """生成订单号: FL + 日期(8位) + 随机数(4位)"""
    date_part = datetime.now().strftime('%Y%m%d')
    random_part = ''.join(random.choices(string.digits, k=4))
    return f'FL{date_part}{random_part}'

@main.route('/')
@main.route('/index')
@login_required
def index():
    """仪表盘 - 显示系统概览"""
    today = datetime.utcnow().date()
    
    today_orders = Order.query.filter(
        db.func.date(Order.order_date) == today
    ).count()
    
    pending_orders = Order.query.filter(
        Order.status.in_(['pending', 'confirmed', 'production', 'ready', 'delivering'])
    ).count()
    
    today_sales = db.session.query(db.func.sum(Order.total_amount)).filter(
        db.func.date(Order.order_date) == today,
        Order.status.notin_(['cancelled'])
    ).scalar() or 0
    
    recent_orders = Order.query.order_by(Order.order_date.desc()).limit(10).all()
    
    pending_delivery = Order.query.filter(
        Order.status.in_(['ready', 'delivering'])
    ).all()
    
    pending_after_sales = AfterSales.query.filter(
        AfterSales.status.in_(['pending', 'investigating'])
    ).count()
    
    return render_template('index.html',
                          today_orders=today_orders,
                          pending_orders=pending_orders,
                          today_sales=today_sales,
                          recent_orders=recent_orders,
                          pending_delivery=pending_delivery,
                          pending_after_sales=pending_after_sales)

@main.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('登录成功！', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误！', 'danger')
    
    return render_template('login.html')

@main.route('/logout')
@login_required
def logout():
    """登出"""
    logout_user()
    flash('已成功登出！', 'info')
    return redirect(url_for('main.login'))

# ==================== 花材管理 ====================
@main.route('/materials')
@login_required
def materials():
    """花材列表"""
    materials = FlowerMaterial.query.order_by(FlowerMaterial.updated_at.desc()).all()
    return render_template('materials/list.html', materials=materials)

@main.route('/materials/add', methods=['GET', 'POST'])
@login_required
def add_material():
    """添加花材"""
    if request.method == 'POST':
        material = FlowerMaterial(
            name=request.form.get('name'),
            category=request.form.get('category'),
            unit=request.form.get('unit'),
            stock_quantity=int(request.form.get('stock_quantity')),
            unit_price=float(request.form.get('unit_price')),
            supplier=request.form.get('supplier'),
            notes=request.form.get('notes')
        )
        if request.form.get('expiry_date'):
            material.expiry_date = datetime.strptime(request.form.get('expiry_date'), '%Y-%m-%d')
        
        db.session.add(material)
        db.session.commit()
        flash('花材添加成功！', 'success')
        return redirect(url_for('main.materials'))
    
    categories = ['玫瑰', '百合', '康乃馨', '向日葵', '郁金香', '洋桔梗', '满天星', '其他']
    units = ['枝', '束', '朵', '盒', '扎']
    return render_template('materials/form.html', categories=categories, units=units, material=None)

@main.route('/materials/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_material(id):
    """编辑花材"""
    material = FlowerMaterial.query.get_or_404(id)
    
    if request.method == 'POST':
        material.name = request.form.get('name')
        material.category = request.form.get('category')
        material.unit = request.form.get('unit')
        material.stock_quantity = int(request.form.get('stock_quantity'))
        material.unit_price = float(request.form.get('unit_price'))
        material.supplier = request.form.get('supplier')
        material.notes = request.form.get('notes')
        
        if request.form.get('expiry_date'):
            material.expiry_date = datetime.strptime(request.form.get('expiry_date'), '%Y-%m-%d')
        
        db.session.commit()
        flash('花材信息更新成功！', 'success')
        return redirect(url_for('main.materials'))
    
    categories = ['玫瑰', '百合', '康乃馨', '向日葵', '郁金香', '洋桔梗', '满天星', '其他']
    units = ['枝', '束', '朵', '盒', '扎']
    return render_template('materials/form.html', categories=categories, units=units, material=material)

@main.route('/materials/<int:id>/delete', methods=['POST'])
@login_required
def delete_material(id):
    """删除花材"""
    material = FlowerMaterial.query.get_or_404(id)
    db.session.delete(material)
    db.session.commit()
    flash('花材删除成功！', 'success')
    return redirect(url_for('main.materials'))

# ==================== 产品管理 ====================
@main.route('/products')
@login_required
def products():
    """产品列表"""
    products = Product.query.order_by(Product.updated_at.desc()).all()
    return render_template('products/list.html', products=products)

@main.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    """添加产品"""
    if request.method == 'POST':
        product = Product(
            name=request.form.get('name'),
            category=request.form.get('category'),
            description=request.form.get('description'),
            price=float(request.form.get('price')),
            is_active=request.form.get('is_active') == 'on'
        )
        db.session.add(product)
        db.session.commit()
        
        material_ids = request.form.getlist('material_ids[]')
        quantities = request.form.getlist('quantities[]')
        
        for i, material_id in enumerate(material_ids):
            if material_id and quantities[i]:
                pm = ProductMaterial(
                    product_id=product.id,
                    material_id=int(material_id),
                    quantity=int(quantities[i])
                )
                db.session.add(pm)
        
        db.session.commit()
        flash('产品添加成功！', 'success')
        return redirect(url_for('main.products'))
    
    categories = ['生日花束', '情人节花束', '母亲节花束', '教师节花束', '婚礼花束', '商务用花', '慰问花束', '其他']
    materials = FlowerMaterial.query.all()
    return render_template('products/form.html', categories=categories, materials=materials, product=None)

@main.route('/products/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    """编辑产品"""
    product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.category = request.form.get('category')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.is_active = request.form.get('is_active') == 'on'
        
        ProductMaterial.query.filter_by(product_id=product.id).delete()
        
        material_ids = request.form.getlist('material_ids[]')
        quantities = request.form.getlist('quantities[]')
        
        for i, material_id in enumerate(material_ids):
            if material_id and quantities[i]:
                pm = ProductMaterial(
                    product_id=product.id,
                    material_id=int(material_id),
                    quantity=int(quantities[i])
                )
                db.session.add(pm)
        
        db.session.commit()
        flash('产品信息更新成功！', 'success')
        return redirect(url_for('main.products'))
    
    categories = ['生日花束', '情人节花束', '母亲节花束', '教师节花束', '婚礼花束', '商务用花', '慰问花束', '其他']
    materials = FlowerMaterial.query.all()
    return render_template('products/form.html', categories=categories, materials=materials, product=product)

@main.route('/products/<int:id>/delete', methods=['POST'])
@login_required
def delete_product(id):
    """删除产品"""
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('产品删除成功！', 'success')
    return redirect(url_for('main.products'))

# ==================== 订单管理 ====================
@main.route('/orders')
@login_required
def orders():
    """订单列表"""
    status = request.args.get('status', 'all')
    
    query = Order.query
    if status != 'all':
        query = query.filter_by(status=status)
    
    orders = query.order_by(Order.order_date.desc()).all()
    
    status_options = [
        ('all', '全部'),
        ('pending', '待接单'),
        ('confirmed', '已接单'),
        ('production', '制作中'),
        ('ready', '待配送'),
        ('delivering', '配送中'),
        ('delivered', '已签收'),
        ('cancelled', '已取消'),
        ('after_sales', '售后中')
    ]
    
    return render_template('orders/list.html', orders=orders, status=status, status_options=status_options)

@main.route('/orders/add', methods=['GET', 'POST'])
@login_required
def add_order():
    """添加订单（在线接单）"""
    if request.method == 'POST':
        customer = Customer.query.filter_by(phone=request.form.get('customer_phone')).first()
        if not customer:
            customer = Customer(
                name=request.form.get('customer_name'),
                phone=request.form.get('customer_phone'),
                address=request.form.get('customer_address'),
                email=request.form.get('customer_email')
            )
            db.session.add(customer)
            db.session.commit()
        
        order = Order(
            order_number=generate_order_number(),
            customer_id=customer.id,
            delivery_address=request.form.get('delivery_address'),
            recipient_name=request.form.get('recipient_name'),
            recipient_phone=request.form.get('recipient_phone'),
            total_amount=float(request.form.get('total_amount')),
            discount_amount=float(request.form.get('discount_amount', 0)),
            payment_method=request.form.get('payment_method'),
            customer_notes=request.form.get('customer_notes')
        )
        
        if request.form.get('delivery_date'):
            order.delivery_date = datetime.strptime(request.form.get('delivery_date'), '%Y-%m-%dT%H:%M')
        
        db.session.add(order)
        db.session.commit()
        
        product_ids = request.form.getlist('product_ids[]')
        quantities = request.form.getlist('quantities[]')
        unit_prices = request.form.getlist('unit_prices[]')
        
        for i, product_id in enumerate(product_ids):
            if product_id and quantities[i]:
                item = OrderItem(
                    order_id=order.id,
                    product_id=int(product_id),
                    quantity=int(quantities[i]),
                    unit_price=float(unit_prices[i]),
                    subtotal=int(quantities[i]) * float(unit_prices[i])
                )
                db.session.add(item)
        
        db.session.commit()
        flash(f'订单 {order.order_number} 创建成功！', 'success')
        return redirect(url_for('main.orders'))
    
    products = Product.query.filter_by(is_active=True).all()
    payment_methods = ['cash', 'wechat', 'alipay', 'card']
    return render_template('orders/form.html', products=products, payment_methods=payment_methods, order=None)

@main.route('/orders/<int:id>')
@login_required
def order_detail(id):
    """订单详情"""
    order = Order.query.get_or_404(id)
    return render_template('orders/detail.html', order=order)

@main.route('/orders/<int:id>/confirm', methods=['POST'])
@login_required
def confirm_order(id):
    """确认接单"""
    order = Order.query.get_or_404(id)
    if order.status == 'pending':
        order.status = 'confirmed'
        db.session.commit()
        flash('订单已确认！', 'success')
    else:
        flash('订单状态不正确，无法确认！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

@main.route('/orders/<int:id>/start_production', methods=['POST'])
@login_required
def start_production(id):
    """开始制作"""
    order = Order.query.get_or_404(id)
    if order.status == 'confirmed':
        order.status = 'production'
        
        production = Production(
            order_id=order.id,
            staff_id=current_user.id,
            status='in_progress'
        )
        db.session.add(production)
        db.session.commit()
        flash('已开始花束制作！', 'success')
    else:
        flash('订单状态不正确，无法开始制作！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

@main.route('/orders/<int:id>/complete_production', methods=['POST'])
@login_required
def complete_production(id):
    """完成制作"""
    order = Order.query.get_or_404(id)
    if order.status == 'production':
        order.status = 'ready'
        
        production = Production.query.filter_by(
            order_id=order.id,
            status='in_progress'
        ).first()
        if production:
            production.status = 'completed'
            production.end_time = datetime.utcnow()
        
        db.session.commit()
        flash('花束制作完成，等待配送！', 'success')
    else:
        flash('订单状态不正确，无法完成制作！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

@main.route('/orders/<int:id>/assign_delivery', methods=['POST'])
@login_required
def assign_delivery(id):
    """分配配送员"""
    order = Order.query.get_or_404(id)
    delivery_person_id = request.form.get('delivery_person_id')
    
    if order.status in ['ready', 'delivering']:
        delivery_person = User.query.get(delivery_person_id)
        if delivery_person:
            order.delivery_person_id = delivery_person_id
            order.status = 'delivering'
            
            delivery = Delivery(
                order_id=order.id,
                delivery_person_id=delivery_person_id,
                status='dispatched'
            )
            db.session.add(delivery)
            db.session.commit()
            flash(f'已分配配送员 {delivery_person.username}！', 'success')
        else:
            flash('配送员不存在！', 'danger')
    else:
        flash('订单状态不正确，无法分配配送！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

@main.route('/orders/<int:id>/confirm_delivery', methods=['POST'])
@login_required
def confirm_delivery(id):
    """确认签收"""
    order = Order.query.get_or_404(id)
    signature = request.form.get('signature')
    
    if order.status == 'delivering':
        order.status = 'delivered'
        
        delivery = Delivery.query.filter_by(
            order_id=order.id,
            status='dispatched'
        ).first()
        if delivery:
            delivery.status = 'delivered'
            delivery.actual_delivery_time = datetime.utcnow()
            delivery.signature = signature or order.recipient_name
        
        sales_record = SalesRecord(
            order_id=order.id,
            total_amount=order.total_amount,
            category=order.order_items[0].product.category if order.order_items else None
        )
        db.session.add(sales_record)
        
        db.session.commit()
        flash('订单已签收！', 'success')
    else:
        flash('订单状态不正确，无法签收！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

@main.route('/orders/<int:id>/cancel', methods=['POST'])
@login_required
def cancel_order(id):
    """取消订单"""
    order = Order.query.get_or_404(id)
    reason = request.form.get('reason', '')
    
    if order.status not in ['delivered', 'cancelled']:
        order.status = 'cancelled'
        order.internal_notes = (order.internal_notes or '') + f'\n取消原因: {reason}'
        db.session.commit()
        flash('订单已取消！', 'success')
    else:
        flash('该订单无法取消！', 'danger')
    return redirect(url_for('main.order_detail', id=id))

# ==================== 配送管理 ====================
@main.route('/deliveries')
@login_required
def deliveries():
    """配送列表"""
    status = request.args.get('status', 'all')
    
    query = Delivery.query
    if status != 'all':
        query = query.filter_by(status=status)
    
    deliveries = query.order_by(Delivery.dispatch_time.desc()).all()
    
    status_options = [
        ('all', '全部'),
        ('dispatched', '已派单'),
        ('en_route', '配送中'),
        ('delivered', '已送达'),
        ('failed', '配送失败')
    ]
    
    return render_template('deliveries/list.html', deliveries=deliveries, status=status, status_options=status_options)

# ==================== 售后管理工具函数 ====================
def create_after_sales_log(after_sale_id, action, old_status=None, new_status=None, notes=None, details=None):
    """创建售后处理日志"""
    log = AfterSalesLog(
        after_sales_id=after_sale_id,
        operator_id=current_user.id,
        action=action,
        old_status=old_status,
        new_status=new_status,
        notes=notes,
        details=details
    )
    db.session.add(log)
    return log

def get_status_display():
    """获取状态显示映射"""
    return {
        'pending': {'text': '待处理', 'class': 'bg-secondary', 'order': 1},
        'assigned': {'text': '已分配', 'class': 'bg-info', 'order': 2},
        'investigating': {'text': '调查中', 'class': 'bg-warning', 'order': 3},
        'negotiating': {'text': '协商中', 'class': 'bg-primary', 'order': 4},
        'resolved': {'text': '已解决', 'class': 'bg-success', 'order': 5},
        'rejected': {'text': '已拒绝', 'class': 'bg-danger', 'order': 6},
        'reopened': {'text': '重新开放', 'class': 'bg-dark', 'order': 0}
    }

def get_priority_display():
    """获取优先级显示映射"""
    return {
        'low': {'text': '低', 'class': 'bg-secondary', 'order': 1},
        'medium': {'text': '中', 'class': 'bg-primary', 'order': 2},
        'high': {'text': '高', 'class': 'bg-warning', 'order': 3},
        'urgent': {'text': '紧急', 'class': 'bg-danger', 'order': 4}
    }

def get_complaint_types():
    """获取投诉类型列表"""
    return [
        ('quality', '质量问题（鲜花不新鲜、枯萎等）'),
        ('damaged', '商品损坏（包装破损、挤压变形等）'),
        ('missing', '缺少商品（漏发、少发等）'),
        ('wrong_item', '送错商品（品种、数量错误等）'),
        ('delivery', '配送问题（延迟、地址错误等）'),
        ('price', '价格争议（标价与实收不符等）'),
        ('service', '服务态度（客服、配送员态度等）'),
        ('other', '其他问题')
    ]

# ==================== 售后管理路由 ====================
@main.route('/after_sales')
@login_required
def after_sales():
    """售后列表"""
    status = request.args.get('status', 'all')
    priority = request.args.get('priority', 'all')
    
    query = AfterSales.query
    if status != 'all':
        query = query.filter_by(status=status)
    if priority != 'all':
        query = query.filter_by(priority=priority)
    
    after_sales_list = query.order_by(
        db.case(
            (AfterSales.priority == 'urgent', 4),
            (AfterSales.priority == 'high', 3),
            (AfterSales.priority == 'medium', 2),
            (AfterSales.priority == 'low', 1),
            else_=0
        ).desc(),
        AfterSales.created_at.desc()
    ).all()
    
    status_options = [
        ('all', '全部'),
        ('pending', '待处理'),
        ('assigned', '已分配'),
        ('investigating', '调查中'),
        ('negotiating', '协商中'),
        ('resolved', '已解决'),
        ('rejected', '已拒绝')
    ]
    
    priority_options = [
        ('all', '全部优先级'),
        ('urgent', '紧急'),
        ('high', '高'),
        ('medium', '中'),
        ('low', '低')
    ]
    
    users = User.query.all()
    
    return render_template('after_sales/list.html', 
                          after_sales_list=after_sales_list, 
                          status=status, 
                          status_options=status_options,
                          priority=priority,
                          priority_options=priority_options,
                          status_display=get_status_display(),
                          priority_display=get_priority_display(),
                          users=users)

@main.route('/after_sales/<int:id>')
@login_required
def after_sales_detail(id):
    """售后详情"""
    after_sale = AfterSales.query.get_or_404(id)
    logs = AfterSalesLog.query.filter_by(after_sales_id=id).order_by(AfterSalesLog.created_at.asc()).all()
    users = User.query.all()
    
    return render_template('after_sales/detail.html',
                          after_sale=after_sale,
                          logs=logs,
                          status_display=get_status_display(),
                          priority_display=get_priority_display(),
                          users=users)

@main.route('/after_sales/add', methods=['GET', 'POST'])
@login_required
def add_after_sales():
    """添加售后申请"""
    if request.method == 'POST':
        order_id = request.form.get('order_id')
        order = Order.query.get(order_id)
        
        if order:
            after_sale = AfterSales(
                order_id=order.id,
                customer_id=order.customer_id,
                complaint_type=request.form.get('complaint_type'),
                description=request.form.get('description'),
                priority=request.form.get('priority', 'medium'),
                contact_person=request.form.get('contact_person'),
                contact_phone=request.form.get('contact_phone')
            )
            db.session.add(after_sale)
            
            order.status = 'after_sales'
            
            db.session.flush()
            
            create_after_sales_log(
                after_sale.id,
                action='create',
                new_status='pending',
                notes=f'创建售后申请，类型：{request.form.get("complaint_type")}',
                details=f'问题描述：{request.form.get("description")}'
            )
            
            db.session.commit()
            flash('售后申请已提交！', 'success')
            return redirect(url_for('main.after_sales_detail', id=after_sale.id))
        else:
            flash('订单不存在！', 'danger')
    
    orders = Order.query.filter(
        Order.status.notin_(['cancelled', 'after_sales'])
    ).all()
    
    return render_template('after_sales/form.html', 
                          orders=orders, 
                          complaint_types=get_complaint_types(),
                          priorities=get_priority_display().items(),
                          after_sale=None)

@main.route('/orders/<int:order_id>/after_sales', methods=['GET', 'POST'])
@login_required
def add_after_sales_from_order(order_id):
    """从订单详情页发起售后"""
    order = Order.query.get_or_404(order_id)
    
    if request.method == 'POST':
        after_sale = AfterSales(
            order_id=order.id,
            customer_id=order.customer_id,
            complaint_type=request.form.get('complaint_type'),
            description=request.form.get('description'),
            priority=request.form.get('priority', 'medium'),
            contact_person=request.form.get('contact_person'),
            contact_phone=request.form.get('contact_phone')
        )
        db.session.add(after_sale)
        
        order.status = 'after_sales'
        
        db.session.flush()
        
        create_after_sales_log(
            after_sale.id,
            action='create',
            new_status='pending',
            notes=f'从订单{order.order_number}创建售后申请',
            details=f'问题描述：{request.form.get("description")}'
        )
        
        db.session.commit()
        flash('售后申请已提交！', 'success')
        return redirect(url_for('main.after_sales_detail', id=after_sale.id))
    
    return render_template('after_sales/form.html',
                          order=order,
                          orders=[order],
                          complaint_types=get_complaint_types(),
                          priorities=get_priority_display().items(),
                          after_sale=None,
                          from_order=True)

@main.route('/after_sales/<int:id>/assign', methods=['POST'])
@login_required
def assign_after_sales(id):
    """分配售后处理人"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    assigned_to = request.form.get('assigned_to')
    if assigned_to:
        after_sale.assigned_to = int(assigned_to)
        after_sale.status = 'assigned'
        
        assignee = User.query.get(assigned_to)
        
        create_after_sales_log(
            after_sale.id,
            action='assign',
            old_status=old_status,
            new_status='assigned',
            notes=f'分配给 {assignee.username if assignee else "未知用户"} 处理',
            details=request.form.get('notes', '')
        )
        
        db.session.commit()
        flash('售后已分配处理人！', 'info')
    else:
        flash('请选择处理人！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/investigate', methods=['POST'])
@login_required
def investigate_after_sales(id):
    """开始调查"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    if old_status in ['pending', 'assigned', 'reopened']:
        after_sale.status = 'investigating'
        
        create_after_sales_log(
            after_sale.id,
            action='investigate',
            old_status=old_status,
            new_status='investigating',
            notes='开始调查',
            details=request.form.get('notes', '')
        )
        
        db.session.commit()
        flash('已开始调查！', 'info')
    else:
        flash('当前状态无法开始调查！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/negotiate', methods=['POST'])
@login_required
def negotiate_after_sales(id):
    """进入协商阶段"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    if old_status == 'investigating':
        after_sale.status = 'negotiating'
        
        create_after_sales_log(
            after_sale.id,
            action='negotiate',
            old_status=old_status,
            new_status='negotiating',
            notes='进入协商阶段',
            details=request.form.get('notes', '')
        )
        
        db.session.commit()
        flash('已进入协商阶段！', 'info')
    else:
        flash('当前状态无法进入协商阶段！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/resolve', methods=['POST'])
@login_required
def resolve_after_sales(id):
    """解决售后"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    if old_status in ['investigating', 'negotiating', 'reopened']:
        after_sale.status = 'resolved'
        after_sale.resolution = request.form.get('resolution', '')
        refund_amount = float(request.form.get('refund_amount', 0))
        after_sale.refund_amount = refund_amount
        
        if refund_amount > 0:
            after_sale.refund_status = 'pending'
        
        after_sale.handled_by = current_user.id
        after_sale.handled_at = datetime.utcnow()
        
        order = after_sale.order
        if order:
            order.status = 'delivered'
        
        create_after_sales_log(
            after_sale.id,
            action='resolve',
            old_status=old_status,
            new_status='resolved',
            notes=f'售后已解决，退款金额：¥{refund_amount:.2f}',
            details=f'处理方案：{request.form.get("resolution", "")}'
        )
        
        db.session.commit()
        flash('售后已解决！', 'success')
    else:
        flash('当前状态无法解决！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/reject', methods=['POST'])
@login_required
def reject_after_sales(id):
    """拒绝售后申请"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    if old_status in ['investigating', 'negotiating', 'reopened']:
        after_sale.status = 'rejected'
        after_sale.resolution = request.form.get('resolution', '')
        after_sale.handled_by = current_user.id
        after_sale.handled_at = datetime.utcnow()
        
        order = after_sale.order
        if order:
            order.status = 'delivered'
        
        create_after_sales_log(
            after_sale.id,
            action='reject',
            old_status=old_status,
            new_status='rejected',
            notes='售后申请被拒绝',
            details=f'拒绝原因：{request.form.get("resolution", "")}'
        )
        
        db.session.commit()
        flash('售后申请已拒绝！', 'warning')
    else:
        flash('当前状态无法拒绝！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/reopen', methods=['POST'])
@login_required
def reopen_after_sales(id):
    """重新开放售后"""
    after_sale = AfterSales.query.get_or_404(id)
    old_status = after_sale.status
    
    if old_status in ['resolved', 'rejected']:
        after_sale.status = 'reopened'
        
        create_after_sales_log(
            after_sale.id,
            action='reopen',
            old_status=old_status,
            new_status='reopened',
            notes='售后重新开放',
            details=request.form.get('notes', '')
        )
        
        order = after_sale.order
        if order:
            order.status = 'after_sales'
        
        db.session.commit()
        flash('售后已重新开放！', 'info')
    else:
        flash('只有已解决或已拒绝的售后才能重新开放！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/add_note', methods=['POST'])
@login_required
def add_after_sales_note(id):
    """添加内部备注"""
    after_sale = AfterSales.query.get_or_404(id)
    
    notes = request.form.get('notes', '')
    if notes:
        current_notes = after_sale.internal_notes or ''
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
        new_note = f'[{timestamp}] {current_user.username}: {notes}'
        after_sale.internal_notes = current_notes + '\n' + new_note if current_notes else new_note
        
        create_after_sales_log(
            after_sale.id,
            action='note',
            notes='添加内部备注',
            details=notes
        )
        
        db.session.commit()
        flash('备注已添加！', 'info')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/update_priority', methods=['POST'])
@login_required
def update_after_sales_priority(id):
    """更新优先级"""
    after_sale = AfterSales.query.get_or_404(id)
    
    old_priority = after_sale.priority
    new_priority = request.form.get('priority', 'medium')
    
    after_sale.priority = new_priority
    
    priority_map = get_priority_display()
    old_text = priority_map.get(old_priority, {}).get('text', old_priority)
    new_text = priority_map.get(new_priority, {}).get('text', new_priority)
    
    create_after_sales_log(
        after_sale.id,
        action='note',
        notes=f'优先级从"{old_text}"更改为"{new_text}"',
        details=request.form.get('notes', '')
    )
    
    db.session.commit()
    flash('优先级已更新！', 'info')
    
    return redirect(url_for('main.after_sales_detail', id=id))

@main.route('/after_sales/<int:id>/refund', methods=['POST'])
@login_required
def process_after_sales_refund(id):
    """处理退款"""
    after_sale = AfterSales.query.get_or_404(id)
    
    if after_sale.refund_status == 'pending':
        after_sale.refund_status = 'completed'
        
        create_after_sales_log(
            after_sale.id,
            action='refund',
            notes=f'退款已处理，金额：¥{after_sale.refund_amount:.2f}',
            details=request.form.get('notes', '')
        )
        
        db.session.commit()
        flash('退款已处理完成！', 'success')
    else:
        flash('当前退款状态无法处理！', 'warning')
    
    return redirect(url_for('main.after_sales_detail', id=id))

# ==================== 销售统计 ====================
@main.route('/sales_statistics')
@login_required
def sales_statistics():
    """销售统计"""
    today = datetime.utcnow().date()
    start_date = request.args.get('start_date', (today - timedelta(days=30)).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', today.strftime('%Y-%m-%d'))
    
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
    
    total_sales = db.session.query(db.func.sum(Order.total_amount)).filter(
        Order.order_date >= start_dt,
        Order.order_date < end_dt,
        Order.status.notin_(['cancelled'])
    ).scalar() or 0
    
    total_orders = Order.query.filter(
        Order.order_date >= start_dt,
        Order.order_date < end_dt,
        Order.status.notin_(['cancelled'])
    ).count()
    
    avg_order_amount = total_sales / total_orders if total_orders > 0 else 0
    
    category_stats = db.session.query(
        Product.category,
        db.func.count(OrderItem.id).label('count'),
        db.func.sum(OrderItem.subtotal).label('amount')
    ).join(OrderItem, OrderItem.product_id == Product.id
    ).join(Order, Order.id == OrderItem.order_id
    ).filter(
        Order.order_date >= start_dt,
        Order.order_date < end_dt,
        Order.status.notin_(['cancelled'])
    ).group_by(Product.category).all()
    
    daily_stats = db.session.query(
        db.func.date(Order.order_date).label('date'),
        db.func.count(Order.id).label('count'),
        db.func.sum(Order.total_amount).label('amount')
    ).filter(
        Order.order_date >= start_dt,
        Order.order_date < end_dt,
        Order.status.notin_(['cancelled'])
    ).group_by(db.func.date(Order.order_date)
    ).order_by('date').all()
    
    popular_products = db.session.query(
        Product.name,
        Product.category,
        db.func.sum(OrderItem.quantity).label('total_quantity'),
        db.func.sum(OrderItem.subtotal).label('total_amount')
    ).join(OrderItem, OrderItem.product_id == Product.id
    ).join(Order, Order.id == OrderItem.order_id
    ).filter(
        Order.order_date >= start_dt,
        Order.order_date < end_dt,
        Order.status.notin_(['cancelled'])
    ).group_by(Product.id
    ).order_by(db.desc('total_quantity')
    ).limit(10).all()
    
    return render_template('sales/statistics.html',
                          start_date=start_date,
                          end_date=end_date,
                          total_sales=total_sales,
                          total_orders=total_orders,
                          avg_order_amount=avg_order_amount,
                          category_stats=category_stats,
                          daily_stats=daily_stats,
                          popular_products=popular_products)

# ==================== 用户管理 ====================
@main.route('/users')
@login_required
def users():
    """用户列表"""
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('users/list.html', users=users)

@main.route('/users/add', methods=['GET', 'POST'])
@login_required
def add_user():
    """添加用户"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        
        if User.query.filter_by(username=username).first():
            flash('用户名已存在！', 'danger')
            return redirect(url_for('main.add_user'))
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已存在！', 'danger')
            return redirect(url_for('main.add_user'))
        
        user = User(
            username=username,
            email=email,
            role=request.form.get('role')
        )
        user.set_password(request.form.get('password'))
        
        db.session.add(user)
        db.session.commit()
        flash('用户添加成功！', 'success')
        return redirect(url_for('main.users'))
    
    roles = ['admin', 'staff', 'delivery']
    return render_template('users/form.html', roles=roles, user=None)

@main.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_user(id):
    """编辑用户"""
    user = User.query.get_or_404(id)
    
    if request.method == 'POST':
        user.username = request.form.get('username')
        user.email = request.form.get('email')
        user.role = request.form.get('role')
        
        if request.form.get('password'):
            user.set_password(request.form.get('password'))
        
        db.session.commit()
        flash('用户信息更新成功！', 'success')
        return redirect(url_for('main.users'))
    
    roles = ['admin', 'staff', 'delivery']
    return render_template('users/form.html', roles=roles, user=user)

# ==================== 客户管理 ====================
@main.route('/customers')
@login_required
def customers():
    """客户列表"""
    customers = Customer.query.order_by(Customer.created_at.desc()).all()
    return render_template('customers/list.html', customers=customers)
