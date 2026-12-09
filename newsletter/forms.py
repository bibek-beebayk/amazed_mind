from django import forms


class SubscribeForm(forms.Form):
    email = forms.EmailField(max_length=254)
    website = forms.CharField(required=False)  # honeypot: real users leave it empty

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""
