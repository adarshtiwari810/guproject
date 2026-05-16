from django.db import models
from django.utils.safestring import mark_safe


# Create your models here.
# snehajotapota
# 001

class registration(models.Model):
    name=models.CharField(max_length=30)
    email=models.EmailField()
    phone=models.BigIntegerField()
    password=models.CharField(max_length=30)
    address=models.TextField()
    dp=models.ImageField(upload_to='photos')
    gender=models.CharField(max_length=30)
    timestamp=models.DateTimeField(auto_now_add='True')
    def photo(self):
        return mark_safe('<img src={} width="100">'.format(self.dp.url))

    def __str__(self):
        return self.name

class category(models.Model):
    name=models.CharField(max_length=30)
    image=models.ImageField()
    des=models.TextField()
    def __str__(self):
        return self.name


class course(models.Model):
    name=models.CharField(max_length=255)
    cat_id=models.ForeignKey(category,on_delete=models.CASCADE)
    price=models.IntegerField()
    detail=models.TextField()
    image=models.ImageField(upload_to='photos')
    validity=models.TextField()
    description = models.TextField()


    def __str__(self):
        return self.name

class cart(models.Model):
    user_id=models.ForeignKey(registration,on_delete=models.CASCADE)
    product_id=models.ForeignKey(course,on_delete=models.CASCADE)
    totalamount=models.FloatField()
    quantity=models.IntegerField()
    status=models.BooleanField(default=False)
    orderid=models.IntegerField() # default - 0, update orderid after placing order



class orderdata(models.Model):
    user_id=models.ForeignKey(registration,on_delete=models.CASCADE)
    totalamount=models.FloatField()
    phone=models.BigIntegerField()
    address=models.TextField()
    paymode=models.CharField(max_length= 50)
    status=models.BooleanField(default=True)
    razorpay_order_id=models.CharField(max_length=255,null=True,blank=True)
    timestamp=models.DateTimeField(auto_now_add=True)


class payment(models.Model):
    transaction_id=models.CharField(max_length=30)
    product_id=models.ForeignKey(course,on_delete=models.CASCADE)
    order_id=models.ForeignKey(orderdata,on_delete=models.CASCADE)
    user_id=models.ForeignKey(registration, on_delete=models.CASCADE)
    dateofpayment=models.DateTimeField(auto_now_add='True')
    status=models.CharField(max_length=30)
    amount=models.FloatField()
    paymentmethod=models.CharField(max_length=30)

class feedback(models.Model):
    user_id=models.ForeignKey(registration,on_delete=models.CASCADE)
    product_id=models.ForeignKey(course,on_delete=models.CASCADE)
    rating=models.IntegerField()
    review=models.CharField(max_length=30)
    feedbackdatetime=models.DateTimeField(auto_now_add='True')

class inquiry(models.Model):
    message=models.TextField()
    contact=models.BigIntegerField()
    username=models.CharField(max_length=30)

class contactus(models.Model):
    Name=models.CharField(max_length=30)
    email=models.EmailField()
    subject=models.CharField(max_length=30)
    phone=models.BigIntegerField()
    message=models.TextField()

class student(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    course = models.CharField(max_length=100)
    image = models.ImageField(upload_to='students/')
    passport_number = models.CharField(max_length=30, blank=True, null=True)
    nationality = models.CharField(max_length=50, blank=True, null=True,
        default='enrolled',
        choices=[('INDIA', 'india'), ('IRAN', 'iran'), ('BRAZIL', 'brazil'),('NORTH KOREA', 'north korea'), ('SYRIA', 'syria'), ('CHINA', 'china'), ('USA', 'usa')]
    )
    dob = models.DateField(blank=True, null=True)
    enrollment_status = models.CharField(
        max_length=20,
        default='enrolled',
        choices=[('enrolled', 'Enrolled'), ('active', 'Active'), ('inactive', 'Inactive')]
    )
    description=models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name
class StudentSubmission(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('VALIDATED', 'Validated'),
        ('REJECTED', 'Rejected'),
        ('SENT_TO_AMS', 'Sent to AMS'),
        ('FAILED', 'Failed'),
    ]
    student_data = models.JSONField()                     # original incoming data
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    discount_eligible = models.BooleanField(default=False)
    discount_percentage = models.IntegerField(null=True, blank=True)
    ams_discount_id = models.CharField(max_length=50, null=True, blank=True)
    ams_response = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Submission {self.id} - {self.status}"


















