from django.conf import settings
from django.contrib import messages
from django.shortcuts import render, redirect
import razorpay
from django.db.models import Sum, Q
from django.http import JsonResponse
from django.core.mail import send_mail
from myapp.models import StudentSubmission   # Mediator submissions ke liye
from myapp.services import check_immigration_rules  # agar student_detail mein use ho raha
from datetime import datetime                # edit_student mein DOB ke liye
from myapp.models import *

# -------------------- existing views (unchanged) --------------------
def index(request):
    allprode = course.objects.all()
    context = {'alldata': allprode}
    return render(request, 'index.html', context)

def signup(request):
    return render(request, 'sign-up.html')

def insertdata(request):
    # 🔒 Only allow POST requests – if someone opens /insert directly, redirect
    if request.method != 'POST':
        messages.error(request, 'Please fill the registration form first.')
        return redirect(signup)

    uname = request.POST.get('name')
    uemail = request.POST.get('email')
    uphone = request.POST.get('phone')
    upassword = request.POST.get('password')
    uaddress = request.POST.get('address')
    udp = request.FILES.get('dp')          # ✅ safe access, agar nahi mila to None
    ugender = request.POST.get('gender')

    if not udp:
        messages.error(request, 'Profile picture is required.')
        return redirect(signup)

    if registration.objects.filter(email=uemail).exists():
        messages.error(request, 'Account already exists with this email.')
        return redirect(signup)

    registration.objects.create(
        name=uname, email=uemail, phone=uphone,
        password=upassword, address=uaddress,
        dp=udp, gender=ugender
    )
    messages.success(request, 'Registration successful! Please login.')
    return redirect(signin)

def signin(request):
    return render(request, 'sign-in.html')

def verifyuser(request):
    uemail = request.POST.get('name')
    upassword = request.POST.get('password')
    try:
        userdata = registration.objects.get(email=uemail, password=upassword)
        request.session['login_id'] = userdata.id
        request.session['login_email'] = userdata.email
        request.session['login_name'] = userdata.name
        return redirect(index)
    except registration.DoesNotExist:
        messages.error(request, 'Invalid email or password.')
        return redirect(signin)

def shop(request):
    allprode = course.objects.all()
    allcat = category.objects.all()
    best_sellers = course.objects.annotate(
        total_sold=Sum('cart__quantity', filter=Q(cart__status=True))
    ).filter(total_sold__gt=0).order_by('-total_sold')[:10]
    context = {
        'alldata': allprode,
        'allcat': allcat,
        'best_sellers': best_sellers,
        'title': 'Best Selling Products'
    }
    return render(request, 'shop.html', context)

def filter_products(request):
    category_id = request.POST.get('category_id')
    allcat = category.objects.all()
    best_sellers = course.objects.annotate(
        total_sold=Sum('cart__quantity', filter=Q(cart__status=True))
    ).filter(total_sold__gt=0).order_by('-total_sold')[:10]
    products = course.objects.filter(cat_id=category_id) if category_id else course.objects.all()
    return render(request, 'shop.html', {
        'alldata': products, 'allcat': allcat,
        'best_sellers': best_sellers, 'title': 'Best Selling Products'
    })

def productsearch(request):
    query = request.GET.get('q')
    results = course.objects.filter(name__icontains=query) if query else course.objects.none()
    return render(request, 'shop.html', {'alldata': results, 'query': query})

def logout(request):
    try:
        del request.session['login_id']
        del request.session['login_name']
        del request.session['login_email']
        messages.success(request, 'Logged out successfully.')
    except KeyError:
        pass
    return redirect(index)

def prodetails(request, pid):
    user_id = request.session.get('login_id')
    if not user_id:
        messages.error(request, 'Please login first.')
        return redirect(signin)

    prodata = course.objects.get(id=pid)
    if request.method == "POST":
        current_user = registration.objects.get(id=user_id)
        qty = int(request.POST.get("qty", 1))
        ftotal = int(prodata.price) * qty
        address = request.POST.get("address")
        phone = request.POST.get("phone")
        payment_mode = request.POST.get("paymode")

        if payment_mode == "offline":
            order = orderdata.objects.create(
                user_id=current_user, totalamount=ftotal,
                phone=phone, address=address, paymode="Offline"
            )
            send_mail(
                'Order Confirmation',
                f"Dear {current_user.name}, your offline order (ID: {order.id}) has been placed.",
                settings.EMAIL_HOST_USER,
                [current_user.email],
                fail_silently=True
            )
            messages.success(request, "Order placed successfully!")
            return redirect(index)
        else:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_SECRET_KEY))
            order_amount = int(ftotal) * 100
            razorpay_order = client.order.create({
                "amount": order_amount, "currency": "INR",
                "receipt": f"order_rcptid_{user_id}", "payment_capture": "1"
            })
            orderdata.objects.create(
                user_id=current_user, totalamount=ftotal,
                phone=phone, address=address, paymode="Online",
                razorpay_order_id=razorpay_order['id']
            )
            return render(request, "payment.html", {
                "razorpay_order_id": razorpay_order['id'],
                "amount": order_amount,
                "key": settings.RAZORPAY_KEY_ID,
                "currency": "INR",
                'status': True
            })

    return render(request, 'shopdetails.html', {
        'singledata': prodata, 'total': prodata.price
    })

