from .identity import public_name_order
from .immersive import review_queue_requests
from .models import BookSubmission, ChallengeMonth, ChallengeStaffAssignment, ProgressCheckpointResult, ThemeClaim
from .permissions import challenge_review_scope, is_challenge_host, scope_reviewable_submissions, restricted_host_team_ids, staff_correction_window


ACTIONABLE_MONTH_STATUSES = (ChallengeMonth.Status.ACTIVE, ChallengeMonth.Status.FINALIZING)


def challenge_attention_count(user, month):
    submissions = scope_reviewable_submissions(
        user,
        month,
        month.submissions.filter(is_removed=False),
    )
    if month.status not in ACTIONABLE_MONTH_STATUSES:
        submissions = submissions.filter(status='approved') if staff_correction_window(user,month) else submissions.none()
    manual_count = submissions.filter(status=BookSubmission.Status.PENDING).count()
    theme_claim_count = ThemeClaim.objects.filter(
        submission_id__in=submissions.values("pk"),
        status=ThemeClaim.Status.PENDING,
    ).count()
    from .prompt_scoring import pending_submission_ids
    from .models import PromptClaim
    prompt_count=PromptClaim.objects.filter(submission_id__in=submissions.filter(pk__in=pending_submission_ids(month,actor=user)).values('pk'),is_current=True,state='reserved',category__enabled=True).count()
    from .photo_review import pending_review_photos
    from .reader_corrections import pending_for
    correction_count=pending_for(user,month).count()
    return correction_count + manual_count + theme_claim_count + prompt_count + pending_review_photos(user,month).count() + review_queue_requests(actor=user, month=month).count()


def needs_attention_summary(user):
    if not user.is_authenticated:
        return {"total": 0, "challenges": [], "available": False}
    host_notices = []
    if not user.is_superuser:
        host_notices = list(ChallengeStaffAssignment.objects.filter(
            membership__user=user,
            membership__is_active=True,
            role=ChallengeStaffAssignment.Role.HOST,
            ended_at__isnull=True,
            host_assignment_notice_seen_at__isnull=True,
        ).select_related("month__group", "membership"))
    if user.is_superuser:
        month_ids = set(ChallengeMonth.objects.filter(
            status__in=ACTIONABLE_MONTH_STATUSES,
        ).values_list("pk", flat=True))
    else:
        month_ids = set(ChallengeStaffAssignment.objects.filter(
            membership__user=user,
            membership__is_active=True,
            ended_at__isnull=True,
            month__status__in=ACTIONABLE_MONTH_STATUSES,
            role__in=(
                ChallengeStaffAssignment.Role.HOST,
                ChallengeStaffAssignment.Role.TEAM_LEADER,
                ChallengeStaffAssignment.Role.FLOATER,
            ),
        ).values_list("month_id", flat=True).distinct())
    month_ids.update(assignment.month_id for assignment in host_notices)
    legacy_month_ids = set(month_ids)
    # Discover only pending Immersive candidates; the shared queue service makes
    # the actual authorization/eligibility decision, including Completed reviews.
    immersive_months = ChallengeMonth.objects.filter(
        status__in=(*ACTIONABLE_MONTH_STATUSES, ChallengeMonth.Status.COMPLETED),
        submissions__immersive_requests__status='pending',
    )
    if not user.is_superuser:
        immersive_months = immersive_months.filter(
            group__memberships__user=user, group__memberships__is_active=True)
    for month in immersive_months.distinct():
        if review_queue_requests(actor=user, month=month).exists():
            month_ids.add(month.pk)
    from .reader_corrections import pending_for
    correction_months=ChallengeMonth.objects.filter(status__in=ACTIONABLE_MONTH_STATUSES,submissions__correction_requests__status='pending')
    if not user.is_superuser:correction_months=correction_months.filter(group__memberships__user=user,group__memberships__is_active=True)
    for month in correction_months.distinct():
        if pending_for(user,month).exists():month_ids.add(month.pk)
    # Discover historical tasks without making Reader activity or checkpoints actionable.
    from .models import PromptClaim,ReaderCorrectionRequest,ScavengerPhotoSubmission
    pending_ids=set(ThemeClaim.objects.filter(status='pending',submission__status='approved').values_list('submission__month_id',flat=True))
    pending_ids.update(PromptClaim.objects.filter(is_current=True,state='reserved').values_list('category__month_id',flat=True))
    pending_ids.update(ReaderCorrectionRequest.objects.filter(status='pending').values_list('submission__month_id',flat=True))
    pending_ids.update(ScavengerPhotoSubmission.objects.filter(status='pending').values_list('month_id',flat=True))
    for month in ChallengeMonth.objects.filter(pk__in=pending_ids,status__in=['completed','archived']):
        if staff_correction_window(user,month) and challenge_attention_count(user,month):month_ids.add(month.pk)
    challenges = []
    for month in ChallengeMonth.objects.filter(pk__in=month_ids).select_related("group"):
        review_count = challenge_attention_count(user, month)
        month_host_notices = [assignment for assignment in host_notices if assignment.month_id == month.pk]
        checkpoint_results = []
        if month.pk in legacy_month_ids and (user.is_superuser or is_challenge_host(user, month)):
            checkpoints = ProgressCheckpointResult.objects.filter(
                checkpoint__month=month,
                outcome=ProgressCheckpointResult.Outcome.BELOW,
            )
            teams = restricted_host_team_ids(user, month)
            if teams is not None:
                checkpoints = checkpoints.filter(
                    participant__team_assignments__month=month,
                    participant__team_assignments__ended_at__isnull=True,
                    participant__team_assignments__team_id__in=teams,
                    participant__month_enrollments__month=month,
                    participant__month_enrollments__is_active=True,
                )
            checkpoint_results = list(checkpoints.select_related("checkpoint", "participant").order_by(
                "checkpoint__scheduled_at", public_name_order('participant__user')
            ))
        if not review_count and not checkpoint_results and not month_host_notices:
            continue
        scope_label = "Entire Challenge"
        if review_count:
            scope_name, team_ids = challenge_review_scope(user, month) or ('challenge', frozenset())
            if scope_name == "team":
                scope_label = ", ".join(month.teams.filter(pk__in=team_ids).values_list("name", flat=True))
        challenges.append({
            "month": month,
            "count": review_count + len(checkpoint_results) + len(month_host_notices),
            "review_count": review_count,
            "checkpoint_results": checkpoint_results,
            "host_notices": month_host_notices,
            "scope_label": scope_label,
        })
    from .reader_rejections import outstanding
    rejection_count=outstanding(user).count()
    existing_total=sum(item["count"] for item in challenges)
    return {
        "total": existing_total+rejection_count,
        "review_total": existing_total,
        "rejection_count": rejection_count,
        "challenges": challenges,
        "available": user.is_superuser or bool(month_ids) or bool(rejection_count),
    }
