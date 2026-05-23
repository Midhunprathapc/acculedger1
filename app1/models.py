from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser
from dateutil.relativedelta import relativedelta


class CustomUser(AbstractUser):

    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('DISTRIBUTOR', 'Distributor'),
        ('COMPANY', 'Company'),
        ('STAFF', 'Staff'),
    )

    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    phone = models.CharField(max_length=15, unique=True,null=True,blank=True)

    payment_terms = models.ForeignKey(
        'PaymentTerm',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    distributor_code = models.CharField(max_length=20, null=True, blank=True)
    company_code = models.CharField(max_length=20, null=True, blank=True)

    is_contract_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.username} ({self.role})"



class PaymentTerm(models.Model):
    TERM_TYPE_CHOICES = (
        ("month", "Month"),
        ("year", "Year"),
    )

    term_type = models.CharField(max_length=10, choices=TERM_TYPE_CHOICES)
    value = models.PositiveIntegerField()
    days = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.value} {self.term_type}"
class DistributorDocument(models.Model):
    distributor = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="documents"
    )
    file = models.FileField(upload_to="distributor_documents/")

    def __str__(self):
        return f"Document - {self.distributor.username}"
from datetime import timedelta
from django.utils.timezone import now


class DistributorContract(models.Model):
    distributor = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="contract"
    )
    start_date = models.DateField(default=now)
    end_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.end_date and self.distributor.payment_terms:
            term = self.distributor.payment_terms

            if term.term_type == "month":
                self.end_date = self.start_date + relativedelta(months=term.value)
            elif term.term_type == "year":
                self.end_date = self.start_date + relativedelta(years=term.value)

            # 🔹 subtract 1 day (business rule)
            self.end_date += relativedelta(days=1)

        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.distributor.username} contract"

class Module(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name
class SubModule(models.Model):
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="submodules"
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.module.name} - {self.name}"

    
class CompanyProfile(models.Model):

    INDUSTRY_CHOICES = [
        ("Consultants", "Consultants / Doctors / Lawyers"),
        ("Accounting", "Accounting Services"),
        ("IT", "Information Technology"),
        ("Manufacturing", "Manufacturing"),
        ("Professional", "Professional / Scientific / Technical"),
        ("Restaurant", "Restaurant / Bar"),
        ("Retail", "Retail"),
        ("Finance", "Other Financial Services"),
    ]

    COMPANY_TYPE_CHOICES = [
        ("Private", "Private Limited Company"),
        ("Public", "Public Limited Company"),
        ("Joint", "Joint Venture Company"),
        ("Partnership", "Partnership Firm"),
        ("OPC", "One Person Company"),
        ("Branch", "Branch Office"),
        ("NGO", "Non-Government Organization"),
    ]

    PAYMENT_PREF_CHOICES = [
        ("Cash", "Cash"),
        ("Cheque", "Cheque"),
        ("Card", "Credit/Debit Card"),
        ("Bank", "Bank Transfer"),
        ("Paypal", "PayPal / Other"),
    ]

    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="company_profile"
    )

    legal_service_name = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)
    address = models.TextField()
    pincode = models.CharField(max_length=10)
    state = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)

    industry = models.CharField(max_length=50, choices=INDUSTRY_CHOICES)
    company_type = models.CharField(max_length=50, choices=COMPANY_TYPE_CHOICES)

    has_accountant = models.BooleanField(default=False)
    payment_preference = models.CharField(max_length=20, choices=PAYMENT_PREF_CHOICES)

    registered_by_distributor = models.BooleanField(default=False)
    distributor = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="companies"
    )


    def __str__(self):
        return self.company_name

class CompanyModule(models.Model):
    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="company_modules" 
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE)
    submodules = models.ManyToManyField(SubModule, blank=True)

class StaffProfile(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="staff_profile"
    )
    attachment = models.FileField(upload_to="staff_documents/")
    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="staffs"
    )

    def __str__(self):
        return self.user.username


