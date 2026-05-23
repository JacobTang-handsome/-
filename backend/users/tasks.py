from celery import shared_task
from django.contrib.auth import get_user_model
from django.db import transaction

from files.models import FileAsset
from posts.models import Post
from profiles.models import Resume
from transactions.services import recompute_user_metrics
from users.ranking import process_pending_teacher_score_jobs
from users.models import MediaAuditRecord
from users.wechat_security import DEFAULT_WECHAT_SECURITY_SCENE, media_check_async_v2


User = get_user_model()


@shared_task(name='users.recompute_user_metrics')
def recompute_user_metrics_task(*, user_id):
    user = User.objects.get(pk=user_id)
    recompute_user_metrics(user)


@shared_task(name='users.process_teacher_score_jobs')
def process_teacher_score_jobs_task(*, limit=50):
    return process_pending_teacher_score_jobs(limit=limit)


@shared_task(name='users.submit_post_media_audits')
def submit_post_media_audits_task(*, post_id, openid, image_urls, scene=DEFAULT_WECHAT_SECURITY_SCENE):
    post = Post.objects.filter(pk=post_id).first()
    if not post or not openid:
        return {'submitted': 0, 'reason': 'post_or_openid_missing'}

    urls = []
    for raw_url in image_urls or []:
        normalized = str(raw_url or '').strip()
        if normalized and normalized not in urls:
            urls.append(normalized)

    existing_records = {
        record.media_url: record
        for record in MediaAuditRecord.objects.filter(
            target_type='post',
            target_id=str(post_id),
        )
    }

    submitted = 0
    for media_url in urls:
        record = existing_records.get(media_url)
        if record is None:
            file_asset = FileAsset.objects.filter(file_url=media_url, owner_user=post.author).first()
            record = MediaAuditRecord.objects.create(
                trace_id=f'pending-post-{post_id}-{submitted}-{abs(hash(media_url))}',
                media_url=media_url,
                openid=openid,
                scene=scene,
                target_type='post',
                target_id=str(post_id),
                audit_status=MediaAuditRecord.AuditStatus.PENDING,
                err_msg='awaiting_wechat_submission',
                label=file_asset.file_type if file_asset else '',
            )

        payload = media_check_async_v2(
            openid=openid,
            media_url=media_url,
            media_type=2,
            scene=scene,
        )
        trace_id = str(payload.get('trace_id') or payload.get('traceId') or '').strip()
        if trace_id:
            record.trace_id = trace_id
        record.audit_status = MediaAuditRecord.AuditStatus.PENDING
        record.err_msg = ''
        record.callback_payload = payload
        record.save(update_fields=['trace_id', 'audit_status', 'err_msg', 'callback_payload', 'updated_at'])
        submitted += 1

    if urls:
        post.is_active = False
        if post.review_status == Post.ReviewStatus.APPROVED:
            post.review_status = Post.ReviewStatus.PENDING_REVIEW
            post.review_note = 'Post images are pending WeChat media audit.'
            post.save(update_fields=['is_active', 'review_status', 'review_note', 'updated_at'])
        else:
            post.save(update_fields=['is_active', 'updated_at'])

    return {'submitted': submitted, 'post_id': post_id}


@shared_task(name='users.handle_media_audit_result')
def handle_media_audit_result_task(*, trace_id, suggest='', label='', payload=None):
    payload = payload or {}
    with transaction.atomic():
        record = MediaAuditRecord.objects.select_for_update().filter(trace_id=trace_id).first()
        if not record:
            return {'updated': False, 'reason': 'record_not_found', 'trace_id': trace_id}

        normalized_suggest = str(suggest or '').strip().lower()
        normalized_label = str(label or '').strip()

        if normalized_suggest == 'pass':
            record.audit_status = MediaAuditRecord.AuditStatus.APPROVED
            record.err_msg = ''
        elif normalized_suggest in {'risky', 'review'}:
            record.audit_status = MediaAuditRecord.AuditStatus.REJECTED if normalized_suggest == 'risky' else MediaAuditRecord.AuditStatus.PENDING
            record.err_msg = str(payload.get('err_msg') or payload.get('errmsg') or normalized_suggest)
        else:
            record.err_msg = str(payload.get('err_msg') or payload.get('errmsg') or 'unknown_suggest')

        if normalized_label:
            record.label = normalized_label
        record.callback_payload = payload
        record.save(update_fields=['audit_status', 'err_msg', 'label', 'callback_payload', 'updated_at'])

    if normalized_suggest == 'risky' and record.audit_status == MediaAuditRecord.AuditStatus.REJECTED:
        _apply_media_audit_penalty(record)

    return {
        'updated': True,
        'trace_id': trace_id,
        'audit_status': record.audit_status,
        'label': record.label,
    }


def _apply_media_audit_penalty(record):
    target_type = str(record.target_type or '').strip().lower()
    target_id = str(record.target_id or '').strip()
    if not target_type or not target_id:
        return

    if target_type == 'post':
        post = Post.objects.filter(pk=target_id).first()
        if not post:
            return
        update_fields = []
        if post.is_active:
            post.is_active = False
            update_fields.append('is_active')
        if post.review_status != Post.ReviewStatus.REJECTED:
            post.review_status = Post.ReviewStatus.REJECTED
            update_fields.append('review_status')
        if record.err_msg and getattr(post, 'review_note', '') != record.err_msg:
            post.review_note = record.err_msg[:255]
            update_fields.append('review_note')
        if update_fields:
            update_fields.append('updated_at')
            post.save(update_fields=update_fields)
        return

    if target_type == 'resume':
        resume = Resume.objects.filter(pk=target_id).first()
        if not resume:
            return
        update_fields = []
        if resume.chsi_verification_status != Resume.ChsiStatus.REJECTED:
            resume.chsi_verification_status = Resume.ChsiStatus.REJECTED
            update_fields.append('chsi_verification_status')
        if record.err_msg and getattr(resume, 'chsi_verification_note', '') != record.err_msg:
            resume.chsi_verification_note = record.err_msg[:255]
            update_fields.append('chsi_verification_note')
        if update_fields:
            update_fields.append('updated_at')
            resume.save(update_fields=update_fields)
        return

    if target_type == 'avatar':
        # Avatar punishment logic can be implemented after avatar persistence is formalized.
        return
