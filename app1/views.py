from django.shortcuts import render,redirect

# Create your views here.
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse,HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required

from .models import CustomUser, PaymentTerm, DistributorContract, DistributorDocument
from .models import CompanyProfile,CompanyModule,Module,SubModule
from .models import StaffProfile
from django.db.models import ProtectedError

# Landing page
def landingpage(re):
    return render(re,'landingpage.html')

# login 
def loginpage(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, "Invalid username or password")
            return redirect('loginpage')

        # ✅ Superuser always allowed
        if user.is_superuser:
            login(request, user)
            return redirect('admin_dashboard')

        # ❌ Block non-approved users
        if user.status != 'APPROVED':
            if user.status == 'PENDING':
                messages.warning(request, "Your account is pending approval")
            elif user.status == 'REJECTED':
                messages.error(request, "Your registration was rejected")
            elif user.status == 'CANCELLED':
                messages.error(request, "Your contract has been cancelled")
            else:
                messages.error(request, "Your account is inactive")
            return redirect('loginpage')

        # ✅ Approved user → login
        login(request, user)

        # 🔀 Role-based redirection
        if user.role == 'ADMIN':
            return redirect('admin_dashboard')
        elif user.role == 'DISTRIBUTOR':
            return redirect('distributor_dashboard')
        elif user.role == 'COMPANY':
            return redirect('company_dashboard')
        elif user.role == 'STAFF':
            return redirect('staff_dashboard')

        # ✅ Fallback (never leave user stuck)
        return redirect('loginpage')

    return render(request, 'loginpage.html')

# logout 
def logout_view(request):
    logout(request)
    return redirect('loginpage')

# admin -dashboard
User = get_user_model()

def admin_dashboard(request):

    # 🔐 Only ADMIN or superuser allowed
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        messages.error(request, "Access denied")
        return redirect('loginpage')

    pending_users = User.objects.filter(status='PENDING')

    context = {
        'pending_users': pending_users,
        'total_users': User.objects.count(),
        'pending_count': pending_users.count(),
    }

    return render(request, 'admin_dashboard.html', context)

# distributor-dashboard
@login_required
def distributor_dashboard(request):
    if request.user.role != "DISTRIBUTOR":
        return redirect("loginpage")
    new_requests = CompanyProfile.objects.filter(
        user__status="PENDING",
        distributor=request.user,
        registered_by_distributor=True
    ).select_related("user")

    approved_companies = CompanyProfile.objects.filter(
        user__status__in=["APPROVED","BLOCKED"],
        distributor=request.user,
        registered_by_distributor=True
    ).select_related("user")

    return render(request, "distributor_dashboard.html", {
        "code": request.user.distributor_code,
        "new_requests": new_requests,
        "approved_companies": approved_companies,

    })

# company -dashboard
def company_dashboard(request):
    if request.user.role != "COMPANY":
        return redirect("loginpage")

    company_code = request.user.company_code

    # ===================== STATS =====================

    total_staffs = CustomUser.objects.filter(
        role="STAFF",
        company_code=company_code
    ).count()

    pending_staffs_count = CustomUser.objects.filter(
        role="STAFF",
        status="PENDING",
        company_code=company_code
    ).count()

    active_staffs = CustomUser.objects.filter(
        role="STAFF",
        status="APPROVED",
        company_code=company_code
    ).count()

    # ===================== TABLE DATA =====================

    # Pending staff list
    pending_staffs = CustomUser.objects.filter(
        role="STAFF",
        status="PENDING",
        company_code=company_code
    )

    # Approved staff list (🔥 NEW)
    approved_staffs = CustomUser.objects.filter(
        role="STAFF",
        # status="APPROVED",
        status__in=["APPROVED", "BLOCKED"],
        company_code=company_code
    )

    # ===================== CONTEXT =====================

    context = {
        "total_staffs": total_staffs,
        "pending_staffs_count": pending_staffs_count,
        "active_staffs": active_staffs,

        "pending_staffs": pending_staffs,
        "approved_staffs": approved_staffs,  # 🔥 IMPORTANT
    }

    return render(request, "company_dashboard.html", context)

# company-approve staff
@login_required
def approve_staff(request, staff_id):

    if request.user.role != "COMPANY":
        return redirect("loginpage")

    staff = get_object_or_404(
        CustomUser,
        id=staff_id,
        role="STAFF",
        company_code=request.user.company_code
    )

    staff.status = "APPROVED"
    staff.is_active = True
    staff.save()

    return redirect("company_dashboard")

