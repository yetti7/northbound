"""Read-only, whole-Challenge Participants workbook. No browser state or scoring writes."""
from decimal import Decimal,InvalidOperation
from io import BytesIO
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.text import slugify
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.utils import get_column_letter
from .models import MonthEnrollment,TeamAssignment,ChallengeSignupQuestion
from .permissions import can_view_challenge,can_manage_months,can_operate_challenge,restricted_host_team_ids
from .reader_planning import historical_reader_score_statistics

HEADERS=('Reader Name','Last Base','Last With Bonuses','Total Base','Total With Bonuses',
    'Average Base','Average With Bonuses','Completed Challenges','Current Team','Registration Status')


def can_export_participants(actor,month):
    return bool(actor.is_authenticated and actor.is_active and can_view_challenge(actor,month)
        and restricted_host_team_ids(actor,month) is None
        and (can_manage_months(actor,month.group) or can_operate_challenge(actor,month)))


def text_cell(sheet,row,column,value):
    cell=sheet.cell(row,column)
    if value is not None:
        cell.value=ILLEGAL_CHARACTERS_RE.sub('\ufffd',str(value))
        # Explicit string type prevents =,+,-,@ and whitespace-prefixed payloads.
        cell.data_type='s';cell.number_format='@'
    return cell


def answer_cell(sheet,row,column,question,value):
    if value is None or value=='' or value==[]:return
    if question.question_type==ChallengeSignupQuestion.QuestionType.NUMBER:
        try:
            number=Decimal(str(value))
            if number.is_finite():sheet.cell(row,column,float(number));return
        except (InvalidOperation,ValueError):pass
    text_cell(sheet,row,column,', '.join(str(item) for item in value) if isinstance(value,list) else value)


@transaction.atomic
def build_participant_workbook(*,month,actor):
    if not can_export_participants(actor,month):raise PermissionDenied('Challenge-wide registration-answer access is required.')
    enrollments=list(MonthEnrollment.objects.filter(month=month).select_related('participant__user__northbound_profile')
        .prefetch_related('signup_answers').order_by('pk'))
    questions=list(month.signup_questions.order_by('position','pk'))
    participant_ids=[row.participant_id for row in enrollments]
    stats=historical_reader_score_statistics(participant_ids=participant_ids,month=month)
    current=dict(TeamAssignment.objects.filter(month=month,ended_at__isnull=True).values_list('participant_id','team__name'))
    enrollments.sort(key=lambda row:(row.participant.user.public_name.casefold(),row.pk))
    workbook=Workbook();sheet=workbook.active;sheet.title='Participants'
    headers=(*HEADERS,*(question.wording for question in questions))
    for column,heading in enumerate(headers,1):
        cell=text_cell(sheet,1,column,heading);cell.font=Font(bold=True,color='FFFFFF')
        cell.fill=PatternFill('solid',fgColor='28425B');cell.alignment=Alignment(wrap_text=True,vertical='center')
        sheet.column_dimensions[get_column_letter(column)].width=28 if column==1 else 24 if column==9 else 20 if column<=10 else min(45,max(24,len(heading)+2))
    sheet.row_dimensions[1].height=36
    for row,enrollment in enumerate(enrollments,2):
        history=stats[enrollment.participant_id]
        text_cell(sheet,row,1,enrollment.participant.user.public_name)
        values=(history.last_base,history.last_with_bonuses,history.total_base,history.total_with_bonuses,
            history.average_base,history.average_with_bonuses,history.completed_challenges)
        for column,value in enumerate(values,2):
            cell=sheet.cell(row,column,value)
            if value is not None:cell.number_format='0.##' if column in (6,7) else '0'
        text_cell(sheet,row,9,current.get(enrollment.participant_id,'Unassigned'))
        text_cell(sheet,row,10,'Active' if enrollment.is_active else enrollment.get_inactive_reason_display())
        answers={answer.question_id:answer.value for answer in enrollment.signup_answers.all()}
        for column,question in enumerate(questions,11):answer_cell(sheet,row,column,question,answers.get(question.pk))
        for cell in sheet[row]:cell.alignment=Alignment(vertical='top',wrap_text=True)
    sheet.freeze_panes='A2';sheet.auto_filter.ref=f'A1:{get_column_letter(len(headers))}{max(1,len(enrollments)+1)}'
    sheet.sheet_view.showGridLines=False
    output=BytesIO();workbook.save(output);output.seek(0)
    filename='northbound-'+(slugify(month.group.name) or month.group.slug)[:70]+'-'+(slugify(month.name) or str(month.pk))[:70]+'-participants.xlsx'
    return output,filename
