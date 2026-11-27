
from django import forms
from .models import Report


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['reason']

        widgets = {
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'maxlength': 500,
                'placeholder': 'Опишіть причину скарги...'
            })
        }

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()

        if not reason:
            raise forms.ValidationError(
                'Вкажіть причину скарги.'
            )

        if len(reason) > 500:
            raise forms.ValidationError(
                'Причина не може перевищувати 500 символів.'
            )

        return reason


class HideCommentForm(forms.Form):
    reason = forms.CharField(
        max_length=500,
        label='Причина приховування',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Чому коментар приховується?'
        })
    )

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()

        if not reason:
            raise forms.ValidationError(
                'Причина приховування обов’язкова.'
            )

        return reason
