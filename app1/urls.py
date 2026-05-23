from django.urls import path,include,re_path
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.views.static import serve

urlpatterns = [
    path('',views.landingpage,name='landingpage'),
    path('loginpage',views.loginpage,name='loginpage'),
    path('logout/', views.logout_view, name='logout'),

    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),   
    path('admin_distributors/', views.admin_distributors, name='admin_distributors'),
    path('admin_distributors/accept/<int:user_id>/', views.accept_distributor, name='accept_distributor'),
    path('admin_distributors/reject/<int:user_id>/', views.reject_distributor, name='reject_distributor'),
    path("admin_distributors/toggle/<int:user_id>/",views.toggle_distributor_contract, name="toggle_distributor"),
    path("admin_distributors/<int:user_id>/generate-code/",views.generate_code_for_distributor,name="generate_distributor_code"),

    path("admin_companies/", views.admin_companies, name="admin_companies"),
    path("admin_companies/<int:company_id>/", views.admin_company_detail, name="admin_company_detail"),
    path("admin_companies/approve/<int:company_id>/",views.approve_company,name="approve_company"),
    path("admin_companies/reject/<int:company_id>/",views.reject_company,name="reject_company"),
    # path("admin_companies/toggle-company/<int:company_id>/",views.toggle_company_by_admin,name="toggle_company_by_admin"),
    path("admin_companies/toggle-company/<int:company_id>/",views.toggle_company_by_admin,name="toggle_company_by_admin"),


    path("payment-terms/", views.admin_payment_terms, name="admin_payment_terms"),
    path("payment-terms/edit/<int:pk>/", views.edit_payment_term, name="edit_payment_term"),
    path("payment-terms/delete/<int:pk>/",views.delete_payment_term,name="delete_payment_term"),

    path("distributor/register/", views.distributor_register, name="distributor_register"),
    path('distributor/dashboard/', views.distributor_dashboard, name='distributor_dashboard'),
    path("ajax/check-email/", views.check_email, name="check_email"),
    path("ajax/check-username/", views.check_username, name="check_username"),
    path("ajax/check-phone/", views.check_phone, name="check_phone"),
    
    path("company/register/", views.company_register, name="company_register"),
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),
    path("company/staff/approve/<int:staff_id>/",views.approve_staff,name="approve_staff"),
    path("company/staff/reject/<int:staff_id>/",views.reject_staff,name="reject_staff"),
    path("company/staff/toggle/<int:staff_id>/", views.toggle_staff, name="toggle_staff"),
    
    path("staff/register/", views.staff_register, name="staff_register"),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path("ajax/check-company-code/", views.check_company_code, name="check_company_code"),
    path("ajax/check-distributor-code/", views.check_distributor_code),

    
    path("distributor/company/approve/<int:company_id>/", views.distributor_approve_company, name="distributor_approve_company"),
    path("distributor/company/reject/<int:company_id>/", views.distributor_reject_company, name="distributor_reject_company"),
    path("toggle-company/<int:company_id>/",views.toggle_company,name="toggle_company"),
    path("distributor/company/<int:company_id>/",views.distributor_company_detail,name="distributor_company_detail"),



    re_path(r'^static/(?P<path>.*)$', serve,{'document_root': settings.STATIC_ROOT}),
    
  

]
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
