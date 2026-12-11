from django import forms
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from .photo_submissions import available_photo_prompts
from .photo_validation import validate_discord_message_url


PHOTO_LINK_INSTRUCTIONS = (
    'Right-click or press and hold the Discord message containing your photo, '
    'select Copy Message Link, and paste it here.'
)


def configure_photo_evidence_field(field, month):
    required = month.scavenger_photo_evidence_required
    field.required = required
    field.label = 'Discord message link' + ('' if required else ' (optional)')
    guidance = ('This Challenge requires a Discord message link. Photos stay in Discord.' if required
                else 'A Discord message link is optional. Photos stay in Discord.')
    field.help_text = format_html('{}<br>{}', guidance, PHOTO_LINK_INSTRUCTIONS)
    field.error_messages.update(required='Add a Discord message link for this Challenge.',
                                invalid='Enter an HTTPS Discord message link.')


class PhotoSubmissionForm(forms.Form):
    replacement_notice=forms.IntegerField(required=False,min_value=1,widget=forms.HiddenInput)
    prompt = forms.ModelChoiceField(queryset=None, label='Scavenger Hunt Prompt', empty_label='Choose a Photo prompt')
    discord_message_url = forms.URLField(required=False, max_length=500, label='Discord Message Link (Optional)',
        help_text='A direct Discord message link. Photos stay in Discord.')

    def __init__(self, *args, month, member, photo=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['prompt'].queryset = available_photo_prompts(month, member.pk, photo_id=photo.pk if photo else None)
        self.fields['prompt'].label_from_instance = lambda p: f'{p.number}. {p.description}'
        configure_photo_evidence_field(self.fields['discord_message_url'], month)
        if photo:
            self.fields['version'] = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def clean_discord_message_url(self):
        value = self.cleaned_data.get('discord_message_url', '')
        try:
            validate_discord_message_url(value)
        except ValidationError as exc:
            raise forms.ValidationError(exc.messages) from None
        return value


class PhotoWithdrawalForm(forms.Form):
    version = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


class PhotoReviewForm(forms.Form):
    rejection_reason=forms.CharField(required=False,max_length=4000,label='Reason for rejecting this photo submission',help_text='Visible to the Reader.',widget=forms.Textarea(attrs={'rows':2}))

    version = forms.CharField(widget=forms.HiddenInput)
    decision = forms.ChoiceField(choices=[('approved','Approve'),('rejected','Reject')], widget=forms.HiddenInput)
    reviewer_verified = forms.BooleanField(required=False, label='I have verified this photo in the designated Discord channel.')

    def clean(self):
        data = super().clean()
        if data.get('decision') == 'approved' and not data.get('reviewer_verified'):
            self.add_error('reviewer_verified','Confirm that you verified the photo before approval.')
        if data.get('decision')=='rejected':
            from .reader_rejections import validate_reason
            try:data['rejection_reason']=validate_reason(data.get('rejection_reason',''))
            except ValidationError as exc:self.add_error('rejection_reason',exc)
        return data


class PhotoStaffCorrectionForm(forms.Form):
    preview_token=forms.CharField(required=False,widget=forms.HiddenInput)
    version=forms.CharField(widget=forms.HiddenInput)
    prompt=forms.ModelChoiceField(queryset=None,label='Photo prompt')
    discord_message_url=forms.URLField(required=False,max_length=500,label='Discord Message Link (Optional)')
    clean_discord_message_url=PhotoSubmissionForm.clean_discord_message_url

    def __init__(self,*args,photo,**kwargs):
        super().__init__(*args,**kwargs)
        from .models import ChallengePrompt
        configure_photo_evidence_field(self.fields['discord_message_url'], photo.month)
        self.fields['prompt'].queryset=ChallengePrompt.objects.filter(category=photo.prompt_claim.category,submission_type='photo').order_by('number')
        self.fields['prompt'].label_from_instance=lambda p:f'{p.number}. {p.description}'


class PhotoCreditActionForm(forms.Form):
    version=forms.CharField(widget=forms.HiddenInput)
    reason=forms.CharField(required=False,max_length=1000,widget=forms.Textarea(attrs={'rows':3}))