# company-reject staff
@login_required
def reject_staff(request, staff_id):

    if request.user.role != "COMPANY":
        return redirect("login_view")

    staff = get_object_or_404(
        CustomUser,
        id=staff_id,
        role="STAFF",
        company_code=request.user.company_code
    )

    staff.status = "REJECTED"
    staff.is_active = False
    staff.save()

    return redirect("company_dashboard")

# company-toggle staff status (Block / Activate)
@login_required
def toggle_staff(request, staff_id):
    if request.user.role != "COMPANY":
        return redirect("loginpage")

    staff = get_object_or_404(
        CustomUser,
        id=staff_id,
        role="STAFF",
        company_code=request.user.company_code
    )

    if staff.status == "APPROVED":
        # Block the staff
        staff.status = "BLOCKED"
        staff.is_active = False
    else:
        # Activate staff again
        staff.status = "APPROVED"
        staff.is_active = True

    staff.save()
    return redirect("company_dashboard")


# staff- dashboard
@login_required(login_url="loginpage")
def staff_dashboard(request):

    # Allow only STAFF users
    if request.user.role != "STAFF":
        return redirect("loginpage")

    context = {
        "staff": request.user
    }

    return render(request, "staff_dashboard.html", context)



# admin view -distributors
@login_required
def admin_distributors(request):
    pending_distributors = CustomUser.objects.filter(role="DISTRIBUTOR", status="PENDING")
    all_distributors = CustomUser.objects.filter(role="DISTRIBUTOR",status__in=["APPROVED", "CANCELLED"])

    return render(request, "admin_distributors.html", {
        "pending_distributors": pending_distributors,
        "all_distributors": all_distributors
    })

# admin- accept distributors
def accept_distributor(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id, role='DISTRIBUTOR')
    if user.status == "PENDING":
        user.status = "APPROVED"
        user.is_active = True  # allow login
        user.save()
        messages.success(request, f"{user.username} has been approved as distributor.")
    return redirect('admin_distributors')

# admin-reject distributors
def reject_distributor(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id, role='DISTRIBUTOR')
    if user.status == "PENDING":
        user.status = "REJECTED"
        user.is_active = False
        user.save()
        messages.success(request, f"{user.username}'s request has been rejected.")
    return redirect('admin_distributors')

# admin-cancel & activate distributors
def toggle_distributor_contract(request, user_id):
    distributor = get_object_or_404(
        CustomUser,
        id=user_id,
        role="DISTRIBUTOR"
    )

    contract = distributor.contract

    if distributor.status == "CANCELLED":
        # 🔓 Reactivate
        distributor.status = "APPROVED"
        distributor.is_active = True
        contract.is_active = True
        messages.success(
            request,
            f"{distributor.username} reactivated successfully."
        )
    else:
        # 🔒 Cancel
        distributor.status = "CANCELLED"
        distributor.is_active = False
        contract.is_active = False
        messages.success(
            request,
            f"{distributor.username} cancelled successfully."
        )

    distributor.save()
    contract.save()

    return redirect("admin_distributors")

# admin-payment terms
@login_required
def admin_payment_terms(request):
    if request.method == "POST":
        term_type = request.POST.get("term_type")
        value = int(request.POST.get("value"))

        # ✅ CHECK DUPLICATE
        exists = PaymentTerm.objects.filter(term_type=term_type,value=value).exists()
        if exists:
            messages.error(request, "This payment term already exists.")
            return redirect("admin_payment_terms")

        # AUTO CALCULATE DAYS
        if term_type == "month":
            days = value * 30
        else:
            days = value * 365

        PaymentTerm.objects.create(
            term_type=term_type,
            value=value,
            days=days
        )

        messages.success(request, "Payment term added successfully.")
        return redirect("admin_payment_terms")

    payment_terms = PaymentTerm.objects.all()
    return render(request, "admin_payment_terms.html", {
        "payment_terms": payment_terms
    })


# admin- edit payterm
@login_required
def edit_payment_term(request, pk):
    term = PaymentTerm.objects.get(id=pk)

    if request.method == "POST":
        term_type = request.POST.get("term_type")
        value = int(request.POST.get("value"))

        # CHECK DUPLICATE EXCEPT CURRENT
        exists = PaymentTerm.objects.filter(
            term_type=term_type,
            value=value
        ).exclude(id=pk).exists()

        if exists:
            messages.error(request, "This payment term already exists.")
            return redirect("admin_payment_terms")

        term.term_type = term_type
        term.value = value

        if term_type == "month":
            term.days = value * 30
        else:
            term.days = value * 365

        term.save()
        messages.success(request, "Payment term updated successfully.")
        return redirect("admin_payment_terms")

    payment_terms = PaymentTerm.objects.all()
    return render(request, "admin_payment_terms.html", {
        "edit_term": term,
        "payment_terms": payment_terms
    })


