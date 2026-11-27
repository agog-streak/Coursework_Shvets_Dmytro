
from django import forms
from .models import Post, Comment


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'content', 'category']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Назва допису'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 10,
                'placeholder': 'Напишіть текст допису...'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError(
                'Заголовок не може бути порожнім.'
            )
        return title

    def clean_content(self):
        content = self.cleaned_data['content'].strip()
        if not content:
            raise forms.ValidationError(
                'Текст допису не може бути порожнім.'
            )
        return content


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'maxlength': 1000,
                'placeholder': 'Ваш коментар...'
            }),
        }

    def clean_content(self):
        content = self.cleaned_data['content'].strip()

        if not content:
            raise forms.ValidationError(
                'Коментар не може бути порожнім.'
            )

        if len(content) > 1000:
            raise forms.ValidationError(
                'Коментар не може перевищувати 1000 символів.'
            )

        return content
