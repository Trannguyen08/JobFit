from django.core.management.base import BaseCommand
from apps.core.models import JobSource


JOB_SOURCES = [
    {
        "name": "TopCV",
        "base_url": "https://www.topcv.vn",
        "enabled": True,
        "adapter_type": "topcv",
    },
    {
        "name": "ITviec",
        "base_url": "https://itviec.com",
        "enabled": True,
        "adapter_type": "itviec",
    },
    {
        "name": "CareerViet",
        "base_url": "https://careerviet.vn",
        "enabled": True,
        "adapter_type": "careerviet",
    },
    {
        "name": "VietnamWorks",
        "base_url": "https://www.vietnamworks.com",
        "enabled": True,
        "adapter_type": "vietnamworks",
    },
    {
        "name": "Remotive",
        "base_url": "https://remotive.com",
        "enabled": True,
        "adapter_type": "remotive",
    },
    {
        "name": "Jobicy",
        "base_url": "https://jobicy.com",
        "enabled": True,
        "adapter_type": "jobicy",
    },
    {
        "name": "Arbeitnow",
        "base_url": "https://www.arbeitnow.com",
        "enabled": True,
        "adapter_type": "arbeitnow",
    },
    {
        "name": "RemoteOK",
        "base_url": "https://remoteok.com",
        "enabled": True,
        "adapter_type": "remoteok",
    },
    {
        # Schema-only — UI shows LinkedIn jobs placeholder, no crawling
        "name": "LinkedIn",
        "base_url": "https://www.linkedin.com/jobs",
        "enabled": False,
        "adapter_type": "linkedin",
    },
    {
        # Disabled — pending ToS review
        "name": "Facebook",
        "base_url": "https://www.facebook.com",
        "enabled": False,
        "adapter_type": "facebook",
    },
    {
        # Disabled — pending ToS review
        "name": "Zalo",
        "base_url": "https://zalo.me",
        "enabled": False,
        "adapter_type": "zalo",
    },
    {
        # Disabled — requires Telegram Bot Token
        "name": "Telegram",
        "base_url": "https://t.me",
        "enabled": False,
        "adapter_type": "telegram",
    },
]


class Command(BaseCommand):
    help = "Seed initial job sources into the database"

    def handle(self, *args, **options):
        created = 0
        for source_data in JOB_SOURCES:
            obj, was_created = JobSource.objects.get_or_create(
                adapter_type=source_data["adapter_type"],
                defaults=source_data,
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f"  Created: {obj.name}"))
            else:
                self.stdout.write(f"  Already exists: {obj.name}")

        self.stdout.write(self.style.SUCCESS(f"\nDone. {created} sources created."))