# admin-delete payterm
@login_required
def delete_payment_term(request, pk):
    term = get_object_or_404(PaymentTerm, pk=pk)

    try:
        term.delete()
        messages.success(request, "Payment term deleted successfully")

    except ProtectedError:
        messages.error(
            request,
            "This payment term is assigned to users and cannot be deleted."
        )

    return redirect("admin_payment_terms")

# distributor-registration
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

def distributor_register(request):
    payment_terms = PaymentTerm.objects.all()

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        username = request.POST.get("username", "").strip()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        payment_term_id = request.POST.get("payment_terms")
        document = request.FILES.get("document")

        # 🔒 Phone validation
        if not phone or not phone.isdigit() or len(phone) != 10:
            messages.error(request, "Enter a valid 10-digit phone number")
            return redirect("distributor_register")

        # 🔒 Email validation
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Enter a valid email address")
            return redirect("distributor_register")

        # 🔒 Password checks
        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect("distributor_register")

        if len(password) < 6:
            messages.error(request, "Password must be at least 8 characters")
            return redirect("distributor_register")

        # 🔒 Duplicate checks
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect("distributor_register")

        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect("distributor_register")

        if CustomUser.objects.filter(phone=phone).exists():
            messages.error(request, "Phone already exists")
            return redirect("distributor_register")

        # 🔒 Payment term
        try:
            payment_term = PaymentTerm.objects.get(id=payment_term_id)
        except PaymentTerm.DoesNotExist:
            messages.error(request, "Invalid payment term")
            return redirect("distributor_register")

        # 👤 Create user
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        user.first_name = first_name
        user.last_name = last_name
        user.phone = phone
        user.role = "DISTRIBUTOR"
        user.status = "PENDING"
        user.is_active = False
        user.payment_terms = payment_term
        user.save()

        # 📅 Contract
        end_date = timezone.now().date() + timedelta(days=payment_term.days + 5)
        DistributorContract.objects.create(
            distributor=user,
            end_date=end_date
        )

        # 📄 Document
        if document:
            DistributorDocument.objects.create(
                distributor=user,
                file=document
            )

        messages.success(request, "Registration successful. Await admin approval.")
        return redirect("loginpage")

    return render(
        request,
        "distributor_register.html",
        {"payment_terms": payment_terms}
    )

def check_email(request):
    return JsonResponse({
        "exists": CustomUser.objects.filter(
            email=request.GET.get("email")
        ).exists()
    })

def check_username(request):
    return JsonResponse({
        "exists": CustomUser.objects.filter(
            username=request.GET.get("username")
        ).exists()
    })

def check_phone(request):
    return JsonResponse({
        "exists": CustomUser.objects.filter(
            phone=request.GET.get("phone")
        ).exists()
    })

