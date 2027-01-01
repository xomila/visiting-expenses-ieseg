"""
Every address of the site, in one place.
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import path

from claims import fao, files, professor, views

admin.site.site_header = "IÉSEG Visiting Expenses: back office"
admin.site.site_title = "IÉSEG Visiting Expenses"
admin.site.index_title = "Back office"

urlpatterns = [
    # Everyone: log in, log out, change your password, help
    path("", views.home, name="home"),
    path("login/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("password/", auth_views.PasswordChangeView.as_view(), name="password_change"),
    path("password/done/", auth_views.PasswordChangeDoneView.as_view(), name="password_change_done"),
    path("help/", views.help_page, name="help"),
    path("favicon.ico", lambda request: redirect(static("img/favicon.svg"))),
    # Visiting professors: their own claims only
    path("claims/", professor.my_claims, name="my_claims"),
    path("claims/new/", professor.new_claim, name="new_claim"),
    path("claims/<int:pk>/", professor.claim_detail, name="claim"),
    path("claims/<int:pk>/edit/", professor.edit_claim, name="edit_claim"),
    path("claims/<int:pk>/delete/", professor.delete_claim, name="delete_claim"),
    path("claims/<int:pk>/submit/", professor.submit_claim, name="submit_claim"),
    path("claims/<int:pk>/invoiced/", professor.mark_invoiced, name="mark_invoiced"),
    path("claims/<int:pk>/expenses/add/", professor.add_expense, name="add_expense"),
    path("claims/<int:pk>/expenses/<int:eid>/", professor.edit_expense, name="expense"),
    path("claims/<int:pk>/expenses/<int:eid>/delete/", professor.delete_expense, name="delete_expense"),
    # A receipt: its professor and the FAO only
    path("receipts/<int:eid>/", files.show_receipt, name="receipt"),
    # The FAO desk
    path("fao/", fao.queue, name="queue"),
    path("fao/claims/<int:pk>/", fao.review, name="review"),
    path("fao/claims/<int:pk>/expenses/<int:eid>/", fao.decide, name="decide"),
    path("fao/claims/<int:pk>/move/", fao.move, name="fao_move"),
    path("fao/export/", fao.export, name="export"),
    path("fao/receipts/", fao.retention, name="retention"),
    path("fao/outbox/", fao.outbox, name="outbox"),
    # The superadmin's office (and the FAO's, for professors and limits): Django's admin
    path("admin/", admin.site.urls),
]
