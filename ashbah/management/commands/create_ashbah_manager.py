from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from ashbah.models import AshbahManager


class Command(BaseCommand):
    help = "Create an Ashbah manager account."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--name", default="آقا نیما")

    def handle(self, *args, **options):
        username = options["username"].strip().casefold()
        display_name = options["name"].strip() or "مدیر اشباح"
        if not username:
            raise CommandError("نام کاربری نمی‌تواند خالی باشد.")
        if AshbahManager.objects.filter(username__iexact=username).exists():
            raise CommandError("این نام کاربری مدیر اشباح از قبل وجود دارد.")
        password = getpass("رمز عبور مدیر اشباح: ")
        confirmation = getpass("تکرار رمز عبور: ")
        if password != confirmation:
            raise CommandError("دو رمز واردشده یکسان نیستند.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))
        manager = AshbahManager(username=username, display_name=display_name)
        manager.set_password(password)
        manager.save()
        self.stdout.write(self.style.SUCCESS(f"حساب «{display_name}» با نام کاربری {username} ساخته شد."))