# company-registration
def company_register(request):
    payment_terms = PaymentTerm.objects.all()
    modules = Module.objects.prefetch_related("submodules")

    if request.method == "POST":
        print(request.POST)
        # 🔹 BASIC USER DATA
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        username = request.POST.get("username")
        phone = request.POST.get("phone")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        payment_term_id = request.POST.get("payment_terms")

        # 🔹 REGISTRATION MODE
        register_mode = request.POST.get("register_mode")  # self / distributor
        distributor_code = request.POST.get("distributor_code")

        # 🔹 MODULE DATA
        selected_modules = request.POST.getlist("modules")
        # selected_submodules = request.POST.getlist("submodules")

        # 🔒 PASSWORD CHECK
        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect("company_register")

        payment_term = get_object_or_404(PaymentTerm, id=payment_term_id)

        # 🔹 DISTRIBUTOR CHECK
        distributor = None
        if register_mode == "distributor":
            distributor = CustomUser.objects.filter(
                distributor_code=distributor_code,
                role="DISTRIBUTOR",
                status="APPROVED"
            ).first()

            if not distributor:
                messages.error(request, "Invalid distributor code")
                return redirect("company_register")

        # 🔹 CREATE USER
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        user.first_name = first_name
        user.last_name = last_name
        user.phone = phone
        user.role = "COMPANY"
        user.status = "PENDING"
        user.is_active = False
        user.payment_terms = payment_term
        user.save()

        # 🔹 CREATE COMPANY PROFILE
        company = CompanyProfile.objects.create(
            user=user,
            legal_service_name=request.POST.get("legal_service_name"),
            company_name=request.POST.get("company_name"),
            address=request.POST.get("address"),
            pincode=request.POST.get("pincode"),
            state=request.POST.get("state"),
            city=request.POST.get("city"),
            country=request.POST.get("country"),
            industry=request.POST.get("industry"),
            company_type=request.POST.get("company_type"),
            has_accountant=request.POST.get("has_accountant") == "yes",
            payment_preference=request.POST.get("payment_preference"),
            registered_by_distributor=bool(distributor),
            distributor=distributor
        )

        # 🔹 SAVE COMPANY MODULES & SUBMODULES (✅ FIXED)
        for module_id in selected_modules:
            module = get_object_or_404(Module, id=module_id)

            company_module = CompanyModule.objects.create(
                company=company,
                module=module
            )
            sub_key = f"submodules_{module_id}"
            sub_ids = request.POST.getlist(f"submodules_{module.id}")
            print(f"Module {module.name} submodules:", sub_ids)
            # Attach only submodules belonging to this module
            # sub_ids = SubModule.objects.filter(
            #     id__in=selected_submodules,
            #     module=module
            # ).values_list("id", flat=True)


            if sub_ids:
                company_module.submodules.set(sub_ids)
                print("Saved:",module.name,list(company_module.submodules.values_list("name", flat=True)))
        # 🔹 CONTRACT (if needed later)
        DistributorContract.objects.create(
            distributor=user
        )

        messages.success(
            request,
            "Company registered successfully. Await approval."
        )
        return redirect("loginpage")

    return render(
        request,
        "company_register.html",
        {
            "payment_terms": payment_terms,
            "modules": modules
        }
    )

import random
import string

def generate_distributor_code():
    return "DIST-" + "".join(
        random.choices(string.ascii_uppercase + string.digits, k=6)
    )
@login_required
def generate_code_for_distributor(request, user_id):
    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Unauthorized access")
        return redirect("admin_distributors")

    distributor = get_object_or_404(
        CustomUser,
        id=user_id,
        role="DISTRIBUTOR",
        status="APPROVED"
    )

    # Generate only if not exists
    if not distributor.distributor_code:
        distributor.distributor_code = generate_distributor_code()
        distributor.save()
        messages.success(
            request,
            f"Code generated for {distributor.username}"
        )
    else:
        messages.info(
            request,
            f"{distributor.username} already has a code"
        )

    return redirect("admin_distributors")

# admin-company management
@login_required
def admin_companies(request):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Access denied")
        return redirect("loginpage")

    self_requests = CompanyProfile.objects.filter(
        user__status="PENDING",
        registered_by_distributor=False
    ).select_related("user")

    approved_companies = CompanyProfile.objects.filter(
        user__status__in=["APPROVED", "BLOCKED"],
        registered_by_distributor=False
    ).select_related("user")

    return render(request, "admin_companies.html", {
        "self_requests": self_requests,
        "approved_companies": approved_companies
    })

# admin-approve company
@login_required
def approve_company(request, company_id):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(CompanyProfile, id=company_id)
    user = company.user

    if user.status == "PENDING":
        user.status = "APPROVED"
        user.is_active = True

    # 🔹 Generate company code only once
        if not user.company_code:
            user.company_code = generate_company_code()

        user.save(update_fields=["status", "is_active", "company_code"])

        messages.success(
            request,
            f"{company.company_name} approved successfully."
        )

    return redirect("admin_companies")

# admin-reject company
@login_required
def reject_company(request, company_id):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(CompanyProfile, id=company_id)
    user = company.user

    if user.status == "PENDING":
        user.status = "REJECTED"
        user.is_active = False
        user.save(update_fields=["status", "is_active"])

        messages.success(
            request,
            f"{company.company_name} rejected."
        )

    return redirect("admin_companies")

@login_required
def toggle_company_by_admin(request, company_id):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Unauthorized action.")
        return redirect("admin_companies")

    company = get_object_or_404(CompanyProfile, id=company_id)
    user = company.user

    if user.status == "APPROVED":
        user.status = "BLOCKED"
        messages.warning(request, f"{company.company_name} blocked successfully.")
    else:
        user.status = "APPROVED"
        messages.success(request, f"{company.company_name} activated successfully.")

    user.save(update_fields=["status"])

    return redirect("admin_companies")