def userdata(request):
    user_id = request.session.get('login_id')
    if not user_id:
        messages.error(request, 'Please login first.')
        return redirect(signin)
    user = registration.objects.get(id=user_id)
    return render(request, 'userdetails.html', {'data': user})

def editprofile(request):
    uid = request.session.get('login_id')
    if not uid:
        return redirect(signin)
    fetchdata = registration.objects.get(id=uid)
    return render(request, 'editprofile.html', {'data': fetchdata})

def update(request):
    if request.method != 'POST':
        return redirect('editprofile')
    uid = request.session.get('login_id')
    obj = registration.objects.get(id=uid)
    obj.name = request.POST.get('name')
    obj.email = request.POST.get('email')
    obj.password = request.POST.get('password')
    obj.phone = request.POST.get('phone')
    obj.address = request.POST.get('address')
    if 'dp' in request.FILES:
        obj.dp = request.FILES['dp']
    obj.save()
    return redirect(userdata)

def showcart(request):
    user_id = request.session.get('login_id')    # ✅ safe, no KeyError
    if not user_id:
        messages.error(request, 'Please login first to view your cart.')
        return redirect(signin)

    allcartdata = cart.objects.filter(user_id=user_id, status=0, orderid=0)
    total = sum(i.totalamount for i in allcartdata)
    return render(request, 'cart.html', {'allcartdata': allcartdata, 'total': total})

def insertcart(request):
    user_id = request.session.get('login_id')
    if not user_id:
        return redirect(signin)
    pro_id = request.POST.get('pid')
    qty = request.POST.get('qty')
    amount = request.POST.get('pprice')
    total = float(qty) * float(amount)
    cart.objects.create(
        user_id=registration(id=user_id),
        product_id=course(id=pro_id),
        quantity=qty, totalamount=total,
        status=0, orderid=0
    )
    messages.success(request, 'Product added to cart successfully')
    return redirect(shop)

def removecartiteam(request, rid):
    cart.objects.get(id=rid).delete()
    return redirect(showcart)

def increase(request, iid):
    item = cart.objects.get(id=iid)
    item.quantity += 1
    item.totalamount += item.product_id.price
    item.save()
    return redirect(showcart)

def decrease(request, did):
    item = cart.objects.get(id=did)
    if item.quantity == 1:
        item.delete()
    else:
        item.quantity -= 1
        item.totalamount -= item.product_id.price
        item.save()
    return redirect(showcart)

def placeorder(request):
    user_id = request.session.get('login_id')
    if not user_id:
        return redirect(signin)
    current_user = registration.objects.get(id=user_id)
    ftotal = request.POST.get("total")
    address = request.POST.get("address")
    phone = request.POST.get("phone")
    payment_mode = request.POST.get("paymode")

    if payment_mode == "offline":
        order = orderdata.objects.create(
            user_id=current_user, totalamount=ftotal,
            phone=phone, address=address, paymode="Offline"
        )
        cart_items = cart.objects.filter(user_id=user_id, status=0)
        for item in cart_items:
            item.status = 1
            item.orderid = order.id
            item.save()
        send_mail(
            'Order Confirmation',
            f"Dear {current_user.name}, your offline order (ID: {order.id}) has been placed.",
            settings.EMAIL_HOST_USER,
            [current_user.email],
            fail_silently=True
        )
        messages.success(request, "Order Placed Successfully")
        return redirect(index)
    else:
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_SECRET_KEY))
        order_amount = int(float(ftotal) * 100)
        razorpay_order = client.order.create({
            "amount": order_amount, "currency": "INR",
            "receipt": f"order_rcptid_{user_id}", "payment_capture": "1"
        })
        order = orderdata.objects.create(
            user_id=current_user, totalamount=ftotal,
            phone=phone, address=address, paymode="Online",
            razorpay_order_id=razorpay_order['id']
        )
        cart_items = cart.objects.filter(user_id=user_id, status=0)
        for item in cart_items:
            item.status = 1
            item.orderid = order.id
            item.save()
        return render(request, "payment.html", {
            "razorpay_order_id": razorpay_order['id'],
            "amount": order_amount,
            "key": settings.RAZORPAY_KEY_ID,
            "currency": "INR"
        })

