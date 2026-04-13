# Generated manually for the publisher/candidate order refactor.

from django.db import migrations, models


def clear_pre_release_transaction_data(apps, schema_editor):
    OrderReport = apps.get_model('transactions', 'OrderReport')
    VerifiedReview = apps.get_model('transactions', 'VerifiedReview')
    ContactUnlock = apps.get_model('transactions', 'ContactUnlock')
    WalletLedger = apps.get_model('transactions', 'WalletLedger')
    MatchOrder = apps.get_model('transactions', 'MatchOrder')
    HireIntent = apps.get_model('transactions', 'HireIntent')

    OrderReport.objects.all().delete()
    VerifiedReview.objects.all().delete()
    ContactUnlock.objects.all().delete()
    WalletLedger.objects.all().delete()
    MatchOrder.objects.all().delete()
    HireIntent.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(clear_pre_release_transaction_data, migrations.RunPython.noop),
        migrations.RenameField(
            model_name='hireintent',
            old_name='applicant_user',
            new_name='candidate_user',
        ),
        migrations.RenameField(
            model_name='hireintent',
            old_name='post_owner_user',
            new_name='publisher_user',
        ),
        migrations.AlterField(
            model_name='hireintent',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('selected', 'Selected'),
                    ('rejected', 'Rejected'),
                    ('withdrawn', 'Withdrawn'),
                    ('frozen', 'Frozen'),
                    ('closed_due_to_other_success', 'Closed due to other success'),
                ],
                db_index=True,
                default='pending',
                max_length=32,
            ),
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='teacher_user',
            new_name='publisher_user',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='parent_user',
            new_name='candidate_user',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='teacher_deposit_amount',
            new_name='publisher_deposit_amount',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='parent_info_fee_amount',
            new_name='candidate_deposit_amount',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='teacher_deposit_paid_at',
            new_name='publisher_deposit_paid_at',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='parent_info_fee_paid_at',
            new_name='candidate_deposit_paid_at',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='teacher_deal_declared_at',
            new_name='publisher_success_confirmed_at',
        ),
        migrations.RenameField(
            model_name='matchorder',
            old_name='parent_deal_declared_at',
            new_name='candidate_success_confirmed_at',
        ),
        migrations.RemoveField(
            model_name='matchorder',
            name='no_deal_declared_by',
        ),
        migrations.AddField(
            model_name='matchorder',
            name='candidate_fail_confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='cooling_off_until',
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='failure_finalized_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='publisher_fail_confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='report_window_open',
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.AlterField(
            model_name='matchorder',
            name='status',
            field=models.CharField(
                choices=[
                    ('awaiting_publisher_deposit', 'Awaiting publisher deposit'),
                    ('awaiting_candidate_deposit', 'Awaiting candidate deposit'),
                    ('negotiating', 'Negotiating'),
                    ('pending_success_confirmation', 'Pending success confirmation'),
                    ('pending_fail_confirmation', 'Pending fail confirmation'),
                    ('cooling_off', 'Cooling off'),
                    ('completed', 'Completed'),
                    ('failed_refunded', 'Failed and refunded'),
                    ('reported', 'Reported'),
                    ('closed', 'Closed'),
                ],
                db_index=True,
                default='awaiting_publisher_deposit',
                max_length=40,
            ),
        ),
        migrations.AddField(
            model_name='contactunlock',
            name='candidate_contact_phone',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='contactunlock',
            name='publisher_contact_phone',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.RemoveField(
            model_name='contactunlock',
            name='unlock_by_user',
        ),
        migrations.RemoveField(
            model_name='contactunlock',
            name='unlocked_contact_phone',
        ),
        migrations.AlterField(
            model_name='walletledger',
            name='entry_type',
            field=models.CharField(
                choices=[
                    ('publisher_deposit_lock', 'Publisher deposit lock'),
                    ('candidate_deposit_lock', 'Candidate deposit lock'),
                    ('publisher_deposit_refund', 'Publisher deposit refund'),
                    ('candidate_deposit_refund', 'Candidate deposit refund'),
                    ('candidate_deposit_burn', 'Candidate deposit burn'),
                    ('platform_info_fee_income', 'Platform info fee income'),
                    ('report_bounty_reward', 'Report bounty reward'),
                    ('platform_penalty_income', 'Platform penalty income'),
                    ('manual_adjustment', 'Manual adjustment'),
                ],
                db_index=True,
                max_length=40,
            ),
        ),
    ]