# admin-view company details
@login_required
def admin_company_detail(request, company_id):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(CompanyProfile, id=company_id)

    company_modules = (
        CompanyModule.objects
        .filter(company=company)
        .select_related("module")
        .prefetch_related("submodules")
    )

    return render(request, "admin_company_detail.html", {
        "company": company,
        "company_modules": company_modules
    })

import uuid

def generate_company_code():
    return "CMP-" + uuid.uuid4().hex[:6].upper()

# Staff-registration
def staff_register(request):
    
    if request.method == "POST":

        company_code = request.POST.get("company_code")

        # CHECK COMPANY
        try:
            company_user = CustomUser.objects.get(
                company_code=company_code,
                role="COMPANY",
                status="APPROVED"
            )
        except CustomUser.DoesNotExist:
            messages.error(request, "Invalid company code")
            return redirect("staff_register")


        # DUPLICATE CHECKS
        if CustomUser.objects.filter(email=request.POST["email"]).exists():
            messages.error(request, "Email already exists")
            return redirect("staff_register")

        if CustomUser.objects.filter(username=request.POST["username"]).exists():
            messages.error(request, "Username already exists")
            return redirect("staff_register")

        if CustomUser.objects.filter(phone=request.POST["phone"]).exists():
            messages.error(request, "Phone already exists")
            return redirect("staff_register")


        # CREATE USER
        user = CustomUser(
            first_name=request.POST["first_name"],
            last_name=request.POST["last_name"],
            email=request.POST["email"],
            username=request.POST["username"],
            phone=request.POST["phone"],
            role="STAFF",
            status="PENDING",
            company_code=company_code,
            is_active=False
        )

        # HASH PASSWORD
        user.set_password(request.POST["password"])
        user.save()


        # CREATE PROFILE
        StaffProfile.objects.create(
            user=user,
            company=company_user.company_profile,
            attachment=request.FILES.get("file_attach")
        )

        messages.success(request, "Registration submitted for approval")
        return redirect("loginpage")


    return render(request, "staff_register.html")

def check_company_code(request):
    code = request.GET.get("code")
    exists = CustomUser.objects.filter(company_code__iexact=code,role="COMPANY").exists()    
    return JsonResponse({"exists": exists})

def check_distributor_code(request):
    code = request.GET.get("code", "").strip()
    exists = CustomUser.objects.filter(distributor_code__iexact=code,role="DISTRIBUTOR").exists()
    return JsonResponse({"exists": exists})

# dist-approve company
@login_required
def distributor_approve_company(request, company_id):

    if request.user.role != "DISTRIBUTOR":
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(
        CompanyProfile,
        id=company_id,
        distributor=request.user
    )

    user = company.user

    if user.status == "PENDING":
        user.status = "APPROVED"
        user.is_active = True

        if not user.company_code:
            user.company_code = generate_company_code()

        user.save()

        messages.success(request,"Company approved successfully")

    return redirect("distributor_dashboard")

# dist-reject company
@login_required
def distributor_reject_company(request, company_id):

    if request.user.role != "DISTRIBUTOR":
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(
        CompanyProfile,
        id=company_id,
        distributor=request.user
    )

    user = company.user

    if user.status == "PENDING":
        user.status = "REJECTED"
        user.is_active = False
        user.save()

        messages.success(request,"Company rejected")

    return redirect("distributor_dashboard")

# dist-block/acitivate company
@login_required
def toggle_company(request, company_id):

    if request.user.role != "DISTRIBUTOR":
        messages.error(request, "Access denied")
        return redirect("loginpage")

    company = get_object_or_404(
        CompanyProfile,
        id=company_id,
        distributor=request.user
    )

    user = company.user

    if user.status == "APPROVED":
        user.status = "BLOCKED"
        user.is_active = False
        messages.success(request, "Company blocked successfully")

    elif user.status == "BLOCKED":
        user.status = "APPROVED"
        user.is_active = True
        messages.success(request, "Company activated successfully")

    user.save()

    return redirect("distributor_dashboard")

# dist-company details
@login_required
def distributor_company_detail(request, company_id):

    if request.user.role != "DISTRIBUTOR":
        return redirect("loginpage")

    company = get_object_or_404(
        CompanyProfile.objects.select_related("user"),
        id=company_id,
        distributor=request.user
    )

    company_modules = CompanyModule.objects.filter(
        company=company
    ).select_related("module").prefetch_related("submodules")

    return render(request, "distributor_company_detail.html", {
        "company": company,
        "company_modules": company_modules
    })