def payment_success(request):
    return redirect(index)

def manageorder(request):
    uid = request.session.get('login_id')
    if not uid:
        return redirect(signin)
    orders = orderdata.objects.filter(user_id=uid, status=1)
    return render(request, 'manageorder.html', {'orderdataa': orders})

def orderdetails(request, oid):
    detaildata = cart.objects.filter(orderid=oid)
    total = sum(i.totalamount for i in detaildata)
    return render(request, 'orderdetails.html', {'detaildata': detaildata, 'total': total})

def best_selling_products(request):
    best_sellers = course.objects.annotate(
        total_sold=Sum('cart__quantity', filter=Q(cart__status=True))
    ).filter(total_sold__gt=0).order_by('-total_sold')[:10]
    return render(request, 'shop.html', {'best_sellers': best_sellers})

def contactdata(request):
    return render(request, 'contact.html')

# def contactMessage(request):
#     pname = request.POST.get('name')
#     pemail = request.POST.get('email')
#     psubject = request.POST.get('msg_subject')
#     pphone = request.POST.get('phone_number')
#     pmessage = request.POST.get('message')
#     contactpage.objects.create(
#         Name=pname, email=pemail, subject=psubject,
#         phone=pphone, message=pmessage
#     )
#     return redirect('contactdata')

def about(request):
    return render(request, 'about.html')

def some_view(request):
    cart_count = 0
    if request.session.get('login_id'):
        cart_count = cart.objects.filter(
            user_id=request.session['login_id'], status=False
        ).count()
    return render(request, 'base.html', {'cart_count': cart_count})

def get_cart_count(request):
    count = 0
    if request.session.get('login_id'):
        count = cart.objects.filter(
            user_id=request.session['login_id'], status=False
        ).count()
    return JsonResponse({'count': count})

def student_list(request):
    students = student.objects.all()
    return render(request, 'student.html', {'students': students})

def student_detail(request, sid):
    stud = student.objects.get(id=sid)
    message = None

    if request.method == 'POST':
        student_data = {
            'name': stud.name,
            'email': stud.email,
            'course': stud.course,
            'university_id': f'UNI-{stud.id:04d}',
            'passport_number': stud.passport_number or '',
            'nationality': stud.nationality or '',
            'dob': str(stud.dob) if stud.dob else '',
            'enrollment_status': stud.enrollment_status or 'enrolled',
        }

        eligible, discount, reason = check_immigration_rules(student_data)
        status = 'VALIDATED' if eligible else 'REJECTED'

        submission = StudentSubmission.objects.create(
            student_data=student_data,
            status=status,
            discount_eligible=eligible,
            discount_percentage=discount if eligible else None
        )

        if eligible:
            message = f'✅ Eligible for {discount}% discount. Submission #{submission.id} saved.'
        else:
            message = f'❌ Not eligible: {reason}. Submission #{submission.id} saved.'

    return render(request, 'student_detail.html', {
        'student': stud,
        'message': message
    })
def mediator_submissions(request):
    submissions = StudentSubmission.objects.all().order_by('-created_at')
    return render(request, 'mediator_submissions.html', {'submissions': submissions})
def edit_student(request, sid):
    stud = student.objects.get(id=sid)

    if request.method == 'POST':
        stud.name = request.POST.get('name')
        stud.email = request.POST.get('email')
        stud.course = request.POST.get('course')
        stud.passport_number = request.POST.get('passport_number')
        stud.nationality = request.POST.get('nationality')

        dob_str = request.POST.get('dob')
        if dob_str:
            from datetime import datetime
            stud.dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
        else:
            stud.dob = None

        stud.enrollment_status = request.POST.get('enrollment_status')
        stud.description = request.POST.get('description')   # agar aapne add kiya hai

        if 'image' in request.FILES:
            stud.image = request.FILES['image']

        stud.save()
        messages.success(request, 'Student details updated successfully!')
        return redirect(student_detail, sid=stud.id)

    return render(request, 'edit_student.html', {'student': stud})