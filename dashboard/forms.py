from django import forms

from catalog.models import Category, Product

# DaisyUI classes per widget type. Spelled out in full so Tailwind's scanner finds them.
WIDGET_CLASSES = {
    forms.Textarea: "textarea w-full",
    forms.Select: "select w-full",
    forms.ClearableFileInput: "file-input w-full",
}


class StyledFormMixin:
    """Give every widget the matching DaisyUI class."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = next(
                (css for cls, css in WIDGET_CLASSES.items() if isinstance(widget, cls)),
                "input w-full",
            )
            widget.attrs.setdefault("class", css)


class ProductForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "description", "category", "price", "stock", "image")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"stock": "Units on the shelf. Set it after a restock or a count."}


class CategoryForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name",)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        duplicates = Category.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("A category with this name already exists.")
        return name
