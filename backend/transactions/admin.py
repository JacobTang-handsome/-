from django.contrib import admin

from .models import ContactUnlock, HireIntent, MatchOrder, OrderReport, VerifiedReview, WalletLedger


@admin.register(HireIntent)
class HireIntentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'candidate_user', 'publisher_user', 'status', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('post', 'candidate_user', 'publisher_user')


@admin.register(MatchOrder)
class MatchOrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'post',
        'publisher_user',
        'candidate_user',
        'status',
        'publisher_deposit_amount',
        'candidate_deposit_amount',
    )
    list_filter = ('status', 'fraud_confirmed', 'report_window_open')
    raw_id_fields = ('post', 'intent', 'publisher_user', 'candidate_user')


@admin.register(WalletLedger)
class WalletLedgerAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'order', 'entry_type', 'amount', 'created_at')
    list_filter = ('entry_type',)
    raw_id_fields = ('user', 'order')


@admin.register(ContactUnlock)
class ContactUnlockAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'publisher_contact_phone', 'candidate_contact_phone', 'unlocked_at')
    raw_id_fields = ('order',)


@admin.register(VerifiedReview)
class VerifiedReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'reviewer', 'reviewee', 'score', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'score')
    raw_id_fields = ('order', 'reviewer', 'reviewee')


@admin.register(OrderReport)
class OrderReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'reporter', 'reported_user', 'reason_type', 'status', 'resolved_at')
    list_filter = ('status', 'reason_type')
    raw_id_fields = ('order', 'reporter', 'reported_user')
